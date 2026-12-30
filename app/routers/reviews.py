import logging
from typing import Any, cast

from fastapi import APIRouter, Depends, HTTPException, Query, status
from mysql.connector import Error as MySQLError
from mysql.connector import errorcode
from mysql.connector.errors import IntegrityError

from app.database.connection import fetchall_dict, fetchone_dict, get_connection
from app.schemas.review import PlaceReviewInput
from app.security import get_current_user

logger = logging.getLogger(__name__)
router = APIRouter(tags=["Place reviews"])

REVIEW_FIELDS = """
    r.Rating AS rating,
    r.Review_text AS comment,
    r.Created_at AS created_at,
    r.Updated_at AS updated_at
"""


def close_database(cursor: Any, connection: Any) -> None:
    if cursor is not None:
        try:
            cursor.close()
        except Exception:
            logger.debug("Failed to close a review cursor", exc_info=True)
    if connection is not None:
        try:
            connection.close()
        except Exception:
            logger.debug("Failed to close a review connection", exc_info=True)


def ensure_place_exists(cursor: Any, place_id: str) -> None:
    cursor.execute("SELECT 1 FROM Place WHERE Place_id = %s LIMIT 1", (place_id,))
    if cursor.fetchone() is None:
        raise HTTPException(status_code=404, detail="Không tìm thấy địa điểm.")


@router.get("/places/{place_id}/reviews")
def list_place_reviews(
    place_id: str,
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> dict[str, Any]:
    connection = None
    cursor = None
    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)
        ensure_place_exists(cursor, place_id)
        cursor.execute(
            """
            SELECT COUNT(*) AS total_reviews, AVG(Rating) AS average_rating
            FROM Place_review
            WHERE Place_id = %s
            """,
            (place_id,),
        )
        summary = cast(dict[str, Any], fetchone_dict(cursor))
        cursor.execute(
            f"""
            SELECT {REVIEW_FIELDS}, u.Display_name AS display_name
            FROM Place_review AS r
            JOIN `User` AS u ON u.User_id = r.User_id
            WHERE r.Place_id = %s
            ORDER BY r.Updated_at DESC, r.User_id
            LIMIT %s OFFSET %s
            """,
            (place_id, limit, offset),
        )
        reviews = fetchall_dict(cursor)
        average = summary["average_rating"]
        return {
            "place_id": place_id,
            "average_rating": round(float(average), 2) if average is not None else None,
            "total_reviews": int(summary["total_reviews"]),
            "limit": limit,
            "offset": offset,
            "data": reviews,
        }
    except HTTPException:
        raise
    except (ConnectionError, MySQLError) as exc:
        logger.exception("Unable to retrieve place reviews")
        raise HTTPException(status_code=503, detail="Không thể tải đánh giá lúc này.") from exc
    finally:
        close_database(cursor, connection)


@router.get("/auth/reviews/{place_id}")
def get_my_place_review(
    place_id: str,
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    connection = None
    cursor = None
    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)
        ensure_place_exists(cursor, place_id)
        cursor.execute(
            f"""
            SELECT {REVIEW_FIELDS}
            FROM Place_review AS r
            WHERE r.Place_id = %s AND r.User_id = %s
            LIMIT 1
            """,
            (place_id, current_user["user_id"]),
        )
        return {"review": cursor.fetchone()}
    except HTTPException:
        raise
    except (ConnectionError, MySQLError) as exc:
        logger.exception("Unable to retrieve the current user's place review")
        raise HTTPException(status_code=503, detail="Không thể tải đánh giá của bạn lúc này.") from exc
    finally:
        close_database(cursor, connection)


