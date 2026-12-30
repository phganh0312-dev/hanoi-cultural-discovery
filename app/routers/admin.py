import asyncio
import logging
from pathlib import Path
from typing import Any, cast

from fastapi import APIRouter, Body, Depends, File, HTTPException, Query, Request, UploadFile, status
from mysql.connector import Error as MySQLError
from pydantic import ValidationError

from app.database.connection import fetchone_dict, get_connection
from app.schemas.admin import (
    AdminEntity,
    AccountStatusUpdate,
    CategoryCreate,
    CategoryUpdate,
    EventCreate,
    EventFields,
    PlaceCreate,
    PlaceFields,
    TagCreate,
    TagUpdate,
)
from app.services.image_upload import ImageUploadError, MEDIA_DIRECTORY, MAX_IMAGE_BYTES, store_image
from app.services.assistant_search import invalidate_search_reference_cache
from app.security import get_current_user, require_admin

logger = logging.getLogger(__name__)
UPLOAD_DIRECTORY = MEDIA_DIRECTORY
UPLOAD_DIRECTORY.mkdir(parents=True, exist_ok=True)
router = APIRouter(
    prefix="/admin",
    tags=["Administration"],
    dependencies=[Depends(require_admin)],
)


@router.post("/uploads/images", status_code=status.HTTP_201_CREATED)
async def upload_place_image(
    request: Request,
    file: UploadFile = File(...),
) -> dict[str, Any]:
    content = await file.read(MAX_IMAGE_BYTES + 1)
    await file.close()
    try:
        image_path, _, image_size = await asyncio.to_thread(store_image, content, "places")
    except ImageUploadError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.detail) from exc
    except OSError as exc:
        logger.exception("Unable to store an uploaded place image")
        raise HTTPException(status_code=503, detail="Không thể lưu ảnh lúc này.") from exc

    filename = Path(image_path).name
    image_url = f"{str(request.base_url).rstrip('/')}{image_path}"
    return {"url": image_url, "filename": filename, "size": image_size}


ENTITY_CONFIG: dict[str, dict[str, Any]] = {
    "places": {
        "table": "Place",
        "id_field": "place_id",
        "id_column": "Place_id",
        "fields": {
            "name": "Name", "category_id": "Category_id", "address": "Address",
            "ward": "Ward", "latitude": "Latitude", "longitude": "Longitude",
            "min_price": "Min_price", "max_price": "Max_price", "open_time": "Open_time",
            "close_time": "Close_time", "opening_days": "Opening_days", "description": "Description",
            "information_page": "Information_page", "phone": "Phone", "image_url": "Image_url",
        },
        "select": """
            SELECT p.Place_id AS place_id, p.Name AS name, p.Category_id AS category_id,
                   c.Name AS category_name, p.Address AS address, p.Ward AS ward,
                   p.Latitude AS latitude, p.Longitude AS longitude, p.Min_price AS min_price,
                   p.Max_price AS max_price, p.Open_time AS open_time, p.Close_time AS close_time,
                   p.Opening_days AS opening_days, p.Description AS description,
                   p.Information_page AS information_page, p.Phone AS phone, p.Image_url AS image_url
            FROM Place AS p
            LEFT JOIN Category AS c ON c.Category_id = p.Category_id
        """,
        "search_column": "p.Name",
        "order_by": "p.Place_id",
    },
    "categories": {
        "table": "Category", "id_field": "category_id", "id_column": "Category_id",
        "fields": {"name": "Name"},
        "select": "SELECT Category_id AS category_id, Name AS name FROM Category",
        "search_column": "Name",
        "order_by": "Category_id",
    },
    "tags": {
        "table": "Tag", "id_field": "tag_id", "id_column": "Tag_id",
        "fields": {"name": "Name", "tag_group": "Tag_group", "description": "Description"},
        "select": "SELECT Tag_id AS tag_id, Name AS name, Tag_group AS tag_group, Description AS description FROM Tag",
        "search_column": "Name",
        "order_by": "Tag_id",
    },
    "events": {
        "table": "Event", "id_field": "event_id", "id_column": "Event_id",
        "fields": {
            "place_id": "Place_id", "name": "Name", "event_type": "Event_type",
            "description": "Description", "registration_url": "Registration_url",
            "min_price": "Min_price", "max_price": "Max_price",
        },
        "select": """
            SELECT e.Event_id AS event_id, e.Place_id AS place_id, p.Name AS place_name,
                   e.Name AS name, e.Event_type AS event_type, e.Description AS description,
                   e.Registration_url AS registration_url, e.Min_price AS min_price,
                   e.Max_price AS max_price
            FROM Event AS e JOIN Place AS p ON p.Place_id = e.Place_id
        """,
        "search_column": "e.Name",
        "order_by": "e.Event_id",
    },
}

