import mysql.connector
from getpass import getpass

config = {
    "host": "localhost",
    "port": 3306,
    "user": "root",
    "password": getpass("Nhap mat khau MySQL: "),
    "database": "do_an_1",
    "charset": "utf8mb4",
}

try:
    # Ket noi database
    connection = mysql.connector.connect(**config)

    if connection.is_connected():
        print("KET NOI MYSQL THANH CONG!")

    cursor = connection.cursor()

    # Kiem tra cac bang
    cursor.execute("SHOW TABLES")
    tables = cursor.fetchall()

    print("\nDanh sach bang:")
    for (table_name,) in tables:
        print("-", table_name)

    # Thu doc du lieu dia diem
    cursor.execute(
        """
        SELECT Place_id, Name, Address
        FROM Place
        LIMIT 5
        """
    )

    print("\n5 dia diem dau tien:")
    for place in cursor.fetchall():
        print(place)

except mysql.connector.Error as error:
    print("LOI KET NOI MYSQL:", error)
finally:
    if "cursor" in locals():
        cursor.close()
    if "connection" in locals() and connection.is_connected():
        connection.close()
        print("\nDa dong ket noi!")