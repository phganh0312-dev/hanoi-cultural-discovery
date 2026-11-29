from fastapi import FastAPI, HTTPException

from app.database.connection import get_connection

app = FastAPI(
    title="Hanoi Cultural Map",
    description="Khám phá các địa điểm giao lưu văn hóa tại Hà Nội.",
)


@app.get("/")
def root() -> dict[str, str]:
    return {"message": "Hanoi Cultural Map API is running."}


@app.get("/health/db")
def database_health() -> dict[str, str]:
    try:
        connection = get_connection()
    except ConnectionError as exc:
        raise HTTPException(
            status_code=503,
            detail="Không thể kết nối cơ sở dữ liệu.",
        ) from exc

    try:
        return {"status": "ok", "database": "connected"}
    finally:
        connection.close()
