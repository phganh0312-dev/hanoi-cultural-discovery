import asyncio
import logging
import uuid
from datetime import datetime, timezone
from typing import Any, Literal, TypedDict, cast

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from fastapi import APIRouter, Cookie, Depends, File, HTTPException, Request, Response, UploadFile, status
from fastapi.responses import JSONResponse
from mysql.connector import Error as MySQLError
from mysql.connector import errorcode
from mysql.connector.errors import IntegrityError

from app.database.connection import fetchone_dict, get_connection
from app.schemas.auth import (
    AccountResponse,
    AuthResponse,
    ChangePasswordRequest,
    CompanionNameUpdateRequest,
    LoginRequest,
    ProfileUpdateRequest,
    RegisterRequest,
)
from app.services.image_upload import ImageUploadError, MAX_IMAGE_BYTES, delete_uploaded_image, store_image
from app.security import (
    AUTH_COOKIE_NAME,
    access_token_ttl_minutes,
    cookie_settings,
    create_access_token,
    decode_access_token,
    get_current_user,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/auth", tags=["Authentication"])

password_hasher = PasswordHasher(time_cost=3, memory_cost=65536, parallelism=2)
dummy_password_hash = password_hasher.hash("not-a-real-account-password")

SameSite = Literal["lax", "strict", "none"]


class UserRow(TypedDict):
    user_id: int
    username: str
    display_name: str
    dino_name: str
    role: Literal["user", "admin"]
    status: Literal["active", "locked"]
    created_at: datetime
    avatar_url: str | None


class LoginUserRow(UserRow):
    password_hash: str | None


PUBLIC_USER_FIELDS = """
    User_id AS user_id,
    Username AS username,
    Display_name AS display_name,
    Dino_name AS dino_name,
    Role AS role,
    Status AS status,
    Created_at AS created_at,
    Avatar_url AS avatar_url
"""


def close_database(cursor: Any, connection: Any) -> None:
    """Close database resources without masking the route's original result."""
    if cursor is not None:
        try:
            cursor.close()
        except Exception:
            logger.debug("Failed to close an authentication cursor", exc_info=True)
    if connection is not None:
        try:
            connection.close()
        except Exception:
            logger.debug("Failed to close an authentication connection", exc_info=True)


def rollback_database(connection: Any) -> None:
    if connection is not None:
        try:
            connection.rollback()
        except Exception:
            logger.debug("Failed to roll back an authentication transaction", exc_info=True)


def set_auth_cookie(response: Response, token: str, remember_me: bool) -> None:
    secure, configured_same_site = cookie_settings()
    same_site = cast(SameSite, configured_same_site)
    ttl_seconds = access_token_ttl_minutes(remember_me) * 60
    response.set_cookie(
        key=AUTH_COOKIE_NAME,
        value=token,
        max_age=ttl_seconds if remember_me else None,
        httponly=True,
        secure=secure,
        samesite=same_site,
        path="/",
    )


def delete_auth_cookie(response: Response) -> None:
    secure, configured_same_site = cookie_settings()
    same_site = cast(SameSite, configured_same_site)
    response.delete_cookie(
        key=AUTH_COOKIE_NAME,
        path="/",
        httponly=True,
        secure=secure,
        samesite=same_site,
    )


@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
def register(request: RegisterRequest) -> AuthResponse:
    username = request.username.strip()
    display_name = request.display_name or username
    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)
        cursor.execute("SELECT User_id FROM `User` WHERE Username = %s LIMIT 1", (username,))
        if cursor.fetchone() is not None:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Username đã tồn tại.")

        # Hash only after the duplicate check; Argon2 is intentionally expensive.
        password_hash = password_hasher.hash(request.password)
        cursor.execute(
            """
            INSERT INTO `User` (Username, Password_hash, Display_name, Role, Status)
            VALUES (%s, %s, %s, 'user', 'active')
            """,
            (username, password_hash, display_name),
        )
        user_id = cursor.lastrowid
        if user_id is None:
            raise RuntimeError("Database did not return the new user ID")

        cursor.execute(
            f"SELECT {PUBLIC_USER_FIELDS} FROM `User` WHERE User_id = %s LIMIT 1",
            (user_id,),
        )
        row = cast(UserRow | None, cursor.fetchone())
        if row is None:
            raise RuntimeError("Unable to read the newly created account")
        account = AccountResponse.model_validate(row)

        # Commit only after the response data is ready, so failed reads roll back
        # the insert instead of leaving an account behind after a 500 response.
        connection.commit()
        return AuthResponse(message="Tạo tài khoản thành công.", user=account)
    except HTTPException:
        rollback_database(connection)
        raise
    except IntegrityError as exc:
        rollback_database(connection)
        if exc.errno == errorcode.ER_DUP_ENTRY:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Username đã tồn tại.") from exc
        logger.exception("Database integrity error while registering a user")
        raise HTTPException(status_code=500, detail="Không thể tạo tài khoản.") from exc
    except ConnectionError as exc:
        rollback_database(connection)
        raise HTTPException(status_code=503, detail="Không thể kết nối cơ sở dữ liệu.") from exc
    except MySQLError as exc:
        rollback_database(connection)
        logger.exception("Database error while registering a user")
        raise HTTPException(status_code=503, detail="Không thể tạo tài khoản lúc này.") from exc
    except Exception as exc:
        rollback_database(connection)
        logger.exception("Unable to register a user")
        raise HTTPException(status_code=500, detail="Không thể tạo tài khoản.") from exc
    finally:
        close_database(cursor, connection)


