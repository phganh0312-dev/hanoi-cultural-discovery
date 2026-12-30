import logging
from typing import Any

from fastapi import APIRouter, HTTPException, Query

from app.database.connection import fetchall_dict, fetchone_dict, get_connection

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/places", tags=["Places"])


def fetch_tags_by_place(cursor: Any, place_ids: list[str]) -> dict[str, list[dict[str, Any]]]:
    tags_by_place = {str(place_id): [] for place_id in place_ids}
    if not place_ids:
        return tags_by_place

    placeholders = ", ".join(["%s"] * len(place_ids))
    cursor.execute(
        f"""
        SELECT
            pt.Place_id,
            t.Tag_id,
            t.Name,
            t.Tag_group,
            t.Description
        FROM Place_Tag AS pt
        JOIN Tag AS t ON t.Tag_id = pt.Tag_id
        WHERE pt.Place_id IN ({placeholders})
        ORDER BY pt.Place_id, t.Tag_id
        """,
        tuple(place_ids),
    )
    for row in fetchall_dict(cursor):
        tags_by_place.setdefault(str(row["Place_id"]), []).append(
            {
                "Tag_id": row["Tag_id"],
                "Name": row["Name"],
                "Tag_group": row["Tag_group"],
                "Description": row["Description"],
            }
        )
    return tags_by_place


@router.get("/")
def get_places(
    keyword: str | None = None,
    category_id: str | None = None,
    ward: str | None = None,
    tag_id: str | None = None,
    limit: int = Query(default=500, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
) -> dict[str, Any]:
    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)
        select_query = """
            SELECT
                p.Place_id,
                p.Name,
                p.Category_id,
                c.Name AS Category_name,
                p.Address,
                p.Ward,
                p.Latitude,
                p.Longitude,
                p.Min_price,
                p.Max_price,
                p.Opening_days,
                p.Open_time,
                p.Close_time,
                p.Description,
                p.Image_url,
                p.Information_page,
                p.Phone
            FROM Place AS p
            LEFT JOIN Category AS c ON c.Category_id = p.Category_id
        """
        where_query = " WHERE 1 = 1"
        params: list[Any] = []

        if keyword and keyword.strip():
            search_value = f"%{keyword.strip()}%"
            where_query += """
                AND (
                    p.Name LIKE %s
                    OR p.Address LIKE %s
                    OR p.Description LIKE %s
                    OR p.Ward LIKE %s
                    OR c.Name LIKE %s
                    OR EXISTS (
                        SELECT 1
                        FROM Place_Tag AS search_pt
                        JOIN Tag AS search_t ON search_t.Tag_id = search_pt.Tag_id
                        WHERE search_pt.Place_id = p.Place_id
                          AND (
                              search_t.Name LIKE %s
                              OR search_t.Tag_group LIKE %s
                              OR search_t.Description LIKE %s
                          )
                    )
                )
            """
            params.extend([search_value] * 8)

        if category_id:
            where_query += " AND p.Category_id = %s"
            params.append(category_id)

        if ward and ward.strip():
            where_query += " AND p.Ward LIKE %s"
            params.append(f"%{ward.strip()}%")

        if tag_id:
            where_query += """
                AND EXISTS (
                    SELECT 1
                    FROM Place_Tag AS filter_pt
                    WHERE filter_pt.Place_id = p.Place_id
                      AND filter_pt.Tag_id = %s
                )
            """
            params.append(tag_id)

        cursor.execute(
            "SELECT COUNT(*) AS total "
            + select_query[select_query.index("FROM Place AS p") :]
            + where_query,
            tuple(params),
        )
        total = int(fetchone_dict(cursor)["total"])
        query = select_query + where_query + " ORDER BY p.Place_id LIMIT %s OFFSET %s"
        cursor.execute(query, (*params, limit, offset))
        places = fetchall_dict(cursor)

        tags_by_place = fetch_tags_by_place(cursor, [str(place["Place_id"]) for place in places])
        for place in places:
            place["Tags"] = tags_by_place.get(str(place["Place_id"]), [])

        return {"total": total, "limit": limit, "offset": offset, "data": places}
    except ConnectionError as exc:
        logger.exception("Database unavailable while retrieving places")
        raise HTTPException(status_code=503, detail="Không thể tìm kiếm địa điểm lúc này.") from exc
    except Exception as exc:
        logger.exception("Error while retrieving places")
        raise HTTPException(status_code=500, detail="Không thể tìm kiếm địa điểm.") from exc
    finally:
        if cursor is not None:
            cursor.close()
        if connection is not None:
            connection.close()


@router.get("/{place_id}")
def get_place_detail(place_id: str) -> dict[str, Any]:
    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)
        cursor.execute(
            """
            SELECT
                p.Place_id,
                p.Name,
                p.Category_id,
                c.Name AS Category_name,
                p.Address,
                p.Ward,
                p.Latitude,
                p.Longitude,
                p.Min_price,
                p.Max_price,
                p.Opening_days,
                p.Open_time,
                p.Close_time,
                p.Description,
                p.Image_url,
                p.Information_page,
                p.Phone
            FROM Place AS p
            LEFT JOIN Category AS c ON c.Category_id = p.Category_id
            WHERE p.Place_id = %s
            LIMIT 1
            """,
            (place_id,),
        )
        place = fetchone_dict(cursor)
        if place is None:
            raise HTTPException(status_code=404, detail="Không tìm thấy địa điểm.")

        place["Tags"] = fetch_tags_by_place(cursor, [str(place_id)]).get(str(place_id), [])
        return place
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Error while retrieving place detail")
        raise HTTPException(status_code=500, detail="Không thể lấy thông tin địa điểm.") from exc
    finally:
        if cursor is not None:
            cursor.close()
        if connection is not None:
            connection.close()


@router.get("/{place_id}/tags")
def get_place_tags(place_id: str) -> dict[str, Any]:
    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)
        tags = fetch_tags_by_place(cursor, [str(place_id)]).get(str(place_id), [])

        if not tags:
            cursor.execute("SELECT Place_id FROM Place WHERE Place_id = %s LIMIT 1", (place_id,))
            if cursor.fetchone() is None:
                raise HTTPException(status_code=404, detail="Không tìm thấy địa điểm.")

        return {"place_id": place_id, "total": len(tags), "data": tags}
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Error while retrieving place tags")
        raise HTTPException(status_code=500, detail="Không thể lấy đặc điểm của địa điểm.") from exc
    finally:
        if cursor is not None:
            cursor.close()
        if connection is not None:
            connection.close()