CREATE_MODELS: dict[str, type] = {
    "places": PlaceCreate,
    "categories": CategoryCreate,
    "tags": TagCreate,
    "events": EventCreate,
}
UPDATE_MODELS: dict[str, type] = {
    "places": PlaceFields,
    "categories": CategoryUpdate,
    "tags": TagUpdate,
    "events": EventFields,
}


def close_database(cursor: Any, connection: Any) -> None:
    if cursor is not None:
        try:
            cursor.close()
        except Exception:
            logger.debug("Failed to close an admin cursor", exc_info=True)
    if connection is not None:
        try:
            connection.close()
        except Exception:
            logger.debug("Failed to close an admin connection", exc_info=True)


def database_http_error(exc: Exception, action: str) -> HTTPException:
    logger.exception("Admin database operation failed: %s", action)
    if getattr(exc, "errno", None) in {1062, 1451, 1452}:
        return HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Mã dữ liệu bị trùng hoặc dữ liệu đang được tham chiếu ở nơi khác.",
        )
    return HTTPException(status_code=503, detail=f"Không thể {action} lúc này.")


def parse_payload(entity: str, payload: dict[str, Any], creating: bool) -> dict[str, Any]:
    model = (CREATE_MODELS if creating else UPDATE_MODELS)[entity]
    try:
        return model.model_validate(payload).model_dump()
    except ValidationError as exc:
        errors = [
            {key: value for key, value in error.items() if key not in {"input", "ctx"}}
            for error in exc.errors()
        ]
        raise HTTPException(status_code=422, detail=errors) from exc


@router.get("/dashboard")
def get_dashboard() -> dict[str, int]:
    connection = None
    cursor = None
    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)
        cursor.execute(
            """
            SELECT
                (SELECT COUNT(*) FROM Place) AS total_places,
                (SELECT COUNT(*) FROM `User`) AS total_accounts,
                (SELECT COUNT(*) FROM Favorite) AS total_favorites,
                (SELECT COUNT(*) FROM Event) AS total_events
            """
        )
        return cast(dict[str, int], fetchone_dict(cursor))
    except (ConnectionError, MySQLError) as exc:
        raise database_http_error(exc, "tải số liệu tổng quan") from exc
    finally:
        close_database(cursor, connection)


@router.get("/accounts")
def list_accounts(
    q: str = Query(default="", max_length=32),
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> dict[str, Any]:
    connection = None
    cursor = None
    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)
        search = f"%{q.strip()}%"
        cursor.execute("SELECT COUNT(*) AS total FROM `User` WHERE Username LIKE %s", (search,))
        total = cast(dict[str, int], fetchone_dict(cursor))["total"]
        cursor.execute(
            """
            SELECT User_id AS user_id, Username AS username, Display_name AS display_name,
                   Role AS role, Status AS status, Created_at AS created_at
            FROM `User`
            WHERE Username LIKE %s
            ORDER BY Created_at DESC, User_id DESC
            LIMIT %s OFFSET %s
            """,
            (search, limit, offset),
        )
        return {"total": total, "data": cursor.fetchall()}
    except (ConnectionError, MySQLError) as exc:
        raise database_http_error(exc, "tải danh sách tài khoản") from exc
    finally:
        close_database(cursor, connection)


@router.patch("/accounts/{user_id}/status")
def update_account_status(
    user_id: int,
    request: AccountStatusUpdate,
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, str]:
    if user_id == int(current_user["user_id"]):
        raise HTTPException(status_code=403, detail="Không thể tự khóa tài khoản đang sử dụng.")
    connection = None
    cursor = None
    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)
        cursor.execute("SELECT Role FROM `User` WHERE User_id = %s LIMIT 1", (user_id,))
        account = fetchone_dict(cursor)
        if account is None:
            raise HTTPException(status_code=404, detail="Không tìm thấy tài khoản.")
        if account["Role"] != "user":
            raise HTTPException(status_code=403, detail="Admin không thể khóa hoặc đổi vai trò của tài khoản quản trị.")
        status_value = "locked" if request.locked else "active"
        cursor.execute("UPDATE `User` SET Status = %s WHERE User_id = %s", (status_value, user_id))
        connection.commit()
        return {"message": "Đã khóa tài khoản." if request.locked else "Đã mở khóa tài khoản."}
    except HTTPException:
        if connection is not None:
            connection.rollback()
        raise
    except (ConnectionError, MySQLError) as exc:
        if connection is not None:
            connection.rollback()
        raise database_http_error(exc, "cập nhật trạng thái tài khoản") from exc
    finally:
        close_database(cursor, connection)


