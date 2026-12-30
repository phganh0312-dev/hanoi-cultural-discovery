
from fastapi import APIRouter, HTTPException
import logging

from app.database.connection import get_connection

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/categories",
    tags=["Categories"]
)


@router.get("/")
def get_categories():
    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)

        query = """
            SELECT Category_id, Name
            FROM Category
            ORDER BY Category_id
        """

        cursor.execute(query)
        categories = cursor.fetchall()

        return {
            "total": len(categories),
            "data": categories
        }

    except ConnectionError as exc:
        logger.exception("Database unavailable while retrieving categories")
        raise HTTPException(
            status_code=503,
            detail="Không thể lấy danh sách danh mục lúc này."
        ) from exc
    except Exception:
        logger.exception("Error while retrieving categories")
        raise HTTPException(
            status_code=500,
            detail="Không thể lấy danh sách danh mục."
        )

    finally:
        if cursor is not None:
            cursor.close()

        if connection is not None:
            connection.close()