@router.post("/login", response_model=AuthResponse)
def login(request: LoginRequest, response: Response) -> AuthResponse:
    connection = None
    cursor = None
    row: LoginUserRow | None = None

    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)
        cursor.execute(
            f"SELECT {PUBLIC_USER_FIELDS}, Password_hash AS password_hash "
            "FROM `User` WHERE Username = %s LIMIT 1",
            (request.username.strip(),),
        )
        row = cast(LoginUserRow | None, cursor.fetchone())
    except ConnectionError as exc:
        raise HTTPException(status_code=503, detail="Không thể kết nối cơ sở dữ liệu.") from exc
    except MySQLError as exc:
        logger.exception("Database error while looking up a login account")
        raise HTTPException(status_code=503, detail="Không thể xác thực tài khoản lúc này.") from exc
    except Exception as exc:
        logger.exception("Unable to look up a login account")
        raise HTTPException(status_code=503, detail="Không thể xác thực tài khoản lúc này.") from exc
    finally:
        close_database(cursor, connection)

    # A fixed Argon2 hash makes the missing-user path take a similar amount of
    # time. A damaged stored hash is handled the same way as a wrong password.
    candidate_hash = row["password_hash"] if row is not None else None
    stored_hash = candidate_hash if isinstance(candidate_hash, str) else dummy_password_hash
    try:
        password_hasher.verify(stored_hash, request.password)
        password_matches = row is not None and stored_hash != dummy_password_hash
    except (VerificationError, InvalidHashError):
        password_matches = False

    if not password_matches or row is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Username hoặc mật khẩu không chính xác.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if row["status"] != "active":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Tài khoản đã bị khóa.")

    user_id = int(row["user_id"])
    jti = str(uuid.uuid4())
    token, expires_at = create_access_token(user_id, jti, request.remember_me)
    expires_at_utc = expires_at.astimezone(timezone.utc).replace(tzinfo=None)

    connection = None
    cursor = None
    try:
        connection = get_connection()
        cursor = connection.cursor()
        cursor.execute(
            """
            DELETE FROM Auth_session
            WHERE Expires_at < UTC_TIMESTAMP()
               OR Revoked_at < UTC_TIMESTAMP() - INTERVAL 7 DAY
            """
        )
        cursor.execute(
            """
            INSERT INTO Auth_session (Jti, User_id, Expires_at)
            VALUES (%s, %s, %s)
            """,
            (jti, user_id, expires_at_utc),
        )
        connection.commit()
    except ConnectionError as exc:
        rollback_database(connection)
        raise HTTPException(status_code=503, detail="Không thể mở phiên đăng nhập.") from exc
    except MySQLError as exc:
        rollback_database(connection)
        logger.exception("Database error while creating an authentication session")
        raise HTTPException(status_code=503, detail="Không thể mở phiên đăng nhập.") from exc
    except Exception as exc:
        rollback_database(connection)
        logger.exception("Unable to create an authentication session")
        raise HTTPException(status_code=503, detail="Không thể mở phiên đăng nhập.") from exc
    finally:
        close_database(cursor, connection)

    set_auth_cookie(response, token, request.remember_me)
    return AuthResponse(
        message="Đăng nhập thành công.",
        user=AccountResponse.model_validate(row),
        expires_in=access_token_ttl_minutes(request.remember_me) * 60,
    )


