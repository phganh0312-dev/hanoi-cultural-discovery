
import logging

from fastapi import APIRouter, HTTPException

from app.database.connection import get_connection

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/tags",
    tags=["Tags"]
)


@router.get("/")
def get_tags():
    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)

        query = """
            SELECT
                Tag_id,
                Name,
                Tag_group,
                Description
            FROM Tag
            ORDER BY Tag_id
        """

        cursor.execute(query)
        tags = cursor.fetchall()

        return {
            "total": len(tags),
            "data": tags
        }

    except Exception:
        logger.exception("Error while retrieving tags")
        raise HTTPException(
            status_code=500,
            detail="Không thể lấy danh sách đặc điểm."
        )

    finally:
        if cursor is not None:
            cursor.close()

        if connection is not None and connection.is_connected():
            connection.close()
