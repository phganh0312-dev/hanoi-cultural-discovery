import logging
import os
from threading import BoundedSemaphore, Lock
from typing import Any, cast

from dotenv import load_dotenv
from mysql.connector import Error as MySQLError
from mysql.connector.pooling import MySQLConnectionPool, PooledMySQLConnection

load_dotenv()

logger = logging.getLogger(__name__)
_pool_lock = Lock()
_pool: MySQLConnectionPool | None = None
_pool_slots: BoundedSemaphore | None = None
_pool_wait_seconds = 5.0


class _PooledConnectionLease:
    def __init__(
        self,
        connection: PooledMySQLConnection,
        slots: BoundedSemaphore,
    ) -> None:
        self._connection = connection
        self._slots = slots
        self._closed = False

    def __getattr__(self, name: str) -> Any:
        return getattr(self._connection, name)

    def close(self) -> None:
        if self._closed:
            return
        self._closed = True
        try:
            self._connection.close()
        finally:
            self._slots.release()

    def __enter__(self) -> "_PooledConnectionLease":
        return self

    def __exit__(self, *_args: Any) -> None:
        self.close()


def _get_pool() -> tuple[MySQLConnectionPool, BoundedSemaphore, float]:
    global _pool, _pool_slots, _pool_wait_seconds

    if _pool is None or _pool_slots is None:
        with _pool_lock:
            if _pool is None or _pool_slots is None:
                pool_size = int(os.getenv("DB_POOL_SIZE", "10"))
                if not 1 <= pool_size <= 32:
                    raise ValueError("DB_POOL_SIZE must be between 1 and 32.")
                wait_seconds = float(os.getenv("DB_POOL_WAIT_SECONDS", "5"))
                if not 0 <= wait_seconds <= 60:
                    raise ValueError("DB_POOL_WAIT_SECONDS must be between 0 and 60.")
                connection_timeout = int(os.getenv("DB_CONNECT_TIMEOUT_SECONDS", "5"))
                if connection_timeout < 1:
                    raise ValueError("DB_CONNECT_TIMEOUT_SECONDS must be at least 1.")

                ssl_ca = os.getenv("DB_SSL_CA", "").strip()
                pool_config: dict[str, Any] = {
                    "pool_name": "hanoi_cultural_map",
                    "pool_size": pool_size,
                    "pool_reset_session": True,
                    "host": os.getenv("DB_HOST", "localhost"),
                    "port": int(os.getenv("DB_PORT", "3306")),
                    "user": os.getenv("DB_USER", "root"),
                    "password": os.getenv("DB_PASSWORD", ""),
                    "database": os.getenv("DB_NAME", "do_an_1"),
                    "connection_timeout": connection_timeout,
                }
                if ssl_ca:
                    pool_config.update(
                        ssl_ca=ssl_ca,
                        ssl_verify_cert=True,
                        ssl_verify_identity=True,
                    )

                _pool = MySQLConnectionPool(
                    **pool_config,
                )
                _pool_slots = BoundedSemaphore(pool_size)
                _pool_wait_seconds = wait_seconds

    return _pool, _pool_slots, _pool_wait_seconds


def get_connection() -> _PooledConnectionLease:
    try:
        pool, slots, wait_seconds = _get_pool()
    except (MySQLError, ValueError) as exc:
        logger.exception("Unable to connect to the MySQL database.")
        raise ConnectionError("Không thể kết nối cơ sở dữ liệu MySQL.") from exc
    if not slots.acquire(timeout=wait_seconds):
        logger.warning("MySQL connection pool remained busy past its acquisition timeout.")
        raise ConnectionError("Cơ sở dữ liệu đang bận. Vui lòng thử lại.")

    try:
        return _PooledConnectionLease(pool.get_connection(), slots)
    except (MySQLError, ValueError) as exc:
        slots.release()
        logger.exception("Unable to acquire a pooled MySQL connection.")
        raise ConnectionError("Không thể kết nối cơ sở dữ liệu MySQL.") from exc
    except Exception:
        slots.release()
        raise


def fetchone_dict(cursor: Any) -> dict[str, Any] | None:
    return cast(dict[str, Any] | None, cursor.fetchone())


def fetchall_dict(cursor: Any) -> list[dict[str, Any]]:
    return cast(list[dict[str, Any]], cursor.fetchall())