@router.post("/logout", response_model=None)
def logout(token: str | None = Cookie(default=None, alias=AUTH_COOKIE_NAME)) -> JSONResponse:
    if not token:
        response = JSONResponse(content={"message": "Đã đăng xuất."})
        delete_auth_cookie(response)
        return response

    try:
        claims = decode_access_token(token)
    except HTTPException as exc:
        if exc.status_code != status.HTTP_401_UNAUTHORIZED:
            response = JSONResponse(
                status_code=exc.status_code,
                content={"detail": exc.detail},
            )
            delete_auth_cookie(response)
            return response
        # Expired or malformed cookies should not prevent the browser from
        # clearing its local session state.
        claims = None

    session: tuple[int, str] | None = None
    if claims is not None:
        try:
            user_id = int(claims["sub"])
            jti = str(claims["jti"])
            uuid.UUID(jti)
            if user_id < 1:
                raise ValueError("Invalid user ID in token")
            session = (user_id, jti)
        except (KeyError, TypeError, ValueError):
            claims = None

    if session is not None:
        user_id, jti = session
        connection = None
        cursor = None
        try:
            connection = get_connection()
            cursor = connection.cursor()
            cursor.execute(
                """
                UPDATE Auth_session
                SET Revoked_at = UTC_TIMESTAMP()
                WHERE Jti = %s AND User_id = %s AND Revoked_at IS NULL
                """,
                (jti, user_id),
            )
            connection.commit()
        except (ConnectionError, MySQLError):
            rollback_database(connection)
            logger.exception("Unable to revoke the authentication session")
            response = JSONResponse(
                status_code=503,
                content={"detail": "Không thể thu hồi phiên đăng nhập lúc này."},
            )
            delete_auth_cookie(response)
            return response
        except Exception:
            rollback_database(connection)
            logger.exception("Unable to revoke the authentication session")
            response = JSONResponse(
                status_code=503,
                content={"detail": "Không thể thu hồi phiên đăng nhập lúc này."},
            )
            delete_auth_cookie(response)
            return response
        finally:
            close_database(cursor, connection)

    response = JSONResponse(content={"message": "Đã đăng xuất."})
    delete_auth_cookie(response)
    return response


@router.get("/me", response_model=AccountResponse)
def current_account(current_user: dict[str, Any] = Depends(get_current_user)) -> AccountResponse:
    return AccountResponse.model_validate(current_user)