@router.get("/data/{entity}")
def list_entity_data(
    entity: AdminEntity,
    q: str = Query(default="", max_length=255),
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> dict[str, Any]:
    config = ENTITY_CONFIG[entity]
    connection = None
    cursor = None
    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)
        where = " WHERE " + config["search_column"] + " LIKE %s" if q.strip() else ""
        params = (f"%{q.strip()}%",) if q.strip() else ()
        cursor.execute(
            f"SELECT COUNT(*) AS total FROM ({config['select']}{where}) AS matching_records",
            params,
        )
        count_row = fetchone_dict(cursor)
        if count_row is None:
            raise RuntimeError("Admin record count query returned no row.")
        cursor.execute(
            config["select"] + where + " ORDER BY " + config["order_by"] + " LIMIT %s OFFSET %s",
            (*params, limit, offset),
        )
        records = cursor.fetchall()
        return {"total": int(count_row["total"]), "limit": limit, "offset": offset, "data": records}
    except (ConnectionError, MySQLError) as exc:
        raise database_http_error(exc, "tải dữ liệu quản trị") from exc
    finally:
        close_database(cursor, connection)


def insert_entity(entity: str, values: dict[str, Any]) -> dict[str, str]:
    config = ENTITY_CONFIG[entity]
    record_id = values.pop(config["id_field"])
    fields = config["fields"]
    ordered_fields = [field for field in fields if field in values]
    database_fields = [config["id_column"], *[fields[field] for field in ordered_fields]]
    params = [record_id, *[values[field] for field in ordered_fields]]
    columns = ", ".join(f"`{column}`" for column in database_fields)
    placeholders = ", ".join(["%s"] * len(database_fields))
    connection = None
    cursor = None
    try:
        connection = get_connection()
        cursor = connection.cursor()
        cursor.execute(f"INSERT INTO `{config['table']}` ({columns}) VALUES ({placeholders})", params)
        connection.commit()
        invalidate_search_reference_cache()
        return {"message": "Đã thêm dữ liệu.", "id": record_id}
    except (ConnectionError, MySQLError) as exc:
        if connection is not None:
            connection.rollback()
        raise database_http_error(exc, "thêm dữ liệu") from exc
    finally:
        close_database(cursor, connection)


def update_entity(entity: str, record_id: str, values: dict[str, Any]) -> dict[str, str]:
    config = ENTITY_CONFIG[entity]
    fields = config["fields"]
    assignments = ", ".join(f"`{fields[key]}` = %s" for key in values)
    params = [*values.values(), record_id]
    connection = None
    cursor = None
    try:
        connection = get_connection()
        cursor = connection.cursor()
        cursor.execute(
            f"UPDATE `{config['table']}` SET {assignments} WHERE `{config['id_column']}` = %s",
            params,
        )
        if cursor.rowcount == 0:
            cursor.execute(f"SELECT 1 FROM `{config['table']}` WHERE `{config['id_column']}` = %s", (record_id,))
            if cursor.fetchone() is None:
                raise HTTPException(status_code=404, detail="Không tìm thấy dữ liệu.")
        connection.commit()
        invalidate_search_reference_cache()
        return {"message": "Đã cập nhật dữ liệu."}
    except HTTPException:
        if connection is not None:
            connection.rollback()
        raise
    except (ConnectionError, MySQLError) as exc:
        if connection is not None:
            connection.rollback()
        raise database_http_error(exc, "cập nhật dữ liệu") from exc
    finally:
        close_database(cursor, connection)


def delete_entity(entity: str, record_id: str) -> dict[str, str]:
    if entity == "places":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                "Xóa cứng địa điểm đang bị vô hiệu hóa để bảo vệ review, yêu thích, "
                "lịch sử khám phá và quan hệ tag."
            ),
        )

    config = ENTITY_CONFIG[entity]
    connection = None
    cursor = None
    try:
        connection = get_connection()
        cursor = connection.cursor()
        cursor.execute(f"DELETE FROM `{config['table']}` WHERE `{config['id_column']}` = %s", (record_id,))
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="Không tìm thấy dữ liệu.")
        connection.commit()
        invalidate_search_reference_cache()
        return {"message": "Đã xóa dữ liệu."}
    except HTTPException:
        if connection is not None:
            connection.rollback()
        raise
    except (ConnectionError, MySQLError) as exc:
        if connection is not None:
            connection.rollback()
        raise database_http_error(exc, "xóa dữ liệu") from exc
    finally:
        close_database(cursor, connection)


@router.post("/data/{entity}", status_code=status.HTTP_201_CREATED)
def create_entity_data(entity: AdminEntity, payload: dict[str, Any] = Body(...)) -> dict[str, str]:
    values = parse_payload(entity, payload, creating=True)
    return insert_entity(entity, values)


@router.put("/data/{entity}/{record_id}")
def update_entity_data(entity: AdminEntity, record_id: str, payload: dict[str, Any] = Body(...)) -> dict[str, str]:
    values = parse_payload(entity, payload, creating=False)
    return update_entity(entity, record_id, values)


@router.delete("/data/{entity}/{record_id}")
def delete_entity_data(entity: AdminEntity, record_id: str) -> dict[str, str]:
    return delete_entity(entity, record_id)
