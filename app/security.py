import logging
import os
from datetime import datetime, timedelta, timezone
from typing import Any

import jwt
from fastapi import Cookie, Depends, HTTPException, status

from app.database.connection import fetchone_dict, get_connection

logger = logging.getLogger(__name__)

AUTH_COOKIE_NAME = os.getenv("AUTH_COOKIE_NAME", "hcd_session")
JWT_ISSUER = "hanoi-cultural-discovery"


def access_token_ttl_minutes(remember_me: bool = False) -> int:
    setting = "AUTH_REMEMBER_JWT_TTL_MINUTES" if remember_me else "AUTH_JWT_TTL_MINUTES"
    default = "525600" if remember_me else "60"
    try:
        ttl = int(os.getenv(setting, default))
    except ValueError:
        ttl = int(default)
    return min(max(ttl, 5), 525600 if remember_me else 1440)


def cookie_settings() -> tuple[bool, str]:
    app_env = os.getenv("APP_ENV", "development").strip().lower()
    configured_secure = os.getenv("AUTH_COOKIE_SECURE")
    secure = (
        True
        if app_env == "production"
        else (configured_secure or "false").strip().lower() == "true"
    )
    same_site = os.getenv("AUTH_COOKIE_SAMESITE", "lax").lower()
    if same_site not in {"lax", "strict", "none"}:
        same_site = "lax"
    if same_site == "none":
        secure = True
    return secure, same_site


def get_jwt_secret() -> str:
    secret = os.getenv("JWT_SECRET_KEY", "")
    if len(secret.encode("utf-8")) < 32:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Máy chủ chưa được cấu hình JWT_SECRET_KEY an toàn.",
        )
    return secret


def create_access_token(user_id: int, jti: str, remember_me: bool = False) -> tuple[str, datetime]:
    now = datetime.now(timezone.utc)
    expires_at = now + timedelta(minutes=access_token_ttl_minutes(remember_me))
    claims = {
        "sub": str(user_id),
        "jti": jti,
        "iat": now,
        "exp": expires_at,
        "iss": JWT_ISSUER,
    }
    token = jwt.encode(claims, get_jwt_secret(), algorithm="HS256")
    return token, expires_at


def decode_access_token(token: str) -> dict[str, Any]:
    try:
        return jwt.decode(
            token,
            get_jwt_secret(),
            algorithms=["HS256"],
            issuer=JWT_ISSUER,
            options={"require": ["exp", "iat", "sub", "jti", "iss"]},
        )
    except jwt.InvalidTokenError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Phiên đăng nhập không hợp lệ hoặc đã hết hạn.",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc


def get_current_user(
    token: str | None = Cookie(default=None, alias=AUTH_COOKIE_NAME),
) -> dict[str, Any]:
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Bạn cần đăng nhập để tiếp tục.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    claims = decode_access_token(token)
    try:
        user_id = int(claims["sub"])
        jti = str(claims["jti"])
    except (KeyError, TypeError, ValueError) as exc:
        raise HTTPException(status_code=401, detail="Phiên đăng nhập không hợp lệ.") from exc

    connection = None
    cursor = None
    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)
        cursor.execute(
            """
            SELECT
                u.User_id AS user_id,
                u.Username AS username,
                u.Display_name AS display_name,
                u.Dino_name AS dino_name,
                u.Role AS role,
                u.Status AS status,
                u.Created_at AS created_at,
                u.Avatar_url AS avatar_url
            FROM `User` AS u
            JOIN Auth_session AS s ON s.User_id = u.User_id
            WHERE u.User_id = %s
              AND s.Jti = %s
              AND s.Revoked_at IS NULL
              AND s.Expires_at > UTC_TIMESTAMP()
            LIMIT 1
            """,
            (user_id, jti),
        )
        user = fetchone_dict(cursor)
    except ConnectionError as exc:
        raise HTTPException(status_code=503, detail="Không thể kết nối cơ sở dữ liệu.") from exc
    except Exception as exc:
        logger.exception("Unable to validate the authentication session")
        raise HTTPException(status_code=503, detail="Không thể xác thực phiên đăng nhập.") from exc
    finally:
        if cursor is not None:
            try:
                cursor.close()
            except Exception:
                logger.debug("Failed to close the auth lookup cursor", exc_info=True)
        if connection is not None:
            try:
                connection.close()
            except Exception:
                logger.debug("Failed to close the auth lookup connection", exc_info=True)

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Phiên đăng nhập đã bị thu hồi hoặc hết hạn.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if user["status"] != "active":
        raise HTTPException(status_code=403, detail="Tài khoản đã bị khóa.")
    return user


def require_admin(current_user: dict[str, Any] = Depends(get_current_user)) -> dict[str, Any]:
    if current_user["role"] != "admin":
        raise HTTPException(status_code=403, detail="Bạn không có quyền quản trị.")
    return current_user
