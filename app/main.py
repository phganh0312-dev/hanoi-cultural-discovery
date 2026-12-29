import os

from fastapi import FastAPI, HTTPException, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from app.routers.places import router as places_router
from app.routers.categories import router as categories_router
from app.routers.tags import router as tags_router
from app.routers.events import router as events_router
from app.routers.auth import router as auth_router
from app.routers.admin import UPLOAD_DIRECTORY, router as admin_router
from app.routers.reviews import router as reviews_router
from app.routers.assistant import router as assistant_router
from app.routers.memories import router as memories_router
from fastapi.staticfiles import StaticFiles

from app.database.connection import get_connection
from app.services.rate_limit import InMemoryRateLimiter

app = FastAPI(
    title="Hanoi Cultural Map",
    description="Khám phá các địa điểm giao lưu văn hóa tại Hà Nội.",
)

auth_rate_limiter = InMemoryRateLimiter()
AUTH_RATE_LIMITS = {
    ("POST", "/auth/login"): ("auth-login", 10, 60),
    ("POST", "/auth/register"): ("auth-register", 5, 60),
}


@app.exception_handler(RequestValidationError)
async def sanitized_validation_error_handler(
    request: Request,
    exc: RequestValidationError,
) -> JSONResponse:
    errors = [
        {key: value for key, value in error.items() if key not in {"input", "ctx"}}
        for error in exc.errors()
    ]
    return JSONResponse(status_code=422, content={"detail": jsonable_encoder(errors)})


@app.middleware("http")
async def auth_rate_limit_middleware(request: Request, call_next):
    config = AUTH_RATE_LIMITS.get((request.method.upper(), request.url.path))
    if config is not None:
        bucket, limit, window_seconds = config
        try:
            auth_rate_limiter.check(request, bucket, limit, window_seconds)
        except HTTPException as exc:
            return JSONResponse(
                status_code=exc.status_code,
                content={"detail": exc.detail},
                headers=exc.headers,
            )
    return await call_next(request)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        origin.strip()
        for origin in os.getenv(
            "CORS_ALLOWED_ORIGINS",
            "http://localhost:5173,http://127.0.0.1:5173",
        ).split(",")
        if origin.strip()
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(places_router)
app.include_router(categories_router)
app.include_router(tags_router)
app.include_router(events_router)
app.include_router(auth_router)
app.include_router(admin_router)
app.include_router(reviews_router)
app.include_router(assistant_router)
app.include_router(memories_router)
app.mount("/media", StaticFiles(directory=str(UPLOAD_DIRECTORY)), name="media")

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
