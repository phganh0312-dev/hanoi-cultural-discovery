
import logging
from fastapi import APIRouter, HTTPException
from app.database.connection import get_connection

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/events", tags=["Events"])


@router.get("/")
def get_events():
    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)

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
        """

        cursor.execute(query)
        events = cursor.fetchall()

        return {
            "total": len(events),
            "data": events
        }

    except Exception:
        logger.exception("Error while retrieving events")
        raise HTTPException(
            status_code=500,
            detail="Không thể lấy danh sách sự kiện."
        )

    finally:
        if cursor is not None:
            cursor.close()
        if connection is not None and connection.is_connected():
            connection.close()

@router.get("/{event_id}/schedules")
def get_event_schedules(event_id: str):
    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)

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
        """

        cursor.execute(query, (event_id,))
        schedules = cursor.fetchall()

        return {
            "event_id": event_id,
            "total": len(schedules),
            "data": schedules
        }

    except Exception:
        logger.exception("Error while retrieving event schedules")
        raise HTTPException(
            status_code=500,
            detail="Không thể lấy lịch trình sự kiện."
        )

    finally:
        if cursor is not None:
            cursor.close()
        if connection is not None and connection.is_connected():
            connection.close()