@router.post("/me/avatar", response_model=AccountResponse)
async def upload_profile_avatar(
    request: Request,
    file: UploadFile = File(...),
    current_user: dict[str, Any] = Depends(get_current_user),
) -> AccountResponse:
    content = await file.read(MAX_IMAGE_BYTES + 1)
    await file.close()
    try:
        relative_path, _, _ = await asyncio.to_thread(store_image, content, "avatars")
    except ImageUploadError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.detail) from exc
    except OSError as exc:
        logger.exception("Unable to store a profile avatar")
        raise HTTPException(status_code=503, detail="Không thể lưu ảnh đại diện lúc này.") from exc

    avatar_url = f"{str(request.base_url).rstrip('/')}{relative_path}"
    connection = None
    cursor = None
    try:
        connection = get_connection()
        cursor = connection.cursor()
        cursor.execute("UPDATE `User` SET Avatar_url = %s WHERE User_id = %s", (avatar_url, current_user["user_id"]))
        connection.commit()
    except (ConnectionError, MySQLError) as exc:
        rollback_database(connection)
        delete_uploaded_image(avatar_url, "avatars")
        logger.exception("Unable to update a profile avatar")
        raise HTTPException(status_code=503, detail="Không thể cập nhật ảnh đại diện lúc này.") from exc
    finally:
        close_database(cursor, connection)

    delete_uploaded_image(current_user.get("avatar_url"), "avatars")
    return AccountResponse.model_validate({**current_user, "avatar_url": avatar_url})


@router.delete("/me/avatar", response_model=AccountResponse)
def remove_profile_avatar(current_user: dict[str, Any] = Depends(get_current_user)) -> AccountResponse:
    connection = None
    cursor = None
    try:
        connection = get_connection()
        cursor = connection.cursor()
        cursor.execute("UPDATE `User` SET Avatar_url = NULL WHERE User_id = %s", (current_user["user_id"],))
        connection.commit()
    except (ConnectionError, MySQLError) as exc:
        rollback_database(connection)
        logger.exception("Unable to remove a profile avatar")
        raise HTTPException(status_code=503, detail="Không thể gỡ ảnh đại diện lúc này.") from exc
    finally:
        close_database(cursor, connection)

    delete_uploaded_image(current_user.get("avatar_url"), "avatars")
    return AccountResponse.model_validate({**current_user, "avatar_url": None})


@router.patch("/me", response_model=AccountResponse)
def update_current_account(
    request: ProfileUpdateRequest,
    current_user: dict[str, Any] = Depends(get_current_user),
) -> AccountResponse:
    connection = None
    cursor = None
    try:
        connection = get_connection()
        cursor = connection.cursor()
        cursor.execute(
            "UPDATE `User` SET Display_name = %s WHERE User_id = %s",
            (request.display_name, current_user["user_id"]),
        )
        connection.commit()
        return AccountResponse.model_validate({**current_user, "display_name": request.display_name})
    except (ConnectionError, MySQLError) as exc:
        rollback_database(connection)
        logger.exception("Unable to update the account display name")
        raise HTTPException(status_code=503, detail="Không thể cập nhật hồ sơ lúc này.") from exc
    finally:
        close_database(cursor, connection)


@router.patch("/me/companion-name", response_model=AccountResponse)
def update_current_companion_name(
    request: CompanionNameUpdateRequest,
    current_user: dict[str, Any] = Depends(get_current_user),
) -> AccountResponse:
    connection = None
    cursor = None
    try:
        connection = get_connection()
        cursor = connection.cursor()
        cursor.execute(
            "UPDATE `User` SET Dino_name = %s WHERE User_id = %s",
            (request.dino_name, current_user["user_id"]),
        )
        connection.commit()
        return AccountResponse.model_validate({**current_user, "dino_name": request.dino_name})
    except (ConnectionError, MySQLError) as exc:
        rollback_database(connection)
        logger.exception("Unable to update the companion name")
        raise HTTPException(status_code=503, detail="Không thể cập nhật tên khủng long lúc này.") from exc
    finally:
        close_database(cursor, connection)


