import sys
from getpass import getpass
from pathlib import Path

from argon2 import PasswordHasher
from mysql.connector import IntegrityError, errorcode

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.database.connection import get_connection


def main() -> int:
    if len(sys.argv) != 2:
        print("Usage: python scripts/create_admin_account.py <username>")
        return 2

    username = sys.argv[1].strip()
    if not 3 <= len(username) <= 32 or not all(char.isalnum() or char in "_.-" for char in username):
        print("Username must be 3-32 letters, numbers, dots, underscores, or hyphens.")
        return 2

    password = getpass("Admin password: ")
    confirmation = getpass("Confirm password: ")
    if password != confirmation:
        print("Passwords do not match.")
        return 2
    if not 8 <= len(password) <= 128:
        print("Password must be 8-128 characters.")
        return 2

    hasher = PasswordHasher(time_cost=3, memory_cost=65536, parallelism=2)
    password_hash = hasher.hash(password)
    connection = None
    cursor = None
    try:
        connection = get_connection()
        cursor = connection.cursor()
        cursor.execute("SELECT User_id FROM `User` WHERE Username = %s LIMIT 1", (username,))
        if cursor.fetchone() is not None:
            print("Username already exists; no account was changed.")
            return 1

        cursor.execute(
            """
            INSERT INTO `User` (Username, Password_hash, Display_name, Role, Status)
            VALUES (%s, %s, %s, 'admin', 'active')
            """,
            (username, password_hash, username),
        )
        connection.commit()
        print(f"Admin account created: {username} (user_id={cursor.lastrowid}).")
        return 0
    except IntegrityError as exc:
        if connection is not None:
            connection.rollback()
        if exc.errno == errorcode.ER_DUP_ENTRY:
            print("Username already exists; no account was changed.")
            return 1
        raise
    finally:
        if cursor is not None:
            cursor.close()
        if connection is not None:
            connection.close()


if __name__ == "__main__":
    raise SystemExit(main())