@router.post("/places/{place_id}/reviews", status_code=status.HTTP_201_CREATED)
def create_place_review(
    place_id: str,
    review: PlaceReviewInput,
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    connection = None
    cursor = None
    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)
        ensure_place_exists(cursor, place_id)
        cursor.execute(
            """
            INSERT INTO Place_review (User_id, Place_id, Rating, Review_text)
            VALUES (%s, %s, %s, %s)
            """,
            (current_user["user_id"], place_id, review.rating, review.comment),
        )
        cursor.execute(
            f"""
            SELECT {REVIEW_FIELDS}
            FROM Place_review AS r
            WHERE r.Place_id = %s AND r.User_id = %s
            LIMIT 1
            """,
            (place_id, current_user["user_id"]),
        )
        saved_review = cursor.fetchone()
        connection.commit()
        return {"message": "Đã gửi đánh giá.", "review": saved_review}
    except HTTPException:
        if connection is not None:
            connection.rollback()
        raise
    except IntegrityError as exc:
        if connection is not None:
            connection.rollback()
        if exc.errno == errorcode.ER_DUP_ENTRY:
            raise HTTPException(status_code=409, detail="Bạn đã đánh giá địa điểm này.") from exc
        logger.exception("Database integrity error while creating a place review")
        raise HTTPException(status_code=503, detail="Không thể gửi đánh giá lúc này.") from exc
    except (ConnectionError, MySQLError) as exc:
        if connection is not None:
            connection.rollback()
        logger.exception("Unable to create a place review")
        raise HTTPException(status_code=503, detail="Không thể gửi đánh giá lúc này.") from exc
    finally:
        close_database(cursor, connection)


@router.put("/auth/reviews/{place_id}")
def update_my_place_review(
    place_id: str,
    review: PlaceReviewInput,
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    connection = None
    cursor = None
    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)
        cursor.execute(
            """
            UPDATE Place_review
            SET Rating = %s, Review_text = %s
            WHERE Place_id = %s AND User_id = %s
            """,
            (review.rating, review.comment, place_id, current_user["user_id"]),
        )
        if cursor.rowcount == 0:
            cursor.execute(
                """
                SELECT 1 FROM Place_review
                WHERE Place_id = %s AND User_id = %s
                LIMIT 1
                """,
                (place_id, current_user["user_id"]),
            )
            if cursor.fetchone() is None:
                ensure_place_exists(cursor, place_id)
                raise HTTPException(status_code=404, detail="Bạn chưa có đánh giá để chỉnh sửa.")
        cursor.execute(
            f"""
            SELECT {REVIEW_FIELDS}
            FROM Place_review AS r
            WHERE r.Place_id = %s AND r.User_id = %s
            LIMIT 1
            """,
            (place_id, current_user["user_id"]),
        )
        saved_review = cursor.fetchone()
        connection.commit()
        return {"message": "Đã cập nhật đánh giá.", "review": saved_review}
    except HTTPException:
        if connection is not None:
            connection.rollback()
        raise
    except (ConnectionError, MySQLError) as exc:
        if connection is not None:
            connection.rollback()
        logger.exception("Unable to update a place review")
        raise HTTPException(status_code=503, detail="Không thể cập nhật đánh giá lúc này.") from exc
    finally:
        close_database(cursor, connection)


@router.delete("/auth/reviews/{place_id}")
def delete_my_place_review(
    place_id: str,
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, str]:
    connection = None
    cursor = None
    try:
        connection = get_connection()
        cursor = connection.cursor()
        cursor.execute(
            """
            DELETE FROM Place_review
            WHERE Place_id = %s AND User_id = %s
            """,
            (place_id, current_user["user_id"]),
        )
        if cursor.rowcount == 0:
            ensure_place_exists(cursor, place_id)
            raise HTTPException(status_code=404, detail="Bạn chưa có đánh giá để xóa.")
        connection.commit()
        return {"message": "Đã xóa đánh giá."}
    except HTTPException:
        if connection is not None:
            connection.rollback()
        raise
    except (ConnectionError, MySQLError) as exc:
        if connection is not None:
            connection.rollback()
        logger.exception("Unable to delete a place review")
        raise HTTPException(status_code=503, detail="Không thể xóa đánh giá lúc này.") from exc
    finally:
        close_database(cursor, connection)