@router.post("/change-password")
def change_current_password(
    request: ChangePasswordRequest,
    current_user: dict[str, Any] = Depends(get_current_user),
    token: str | None = Cookie(default=None, alias=AUTH_COOKIE_NAME),
) -> dict[str, str]:
    connection = None
    cursor = None
    stored_hash = None
    user_id = int(current_user["user_id"])
    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)
        cursor.execute("SELECT Password_hash AS password_hash FROM `User` WHERE User_id = %s LIMIT 1", (user_id,))
        row = fetchone_dict(cursor)
        stored_hash = row["password_hash"] if row else None
    except (ConnectionError, MySQLError) as exc:
        logger.exception("Unable to read the password hash for a password change")
        raise HTTPException(status_code=503, detail="Không thể đổi mật khẩu lúc này.") from exc
    finally:
        close_database(cursor, connection)

    try:
        password_matches = isinstance(stored_hash, str) and password_hasher.verify(
            stored_hash, request.current_password
        )
    except (VerificationError, InvalidHashError):
        password_matches = False

    if not password_matches:
        raise HTTPException(status_code=400, detail="Mật khẩu hiện tại không chính xác.")
    if request.current_password == request.new_password:
        raise HTTPException(status_code=400, detail="Mật khẩu mới cần khác mật khẩu hiện tại.")
    if not token:
        raise HTTPException(status_code=401, detail="Bạn cần đăng nhập để tiếp tục.")
    current_jti = str(decode_access_token(token)["jti"])

    new_hash = password_hasher.hash(request.new_password)
    connection = None
    cursor = None
    try:
        connection = get_connection()
        cursor = connection.cursor()
        cursor.execute(
            "UPDATE `User` SET Password_hash = %s WHERE User_id = %s AND Password_hash = %s",
            (new_hash, user_id, stored_hash),
        )
        if cursor.rowcount != 1:
            rollback_database(connection)
            raise HTTPException(status_code=409, detail="Mật khẩu đã thay đổi. Hãy đăng nhập lại rồi thử lần nữa.")
        cursor.execute(
            """
            UPDATE Auth_session
            SET Revoked_at = UTC_TIMESTAMP()
            WHERE User_id = %s AND Jti <> %s AND Revoked_at IS NULL
            """,
            (user_id, current_jti),
        )
        connection.commit()
        return {"message": "Đổi mật khẩu thành công. Các phiên đăng nhập khác đã bị thu hồi."}
    except HTTPException:
        raise
    except (ConnectionError, MySQLError) as exc:
        rollback_database(connection)
        logger.exception("Unable to save a new password")
        raise HTTPException(status_code=503, detail="Không thể đổi mật khẩu lúc này.") from exc
    finally:
        close_database(cursor, connection)


PLACE_LIST_FIELDS = """
    p.Place_id AS place_id,
    p.Name AS name,
    p.Image_url AS image_url,
    p.Category_id AS category_id,
    c.Name AS category_name,
    p.Address AS address,
    p.Ward AS ward,
    p.Latitude AS latitude,
    p.Longitude AS longitude,
    p.Description AS description,
    p.Open_time AS open_time,
    p.Close_time AS close_time
"""


@router.get("/favorites")
def get_favorite_places(current_user: dict[str, Any] = Depends(get_current_user)) -> dict[str, Any]:
    connection = None
    cursor = None
    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)
        cursor.execute(
            f"""
            SELECT {PLACE_LIST_FIELDS}, f.Favorite_id AS favorite_id, f.Created_at AS saved_at
            FROM Favorite AS f
            JOIN Place AS p ON p.Place_id = f.Place_id
            LEFT JOIN Category AS c ON c.Category_id = p.Category_id
            WHERE f.User_id = %s
            ORDER BY f.Created_at DESC, p.Name
            """,
            (current_user["user_id"],),
        )
        places = cursor.fetchall()
        return {"total": len(places), "data": places}
    except (ConnectionError, MySQLError) as exc:
        logger.exception("Unable to retrieve favorite places")
        raise HTTPException(status_code=503, detail="Không thể tải địa điểm yêu thích lúc này.") from exc
    finally:
        close_database(cursor, connection)


