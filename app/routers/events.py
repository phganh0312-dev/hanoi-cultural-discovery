
import logging
from fastapi import APIRouter, HTTPException, Query
from app.database.connection import get_connection

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/events", tags=["Events"])


@router.get("/")
def get_events(
    limit: int = Query(default=500, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
):
    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)
        cursor.execute("SELECT COUNT(*) AS total FROM Event")
        total = int(cursor.fetchone()["total"])

        query = """
            SELECT
                Event_id,
                Place_id,
                Name,
                Event_type,
                Description,
                Registration_url,
                Min_price,
                Max_price
            FROM Event
            ORDER BY Event_id
            LIMIT %s OFFSET %s
        """

        cursor.execute(query, (limit, offset))
        events = cursor.fetchall()

        return {
            "total": total,
            "limit": limit,
            "offset": offset,
            "data": events
        }

    except ConnectionError as exc:
        logger.exception("Database unavailable while retrieving events")
        raise HTTPException(
            status_code=503,
            detail="Không thể lấy danh sách sự kiện lúc này."
        ) from exc
    except Exception:
        logger.exception("Error while retrieving events")
        raise HTTPException(
            status_code=500,
            detail="Không thể lấy danh sách sự kiện."
        )

    finally:
        if cursor is not None:
            cursor.close()
        if connection is not None:
            connection.close()

@router.get("/{event_id}/schedules")
def get_event_schedules(
    event_id: str,
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
):
    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)
        cursor.execute(
            "SELECT COUNT(*) AS total FROM Event_Schedule WHERE Event_id = %s",
            (event_id,),
        )
        total = int(cursor.fetchone()["total"])

        query = """
            SELECT
                Schedule_id,
                Event_id,
                Day_of_week,
                Start_time,
                End_time,
                Start_date,
                End_date
            FROM Event_Schedule
            WHERE Event_id = %s
            ORDER BY Schedule_id
            LIMIT %s OFFSET %s
        """

        cursor.execute(query, (event_id, limit, offset))
        schedules = cursor.fetchall()

        return {
            "event_id": event_id,
            "total": total,
            "limit": limit,
            "offset": offset,
            "data": schedules
        }

    except ConnectionError as exc:
        logger.exception("Database unavailable while retrieving event schedules")
        raise HTTPException(
            status_code=503,
            detail="Không thể lấy lịch trình sự kiện lúc này."
        ) from exc
    except Exception:
        logger.exception("Error while retrieving event schedules")
        raise HTTPException(
            status_code=500,
            detail="Không thể lấy lịch trình sự kiện."
        )

    finally:
        if cursor is not None:
            cursor.close()
        if connection is not None:
            connection.close()
