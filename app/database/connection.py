import logging
import os

import mysql.connector
from dotenv import load_dotenv
from mysql.connector import MySQLConnection
from mysql.connector import Error as MySQLError

load_dotenv()

logger = logging.getLogger(__name__)


def get_connection() -> MySQLConnection:
    try:
        return mysql.connector.connect(
            host=os.getenv("DB_HOST", "localhost"),
            port=int(os.getenv("DB_PORT", "3306")),
            user=os.getenv("DB_USER", "root"),
            password=os.getenv("DB_PASSWORD", ""),
            database=os.getenv("DB_NAME", "do_an_1"),
        )
    except (MySQLError, ValueError) as exc:
        logger.exception("Unable to connect to the MySQL database.")
        raise ConnectionError("Không thể kết nối cơ sở dữ liệu MySQL.") from exc
