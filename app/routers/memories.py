import asyncio
import logging
import re
from datetime import date
from typing import Any, cast

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Request, UploadFile, status
from fastapi.responses import FileResponse
from mysql.connector import Error as MySQLError
from pydantic import ValidationError

from app.database.connection import fetchall_dict, fetchone_dict, get_connection
from app.schemas.memories import DiaryEmotion, DiaryEntryInput, PersonalPlaceInput
from app.security import get_current_user
from app.services.image_upload import (
    MAX_IMAGE_BYTES,
    PRIVATE_MEMORY_DIRECTORY,
    ImageUploadError,
    delete_uploaded_image,
    store_image,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/auth/memories", tags=["Personal map and diary"])


def close_database(cursor: Any, connection: Any) -> None:
    if cursor is not None:
        try:
            cursor.close()
        except Exception:
            logger.debug("Failed to close a personal-memory cursor", exc_info=True)
    if connection is not None:
        try:
            connection.close()
        except Exception:
            logger.debug("Failed to close a personal-memory connection", exc_info=True)


def rollback_database(connection: Any) -> None:
    if connection is not None:
        try:
            connection.rollback()
        except Exception:
            logger.debug("Failed to roll back a personal-memory transaction", exc_info=True)


def validate_place_input(**values: Any) -> PersonalPlaceInput:
    try:
        return PersonalPlaceInput.model_validate(values)
    except ValidationError as exc:
        raise HTTPException(
            status_code=422,
            detail=exc.errors(include_input=False, include_context=False),
        ) from exc


def validate_diary_input(**values: Any) -> DiaryEntryInput:
    try:
        return DiaryEntryInput.model_validate(values)
    except ValidationError as exc:
        raise HTTPException(
            status_code=422,
            detail=exc.errors(include_input=False, include_context=False),
        ) from exc


MAX_DIARY_IMAGES = 8
MAX_DIARY_UPLOAD_BYTES = 32 * 1024 * 1024


async def save_uploads(files: list[UploadFile], request: Request) -> list[str]:
    uploads = [file for file in files if file is not None]
    named_uploads = [file for file in uploads if file.filename]
    if len(named_uploads) > MAX_DIARY_IMAGES:
        for file in uploads:
            await file.close()
        raise HTTPException(status_code=413, detail=f"Mỗi dòng nhật ký có thể có tối đa {MAX_DIARY_IMAGES} ảnh.")

    saved_urls: list[str] = []
    total_bytes = 0
    try:
        for file in uploads:
            if not file.filename:
                await file.close()
                continue
            try:
                content = await file.read(MAX_IMAGE_BYTES + 1)
            finally:
                await file.close()
            total_bytes += len(content)
            if total_bytes > MAX_DIARY_UPLOAD_BYTES:
                raise HTTPException(status_code=413, detail="Tổng dung lượng ảnh nhật ký vượt quá 32 MB.")
            try:
                relative_path, _, _ = await asyncio.to_thread(store_image, content, "memories")
            except ImageUploadError as exc:
                raise HTTPException(status_code=exc.status_code, detail=exc.detail) from exc
            except OSError as exc:
                logger.exception("Unable to store a personal-memory image")
                raise HTTPException(status_code=503, detail="Không thể lưu ảnh lúc này.") from exc
            saved_urls.append(f"{str(request.base_url).rstrip('/')}{relative_path}")
        return saved_urls
    except Exception:
        for image_url in saved_urls:
            delete_uploaded_image(image_url, "memories")
        raise
    finally:
        for file in uploads:
            if not file.file.closed:
                await file.close()


async def save_upload(file: UploadFile | None, request: Request) -> str | None:
    if file is None:
        return None
    saved_urls = await save_uploads([file], request)
    return saved_urls[0] if saved_urls else None


def ensure_system_place(cursor: Any, place_id: str) -> None:
    cursor.execute("SELECT 1 FROM Place WHERE Place_id = %s LIMIT 1", (place_id,))
    if fetchone_dict(cursor) is None:
        raise HTTPException(status_code=404, detail="Không tìm thấy địa điểm văn hóa.")


def ensure_owned_personal_place(cursor: Any, place_id: int, user_id: int) -> None:
    cursor.execute(
        "SELECT 1 FROM Personal_place WHERE Personal_place_id = %s AND User_id = %s LIMIT 1",
        (place_id, user_id),
    )
    if fetchone_dict(cursor) is None:
        raise HTTPException(status_code=404, detail="Không tìm thấy địa điểm cá nhân.")


PERSONAL_PLACE_FIELDS = """
    Personal_place_id AS personal_place_id,
    Name AS name,
    Description AS description,
    Visit_date AS visit_date,
    Latitude AS latitude,
    Longitude AS longitude,
    Image_url AS image_url,
    Personal_note AS personal_note,
    Created_at AS created_at,
    Updated_at AS updated_at
"""

DIARY_FIELDS = """
    d.Diary_entry_id AS diary_entry_id,
    d.Place_id AS place_id,
    d.Personal_place_id AS personal_place_id,
    d.Content AS content,
    d.Entry_date AS entry_date,
    d.Emotion AS emotion,
    d.Image_url AS image_url,
    d.Created_at AS created_at,
    d.Updated_at AS updated_at,
    COALESCE(p.Name, pp.Name) AS place_name,
    p.Address AS place_address,
    pp.Latitude AS personal_latitude,
    pp.Longitude AS personal_longitude
"""


def attach_diary_images(cursor: Any, user_id: int, entries: list[dict[str, Any]]) -> list[dict[str, Any]]:
    if not entries:
        return entries
    entry_ids = [int(entry["diary_entry_id"]) for entry in entries]
    placeholders = ", ".join(["%s"] * len(entry_ids))
    cursor.execute(
        f"""SELECT Diary_entry_id AS diary_entry_id, Image_url AS image_url
            FROM Personal_diary_image
            WHERE User_id = %s AND Diary_entry_id IN ({placeholders})
            ORDER BY Diary_entry_id, Sort_order, Diary_image_id""",
        (user_id, *entry_ids),
    )
    additional: dict[int, list[str]] = {}
    for row in fetchall_dict(cursor):
        if row.get("image_url"):
            additional.setdefault(int(row["diary_entry_id"]), []).append(row["image_url"])
    for entry in entries:
        image_urls = [entry["image_url"]] if entry.get("image_url") else []
        image_urls.extend(additional.get(int(entry["diary_entry_id"]), []))
        entry["image_urls"] = image_urls
    return entries


def insert_additional_diary_images(cursor: Any, user_id: int, entry_id: int, image_urls: list[str]) -> None:
    if not image_urls:
        return
    cursor.executemany(
        """INSERT INTO Personal_diary_image (Diary_entry_id, User_id, Image_url, Sort_order)
           VALUES (%s, %s, %s, %s)""",
        [(entry_id, user_id, image_url, index) for index, image_url in enumerate(image_urls, start=1)],
    )


def fetch_diary_for_personal_place(cursor: Any, user_id: int, personal_place_id: int) -> list[dict[str, Any]]:
    cursor.execute(
        f"""
        SELECT {DIARY_FIELDS}
        FROM Personal_diary_entry AS d
        LEFT JOIN Place AS p ON p.Place_id = d.Place_id
        LEFT JOIN Personal_place AS pp
            ON pp.Personal_place_id = d.Personal_place_id AND pp.User_id = d.User_id
        WHERE d.User_id = %s AND d.Personal_place_id = %s
        ORDER BY d.Entry_date DESC, d.Diary_entry_id DESC
        """,
        (user_id, personal_place_id),
    )
    return attach_diary_images(cursor, user_id, fetchall_dict(cursor))


@router.get("/places")
def list_personal_places(
    limit: int = Query(default=200, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    connection = cursor = None
    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)
        cursor.execute(
            "SELECT COUNT(*) AS total FROM Personal_place WHERE User_id = %s",
            (current_user["user_id"],),
        )
        count_row = fetchone_dict(cursor)
        if count_row is None:
            raise RuntimeError("Personal place count query returned no row.")
        cursor.execute(
            f"""SELECT {PERSONAL_PLACE_FIELDS}
                FROM Personal_place
                WHERE User_id = %s
                ORDER BY Created_at DESC, Personal_place_id DESC
                LIMIT %s OFFSET %s""",
            (current_user["user_id"], limit, offset),
        )
        return {
            "total": int(count_row["total"]),
            "limit": limit,
            "offset": offset,
            "data": fetchall_dict(cursor),
        }
    except (ConnectionError, MySQLError) as exc:
        logger.exception("Unable to list personal places")
        raise HTTPException(status_code=503, detail="Không thể tải bản đồ cá nhân lúc này.") from exc
    finally:
        close_database(cursor, connection)


@router.get("/places/{personal_place_id}")
def get_personal_place(
    personal_place_id: int,
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    connection = cursor = None
    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)
        cursor.execute(
            f"SELECT {PERSONAL_PLACE_FIELDS} FROM Personal_place WHERE Personal_place_id = %s AND User_id = %s LIMIT 1",
            (personal_place_id, current_user["user_id"]),
        )
        place = fetchone_dict(cursor)
        if place is None:
            raise HTTPException(status_code=404, detail="Không tìm thấy địa điểm cá nhân.")
        place["diary_entries"] = fetch_diary_for_personal_place(cursor, current_user["user_id"], personal_place_id)
        return {"place": place}
    except HTTPException:
        raise
    except (ConnectionError, MySQLError) as exc:
        logger.exception("Unable to retrieve a personal place")
        raise HTTPException(status_code=503, detail="Không thể tải địa điểm cá nhân lúc này.") from exc
    finally:
        close_database(cursor, connection)


@router.post("/places", status_code=status.HTTP_201_CREATED)
async def create_personal_place(
    request: Request,
    name: str = Form(...),
    latitude: float = Form(...),
    longitude: float = Form(...),
    description: str | None = Form(default=None),
    visit_date: date | None = Form(default=None),
    personal_note: str | None = Form(default=None),
    image: UploadFile | None = File(default=None),
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    place = validate_place_input(
        name=name, description=description, visit_date=visit_date, latitude=latitude,
        longitude=longitude, personal_note=personal_note,
    )
    image_url = await save_upload(image, request)
    connection = cursor = None
    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)
        cursor.execute(
            """INSERT INTO Personal_place
               (User_id, Name, Description, Visit_date, Latitude, Longitude, Image_url, Personal_note)
               VALUES (%s, %s, %s, %s, %s, %s, %s, %s)""",
            (current_user["user_id"], place.name, place.description, place.visit_date,
             place.latitude, place.longitude, image_url, place.personal_note),
        )
        personal_place_id = cursor.lastrowid
        cursor.execute(
            f"SELECT {PERSONAL_PLACE_FIELDS} FROM Personal_place WHERE Personal_place_id = %s AND User_id = %s LIMIT 1",
            (personal_place_id, current_user["user_id"]),
        )
        saved = fetchone_dict(cursor)
        connection.commit()
        return {"place": saved}
    except HTTPException:
        rollback_database(connection)
        delete_uploaded_image(image_url, "memories")
        raise
    except (ConnectionError, MySQLError) as exc:
        rollback_database(connection)
        delete_uploaded_image(image_url, "memories")
        logger.exception("Unable to create a personal place")
        raise HTTPException(status_code=503, detail="Không thể lưu địa điểm cá nhân lúc này.") from exc
    finally:
        close_database(cursor, connection)


@router.put("/places/{personal_place_id}")
async def update_personal_place(
    personal_place_id: int,
    request: Request,
    name: str = Form(...),
    latitude: float = Form(...),
    longitude: float = Form(...),
    description: str | None = Form(default=None),
    visit_date: date | None = Form(default=None),
    personal_note: str | None = Form(default=None),
    image: UploadFile | None = File(default=None),
    remove_image: bool = Form(default=False),
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    place = validate_place_input(
        name=name, description=description, visit_date=visit_date, latitude=latitude,
        longitude=longitude, personal_note=personal_note,
    )
    image_url = await save_upload(image, request)
    connection = cursor = None
    old_image = None
    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)
        cursor.execute(
            "SELECT Image_url FROM Personal_place WHERE Personal_place_id = %s AND User_id = %s LIMIT 1",
            (personal_place_id, current_user["user_id"]),
        )
        existing = fetchone_dict(cursor)
        if existing is None:
            raise HTTPException(status_code=404, detail="Không tìm thấy địa điểm cá nhân.")
        old_image = existing["Image_url"]
        next_image = image_url if image_url else (None if remove_image else old_image)
        cursor.execute(
            """UPDATE Personal_place SET Name = %s, Description = %s, Visit_date = %s,
               Latitude = %s, Longitude = %s, Image_url = %s, Personal_note = %s
               WHERE Personal_place_id = %s AND User_id = %s""",
            (place.name, place.description, place.visit_date, place.latitude, place.longitude,
             next_image, place.personal_note, personal_place_id, current_user["user_id"]),
        )
        cursor.execute(
            f"SELECT {PERSONAL_PLACE_FIELDS} FROM Personal_place WHERE Personal_place_id = %s AND User_id = %s LIMIT 1",
            (personal_place_id, current_user["user_id"]),
        )
        saved = fetchone_dict(cursor)
        connection.commit()
        if next_image != old_image:
            delete_uploaded_image(old_image, "memories")
        return {"place": saved}
    except HTTPException:
        rollback_database(connection)
        delete_uploaded_image(image_url, "memories")
        raise
    except (ConnectionError, MySQLError) as exc:
        rollback_database(connection)
        delete_uploaded_image(image_url, "memories")
        logger.exception("Unable to update a personal place")
        raise HTTPException(status_code=503, detail="Không thể cập nhật địa điểm cá nhân lúc này.") from exc
    finally:
        close_database(cursor, connection)


@router.delete("/places/{personal_place_id}")
def delete_personal_place(
    personal_place_id: int,
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, str]:
    connection = cursor = None
    images: list[str] = []
    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)
        cursor.execute(
            "SELECT Image_url FROM Personal_place WHERE Personal_place_id = %s AND User_id = %s LIMIT 1",
            (personal_place_id, current_user["user_id"]),
        )
        place = fetchone_dict(cursor)
        if place is None:
            raise HTTPException(status_code=404, detail="Không tìm thấy địa điểm cá nhân.")
        if place.get("Image_url"):
            images.append(place["Image_url"])
        cursor.execute(
            "SELECT Image_url FROM Personal_diary_entry WHERE Personal_place_id = %s AND User_id = %s",
            (personal_place_id, current_user["user_id"]),
        )
        images.extend(row["Image_url"] for row in fetchall_dict(cursor) if row.get("Image_url"))
        cursor.execute(
            """SELECT i.Image_url FROM Personal_diary_image AS i
               JOIN Personal_diary_entry AS d ON d.Diary_entry_id = i.Diary_entry_id
               WHERE d.Personal_place_id = %s AND d.User_id = %s AND i.User_id = %s""",
            (personal_place_id, current_user["user_id"], current_user["user_id"]),
        )
        images.extend(row["Image_url"] for row in fetchall_dict(cursor) if row.get("Image_url"))
        cursor.execute(
            "DELETE FROM Personal_place WHERE Personal_place_id = %s AND User_id = %s",
            (personal_place_id, current_user["user_id"]),
        )
        connection.commit()
    except HTTPException:
        rollback_database(connection)
        raise
    except (ConnectionError, MySQLError) as exc:
        rollback_database(connection)
        logger.exception("Unable to delete a personal place")
        raise HTTPException(status_code=503, detail="Không thể xóa địa điểm cá nhân lúc này.") from exc
    finally:
        close_database(cursor, connection)
    for image_url in images:
        delete_uploaded_image(image_url, "memories")
    return {"message": "Đã xóa địa điểm và nhật ký liên quan."}


@router.get("/diary")
def list_diary_entries(
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    connection = cursor = None
    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)
        cursor.execute(
            "SELECT COUNT(*) AS total FROM Personal_diary_entry WHERE User_id = %s",
            (current_user["user_id"],),
        )
        count_row = fetchone_dict(cursor)
        if count_row is None:
            raise RuntimeError("Diary entry count query returned no row.")
        cursor.execute(
            f"""SELECT {DIARY_FIELDS}
                FROM Personal_diary_entry AS d
                LEFT JOIN Place AS p ON p.Place_id = d.Place_id
                LEFT JOIN Personal_place AS pp
                    ON pp.Personal_place_id = d.Personal_place_id AND pp.User_id = d.User_id
                WHERE d.User_id = %s
                ORDER BY d.Entry_date DESC, d.Diary_entry_id DESC
                LIMIT %s OFFSET %s""",
            (current_user["user_id"], limit, offset),
        )
        return {
            "total": int(count_row["total"]),
            "limit": limit,
            "offset": offset,
            "data": attach_diary_images(cursor, int(current_user["user_id"]), fetchall_dict(cursor)),
        }
    except (ConnectionError, MySQLError) as exc:
        logger.exception("Unable to list personal diary entries")
        raise HTTPException(status_code=503, detail="Không thể tải dòng thời gian nhật ký lúc này.") from exc
    finally:
        close_database(cursor, connection)


@router.post("/diary", status_code=status.HTTP_201_CREATED)
async def create_diary_entry(
    request: Request,
    content: str = Form(...),
    entry_date: date = Form(...),
    emotion: DiaryEmotion = Form(default="Khác"),
    place_id: str | None = Form(default=None),
    personal_place_id: int | None = Form(default=None),
    image: UploadFile | None = File(default=None),
    images: list[UploadFile] | None = File(default=None),
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    entry = validate_diary_input(
        content=content, entry_date=entry_date, emotion=emotion,
        place_id=place_id or None, personal_place_id=personal_place_id,
    )
    image_uploads = ([image] if image is not None and image.filename else []) + list(images or [])
    image_urls = await save_uploads(image_uploads, request)
    image_url = image_urls[0] if image_urls else None
    connection = cursor = None
    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)
        if entry.place_id:
            ensure_system_place(cursor, entry.place_id)
        else:
            ensure_owned_personal_place(cursor, cast(int, entry.personal_place_id), current_user["user_id"])
        cursor.execute(
            """INSERT INTO Personal_diary_entry
               (User_id, Place_id, Personal_place_id, Content, Entry_date, Emotion, Image_url)
               VALUES (%s, %s, %s, %s, %s, %s, %s)""",
            (current_user["user_id"], entry.place_id, entry.personal_place_id,
             entry.content, entry.entry_date, entry.emotion, image_url),
        )
        entry_id = int(cast(int, cursor.lastrowid))
        insert_additional_diary_images(cursor, int(current_user["user_id"]), entry_id, image_urls[1:])
        cursor.execute(
            f"""SELECT {DIARY_FIELDS}
                FROM Personal_diary_entry AS d
                LEFT JOIN Place AS p ON p.Place_id = d.Place_id
                LEFT JOIN Personal_place AS pp
                    ON pp.Personal_place_id = d.Personal_place_id AND pp.User_id = d.User_id
                WHERE d.Diary_entry_id = %s AND d.User_id = %s LIMIT 1""",
            (entry_id, current_user["user_id"]),
        )
        saved = cast(dict[str, Any], fetchone_dict(cursor))
        attach_diary_images(cursor, int(current_user["user_id"]), [saved])
        connection.commit()
        return {"entry": saved}
    except HTTPException:
        rollback_database(connection)
        for uploaded_url in image_urls:
            delete_uploaded_image(uploaded_url, "memories")
        raise
    except (ConnectionError, MySQLError) as exc:
        rollback_database(connection)
        for uploaded_url in image_urls:
            delete_uploaded_image(uploaded_url, "memories")
        logger.exception("Unable to create a personal diary entry")
        raise HTTPException(status_code=503, detail="Không thể lưu nhật ký lúc này.") from exc
    finally:
        close_database(cursor, connection)


@router.put("/diary/{entry_id}")
async def update_diary_entry(
    entry_id: int,
    request: Request,
    content: str = Form(...),
    entry_date: date = Form(...),
    emotion: DiaryEmotion = Form(default="Khác"),
    image: UploadFile | None = File(default=None),
    images: list[UploadFile] | None = File(default=None),
    remove_image: bool = Form(default=False),
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    clean_content = content.strip()
    if not clean_content or len(clean_content) > 10000:
        raise HTTPException(status_code=422, detail="Nội dung nhật ký cần từ 1 đến 10000 ký tự.")
    image_uploads = ([image] if image is not None and image.filename else []) + list(images or [])
    new_image_urls = await save_uploads(image_uploads, request)
    connection = cursor = None
    old_image_urls: list[str] = []
    next_image_urls: list[str] = []
    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)
        cursor.execute(
            "SELECT Image_url FROM Personal_diary_entry WHERE Diary_entry_id = %s AND User_id = %s LIMIT 1",
            (entry_id, current_user["user_id"]),
        )
        existing = fetchone_dict(cursor)
        if existing is None:
            raise HTTPException(status_code=404, detail="Không tìm thấy nhật ký.")
        old_image_urls = [existing["Image_url"]] if existing.get("Image_url") else []
        cursor.execute(
            """SELECT Image_url FROM Personal_diary_image
               WHERE Diary_entry_id = %s AND User_id = %s ORDER BY Sort_order, Diary_image_id""",
            (entry_id, current_user["user_id"]),
        )
        old_image_urls.extend(row["Image_url"] for row in fetchall_dict(cursor) if row.get("Image_url"))
        next_image_urls = list(new_image_urls) if remove_image else [*old_image_urls, *new_image_urls]
        if len(next_image_urls) > MAX_DIARY_IMAGES:
            raise HTTPException(status_code=413, detail=f"Mỗi dòng nhật ký có thể có tối đa {MAX_DIARY_IMAGES} ảnh.")
        next_image = next_image_urls[0] if next_image_urls else None
        cursor.execute(
            """UPDATE Personal_diary_entry SET Content = %s, Entry_date = %s, Emotion = %s, Image_url = %s
               WHERE Diary_entry_id = %s AND User_id = %s""",
            (clean_content, entry_date, emotion, next_image, entry_id, current_user["user_id"]),
        )
        cursor.execute("DELETE FROM Personal_diary_image WHERE Diary_entry_id = %s AND User_id = %s", (entry_id, current_user["user_id"]))
        insert_additional_diary_images(cursor, int(current_user["user_id"]), int(entry_id), next_image_urls[1:])
        cursor.execute(
            f"""SELECT {DIARY_FIELDS}
                FROM Personal_diary_entry AS d
                LEFT JOIN Place AS p ON p.Place_id = d.Place_id
                LEFT JOIN Personal_place AS pp
                    ON pp.Personal_place_id = d.Personal_place_id AND pp.User_id = d.User_id
                WHERE d.Diary_entry_id = %s AND d.User_id = %s LIMIT 1""",
            (entry_id, current_user["user_id"]),
        )
        saved = cast(dict[str, Any], fetchone_dict(cursor))
        attach_diary_images(cursor, int(current_user["user_id"]), [saved])
        connection.commit()
        for old_url in old_image_urls:
            if old_url not in next_image_urls:
                delete_uploaded_image(old_url, "memories")
        return {"entry": saved}
    except HTTPException:
        rollback_database(connection)
        for uploaded_url in new_image_urls:
            delete_uploaded_image(uploaded_url, "memories")
        raise
    except (ConnectionError, MySQLError) as exc:
        rollback_database(connection)
        for uploaded_url in new_image_urls:
            delete_uploaded_image(uploaded_url, "memories")
        logger.exception("Unable to update a personal diary entry")
        raise HTTPException(status_code=503, detail="Không thể cập nhật nhật ký lúc này.") from exc
    finally:
        close_database(cursor, connection)


@router.get("/photos/{filename}")
def get_private_memory_photo(
    filename: str,
    current_user: dict[str, Any] = Depends(get_current_user),
) -> FileResponse:
    if not re.fullmatch(r"[0-9a-f]{32}\.(?:png|jpg|webp)", filename):
        raise HTTPException(status_code=404, detail="Không tìm thấy ảnh.")
    connection = cursor = None
    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)
        suffix = f"/auth/memories/photos/{filename}"
        cursor.execute(
            """SELECT 1 AS owned FROM Personal_place
               WHERE User_id = %s AND Image_url LIKE %s
               UNION ALL
               SELECT 1 AS owned FROM Personal_diary_entry
               WHERE User_id = %s AND Image_url LIKE %s
               UNION ALL
               SELECT 1 AS owned FROM Personal_diary_image
               WHERE User_id = %s AND Image_url LIKE %s
               LIMIT 1""",
            (current_user["user_id"], f"%{suffix}", current_user["user_id"], f"%{suffix}", current_user["user_id"], f"%{suffix}"),
        )
        if fetchone_dict(cursor) is None:
            raise HTTPException(status_code=404, detail="Không tìm thấy ảnh.")
        file_path = (PRIVATE_MEMORY_DIRECTORY / filename).resolve()
        if file_path.parent != PRIVATE_MEMORY_DIRECTORY.resolve() or not file_path.is_file():
            raise HTTPException(status_code=404, detail="Không tìm thấy ảnh.")
        return FileResponse(file_path, headers={"Cache-Control": "private, no-store"})
    except HTTPException:
        raise
    except (ConnectionError, MySQLError) as exc:
        logger.exception("Unable to authorize a personal-memory image")
        raise HTTPException(status_code=503, detail="Không thể tải ảnh lúc này.") from exc
    finally:
        close_database(cursor, connection)


