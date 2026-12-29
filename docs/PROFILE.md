# Hồ sơ cá nhân

Trang hồ sơ dùng phiên đăng nhập cookie hiện có. Người dùng có thể xem Username, Display Name, ngày tạo tài khoản và vai trò; cập nhật Display Name; đổi mật khẩu; xem các địa điểm yêu thích và lịch sử mở địa điểm.

## Cơ sở dữ liệu

Sau khi đã chạy `scripts/001_auth_tables.sql`, chạy migration bổ sung một lần trên database `do_an_1`:

```powershell
Get-Content scripts/002_profile_activity.sql | mysql -u root -p do_an_1
```

Migration tạo bảng `User_favorite` và `Place_visit`, liên kết đến tài khoản và địa điểm hiện có. Mỗi địa điểm xuất hiện một lần trong lịch sử; lần mở gần nhất được lưu lại.

## API hồ sơ

Các endpoint sau yêu cầu cookie phiên đăng nhập hợp lệ:

- `GET /auth/me`: đọc thông tin tài khoản công khai.
- `PATCH /auth/me`: cập nhật `{ "display_name": "Tên hiển thị" }`.
- `POST /auth/change-password`: nhận `current_password`, `new_password` và `confirm_password`; kiểm tra mật khẩu hiện tại và lưu mật khẩu mới dưới dạng Argon2 hash.
- `GET /auth/favorites`, `POST /auth/favorites/{place_id}`, `DELETE /auth/favorites/{place_id}`: xem, lưu và bỏ lưu địa điểm yêu thích.
- `GET /auth/history`, `POST /auth/history/{place_id}`: xem lịch sử và ghi nhận địa điểm vừa mở khi đang đăng nhập.

Các response tài khoản chỉ chứa trường công khai; `Password_hash` không được trả về API.

For the current My Favorites table and place image field, also apply `scripts/003_favorites.sql` after `scripts/002_profile_activity.sql`. See `docs/MY_FAVORITES.md` for details.

For profile photo uploads, apply `scripts/004_user_avatar.sql` after `scripts/001_auth_tables.sql`. `POST /auth/me/avatar` accepts a PNG, JPG, or WebP image up to 8 MB and stores the file under `app/uploads/avatars`; the account keeps its public `avatar_url`. `DELETE /auth/me/avatar` removes the user's photo. The `/media` path must be served by the API and backed by persistent storage.
