from datetime import date
from io import BytesIO

from PIL import Image
import pytest

from fastapi.testclient import TestClient

from app.main import app
from app.routers import memories as memories_router
from app.security import get_current_user
from app.services import image_upload


class FakeCursor:
    def __init__(self, fetchone_values=(), fetchall_values=()):
        self.fetchone_values = list(fetchone_values)
        self.fetchall_values = list(fetchall_values)
        self.executed = []
        self.lastrowid = 71
        self.rowcount = 1

    def execute(self, query, params=()):
        self.executed.append((query, params))

    def fetchone(self):
        return self.fetchone_values.pop(0) if self.fetchone_values else None

    def fetchall(self):
        return self.fetchall_values.pop(0) if self.fetchall_values else []

    def close(self):
        return None


class FakeConnection:
    def __init__(self, cursor):
        self.fake_cursor = cursor
        self.commits = 0
        self.rollbacks = 0

    def cursor(self, **_kwargs):
        return self.fake_cursor

    def commit(self):
        self.commits += 1

    def rollback(self):
        self.rollbacks += 1

    def close(self):
        return None


def logged_in_client(monkeypatch, cursor):
    connection = FakeConnection(cursor)
    monkeypatch.setattr(memories_router, "get_connection", lambda: connection)
    app.dependency_overrides[get_current_user] = lambda: {"user_id": 7, "username": "tester"}
    return TestClient(app), connection


def clear_overrides():
    app.dependency_overrides.clear()


def test_memories_http_endpoints_require_login():
    try:
        response = TestClient(app).get("/auth/memories/places")
        assert response.status_code == 401
    finally:
        clear_overrides()


def test_personal_place_list_is_scoped_to_current_user(monkeypatch):
    cursor = FakeCursor(
        fetchone_values=[{"total": 1}],
        fetchall_values=[[{"personal_place_id": 2, "name": "Góc quen"}]],
    )
    client, _ = logged_in_client(monkeypatch, cursor)
    try:
        response = client.get("/auth/memories/places")
        assert response.status_code == 200
        assert response.json()["data"][0]["name"] == "Góc quen"
        assert cursor.executed[0][1] == (7,)
        assert "WHERE User_id = %s" in cursor.executed[0][0]
    finally:
        clear_overrides()


def test_personal_place_owned_by_another_user_is_not_returned(monkeypatch):
    cursor = FakeCursor(fetchone_values=[None])
    client, _ = logged_in_client(monkeypatch, cursor)
    try:
        response = client.get("/auth/memories/places/98")
        assert response.status_code == 404
        assert cursor.executed[0][1] == (98, 7)
    finally:
        clear_overrides()


def test_create_personal_place_uses_click_coordinates_and_current_user(monkeypatch):
    saved_place = {
        "personal_place_id": 71,
        "name": "Một góc nhỏ",
        "latitude": 21.0285,
        "longitude": 105.8542,
        "image_url": None,
        "visit_date": date(2026, 12, 26),
    }
    cursor = FakeCursor(fetchone_values=[saved_place])
    client, connection = logged_in_client(monkeypatch, cursor)
    try:
        response = client.post(
            "/auth/memories/places",
            data={"name": "Một góc nhỏ", "latitude": "21.0285", "longitude": "105.8542"},
        )
        assert response.status_code == 201
        assert response.json()["place"]["image_url"] is None
        assert cursor.executed[0][1][0] == 7
        assert cursor.executed[0][1][4:6] == (21.0285, 105.8542)
        assert connection.commits == 1
    finally:
        clear_overrides()


def test_create_personal_place_rejects_invalid_coordinates(monkeypatch):
    cursor = FakeCursor()
    client, _ = logged_in_client(monkeypatch, cursor)
    try:
        response = client.post(
            "/auth/memories/places",
            data={"name": "Ngoài bản đồ", "latitude": "91", "longitude": "105"},
        )
        assert response.status_code == 422
        assert cursor.executed == []
    finally:
        clear_overrides()


def test_diary_cannot_be_created_for_another_users_personal_place(monkeypatch):
    cursor = FakeCursor(fetchone_values=[None])
    client, connection = logged_in_client(monkeypatch, cursor)
    try:
        response = client.post(
            "/auth/memories/diary",
            data={
                "content": "Một ngày đáng nhớ",
                "entry_date": "2026-12-26",
                "emotion": "Vui vẻ",
                "personal_place_id": "98",
            },
        )
        assert response.status_code == 404
        assert cursor.executed[0][1] == (98, 7)
        assert connection.rollbacks == 1
    finally:
        clear_overrides()


def test_create_diary_for_a_system_place_returns_saved_entry(monkeypatch):
    saved_entry = {
        "diary_entry_id": 91,
        "place_id": "P0001",
        "personal_place_id": None,
        "content": "Một buổi ghé thăm đáng nhớ",
        "entry_date": date(2026, 12, 26),
        "emotion": "Bình yên",
        "image_url": None,
        "place_name": "Văn Miếu",
    }
    cursor = FakeCursor(fetchone_values=[{"exists": 1}, saved_entry])
    client, connection = logged_in_client(monkeypatch, cursor)
    try:
        response = client.post(
            "/auth/memories/diary",
            data={
                "content": "Một buổi ghé thăm đáng nhớ",
                "entry_date": "2026-12-26",
                "emotion": "Bình yên",
                "place_id": "P0001",
            },
        )
        assert response.status_code == 201
        assert response.json()["entry"]["place_id"] == "P0001"
        assert response.json()["entry"]["personal_place_id"] is None
        assert cursor.executed[0][1] == ("P0001",)
        assert cursor.executed[1][1][0] == 7
        assert connection.commits == 1
    finally:
        clear_overrides()