@router.delete("/diary/{entry_id}")
def delete_diary_entry(
    entry_id: int,
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, str]:
    connection = cursor = None
    image_urls: list[str] = []
    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)
        cursor.execute(
            "SELECT Image_url FROM Personal_diary_entry WHERE Diary_entry_id = %s AND User_id = %s LIMIT 1",
            (entry_id, current_user["user_id"]),
        )
        existing = fetchone_dict(cursor)
        if existing is None:
            raise HTTPException(status_code=404, detail="Không tìm thấy nhật ký.")
        if existing.get("Image_url"):
            image_urls.append(existing["Image_url"])
        cursor.execute(
            "SELECT Image_url FROM Personal_diary_image WHERE Diary_entry_id = %s AND User_id = %s",
            (entry_id, current_user["user_id"]),
        )
        image_urls.extend(row["Image_url"] for row in fetchall_dict(cursor) if row.get("Image_url"))
        cursor.execute(
            "DELETE FROM Personal_diary_entry WHERE Diary_entry_id = %s AND User_id = %s",
            (entry_id, current_user["user_id"]),
        )
        connection.commit()
    except HTTPException:
        rollback_database(connection)
        raise
    except (ConnectionError, MySQLError) as exc:
        rollback_database(connection)
        logger.exception("Unable to delete a personal diary entry")
        raise HTTPException(status_code=503, detail="Không thể xóa nhật ký lúc này.") from exc
    finally:
        close_database(cursor, connection)
    for image_url in image_urls:
        delete_uploaded_image(image_url, "memories")
    return {"message": "Đã xóa nhật ký."}