@router.post("/favorites/{place_id}", status_code=status.HTTP_201_CREATED)
def add_favorite_place(
    place_id: str,
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, str]:
    connection = None
    cursor = None
    try:
        connection = get_connection()
        cursor = connection.cursor()
        cursor.execute("SELECT Place_id FROM Place WHERE Place_id = %s LIMIT 1", (place_id,))
        if cursor.fetchone() is None:
            raise HTTPException(status_code=404, detail="Không tìm thấy địa điểm.")
        cursor.execute(
            "INSERT IGNORE INTO Favorite (User_id, Place_id) VALUES (%s, %s)",
            (current_user["user_id"], place_id),
        )
        connection.commit()
        return {"message": "Đã lưu địa điểm yêu thích."}
    except HTTPException:
        rollback_database(connection)
        raise
    except (ConnectionError, MySQLError) as exc:
        rollback_database(connection)
        logger.exception("Unable to save a favorite place")
        raise HTTPException(status_code=503, detail="Không thể lưu địa điểm lúc này.") from exc
    finally:
        close_database(cursor, connection)


@router.delete("/favorites/{place_id}")
def remove_favorite_place(
    place_id: str,
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, str]:
    connection = None
    cursor = None
    try:
        connection = get_connection()
        cursor = connection.cursor()
        cursor.execute(
            "DELETE FROM Favorite WHERE User_id = %s AND Place_id = %s",
            (current_user["user_id"], place_id),
        )
        connection.commit()
        return {"message": "Đã bỏ địa điểm khỏi danh sách yêu thích."}
    except (ConnectionError, MySQLError) as exc:
        rollback_database(connection)
        logger.exception("Unable to remove a favorite place")
        raise HTTPException(status_code=503, detail="Không thể cập nhật danh sách yêu thích lúc này.") from exc
    finally:
        close_database(cursor, connection)


@router.get("/history")
def get_exploration_history(current_user: dict[str, Any] = Depends(get_current_user)) -> dict[str, Any]:
    connection = None
    cursor = None
    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)
        cursor.execute(
            f"""
            SELECT {PLACE_LIST_FIELDS}, v.Visited_at AS visited_at
            FROM Place_visit AS v
            JOIN Place AS p ON p.Place_id = v.Place_id
            LEFT JOIN Category AS c ON c.Category_id = p.Category_id
            WHERE v.User_id = %s
            ORDER BY v.Visited_at DESC
            """,
            (current_user["user_id"],),
        )
        places = cursor.fetchall()
        return {"total": len(places), "data": places}
    except (ConnectionError, MySQLError) as exc:
        logger.exception("Unable to retrieve exploration history")
        raise HTTPException(status_code=503, detail="Không thể tải lịch sử khám phá lúc này.") from exc
    finally:
        close_database(cursor, connection)


@router.post("/history/{place_id}")
def record_place_visit(
    place_id: str,
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, str]:
    connection = None
    cursor = None
    try:
        connection = get_connection()
        cursor = connection.cursor()
        cursor.execute("SELECT Place_id FROM Place WHERE Place_id = %s LIMIT 1", (place_id,))
        if cursor.fetchone() is None:
            raise HTTPException(status_code=404, detail="Không tìm thấy địa điểm.")
        cursor.execute(
            """
            INSERT INTO Place_visit (User_id, Place_id, Visited_at)
            VALUES (%s, %s, CURRENT_TIMESTAMP)
            ON DUPLICATE KEY UPDATE Visited_at = CURRENT_TIMESTAMP
            """,
            (current_user["user_id"], place_id),
        )
        connection.commit()
        return {"message": "Đã cập nhật lịch sử khám phá."}
    except HTTPException:
        rollback_database(connection)
        raise
    except (ConnectionError, MySQLError) as exc:
        rollback_database(connection)
        logger.exception("Unable to record an explored place")
        raise HTTPException(status_code=503, detail="Không thể cập nhật lịch sử lúc này.") from exc
    finally:
        close_database(cursor, connection)