def test_diary_update_cannot_access_another_users_entry(monkeypatch):
    cursor = FakeCursor(fetchone_values=[None])
    client, connection = logged_in_client(monkeypatch, cursor)
    try:
        response = client.put(
            "/auth/memories/diary/91",
            data={"content": "Thay đổi", "entry_date": "2026-12-26", "emotion": "Khác"},
        )
        assert response.status_code == 404
        assert cursor.executed[0][1] == (91, 7)
        assert connection.rollbacks == 1
    finally:
        clear_overrides()


def test_diary_delete_cannot_access_another_users_entry(monkeypatch):
    cursor = FakeCursor(fetchone_values=[None])
    client, connection = logged_in_client(monkeypatch, cursor)
    try:
        response = client.delete("/auth/memories/diary/91")
        assert response.status_code == 404
        assert cursor.executed[0][1] == (91, 7)
        assert connection.rollbacks == 1
    finally:
        clear_overrides()


def test_diary_requires_exactly_one_place(monkeypatch):
    cursor = FakeCursor()
    client, _ = logged_in_client(monkeypatch, cursor)
    try:
        response = client.post(
            "/auth/memories/diary",
            data={"content": "Ghi chép", "entry_date": "2026-12-26"},
        )
        assert response.status_code == 422
        assert cursor.executed == []
    finally:
        clear_overrides()


def test_private_memory_photo_is_checked_against_current_user(monkeypatch):
    cursor = FakeCursor(fetchone_values=[None])
    client, _ = logged_in_client(monkeypatch, cursor)
    try:
        filename = "0123456789abcdef0123456789abcdef.jpg"
        response = client.get(f"/auth/memories/photos/{filename}")
        assert response.status_code == 404
        assert cursor.executed[0][1] == (
            7,
            f"%/auth/memories/photos/{filename}",
            7,
            f"%/auth/memories/photos/{filename}",
            7,
            f"%/auth/memories/photos/{filename}",
        )
    finally:
        clear_overrides()


def test_private_memory_photo_rejects_invalid_filename_before_database(monkeypatch):
    cursor = FakeCursor()
    client, _ = logged_in_client(monkeypatch, cursor)
    try:
        response = client.get("/auth/memories/photos/not-a-photo")
        assert response.status_code == 404
        assert cursor.executed == []
    finally:
        clear_overrides()


def test_memory_photo_upload_uses_a_private_storage_directory(monkeypatch, tmp_path):
    image_bytes = BytesIO()
    Image.new("RGB", (2, 2), color=(50, 100, 80)).save(image_bytes, format="PNG")
    private_directory = tmp_path / "private-memory-images"
    public_directory = tmp_path / "uploads"
    monkeypatch.setattr(image_upload, "PRIVATE_MEMORY_DIRECTORY", private_directory)
    monkeypatch.setattr(image_upload, "MEDIA_DIRECTORY", public_directory)

    url_path, stored_path, _ = image_upload.store_image(image_bytes.getvalue(), "memories")
    assert url_path.startswith("/auth/memories/photos/")
    assert not url_path.startswith("/media/")
    assert image_upload.Path(stored_path).parent == private_directory
    assert not (public_directory / "memories").exists()

    image_upload.delete_uploaded_image(f"https://example.test{url_path}", "memories")
    assert not image_upload.Path(stored_path).exists()


def test_corrupt_png_checksum_returns_upload_error_instead_of_server_error():
    image_bytes = BytesIO()
    Image.new("RGB", (2, 2), color=(50, 100, 80)).save(image_bytes, format="PNG")
    content = bytearray(image_bytes.getvalue())
    idat_offset = content.index(b"IDAT")
    idat_length = int.from_bytes(content[idat_offset - 4:idat_offset], "big")
    crc_offset = idat_offset + 4 + idat_length
    content[crc_offset] ^= 0xFF

    with pytest.raises(image_upload.ImageUploadError) as error:
        image_upload.store_image(bytes(content), "memories")

    assert error.value.status_code == 415


def test_corrupt_png_http_upload_returns_415_before_database_access(monkeypatch):
    image_bytes = BytesIO()
    Image.new("RGB", (2, 2), color=(50, 100, 80)).save(image_bytes, format="PNG")
    content = bytearray(image_bytes.getvalue())
    idat_offset = content.index(b"IDAT")
    idat_length = int.from_bytes(content[idat_offset - 4:idat_offset], "big")
    crc_offset = idat_offset + 4 + idat_length
    content[crc_offset] ^= 0xFF

    app.dependency_overrides[get_current_user] = lambda: {"user_id": 7, "username": "tester"}
    monkeypatch.setattr(
        memories_router,
        "get_connection",
        lambda: (_ for _ in ()).throw(AssertionError("Invalid image must not reach the database.")),
    )
    try:
        response = TestClient(app).post(
            "/auth/memories/places",
            data={"name": "Test-only place", "latitude": "21.0", "longitude": "105.8"},
            files={"image": ("corrupt.png", bytes(content), "image/png")},
        )
        assert response.status_code == 415
    finally:
        clear_overrides()
