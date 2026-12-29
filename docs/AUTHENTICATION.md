# Tài khoản và xác thực

## MySQL

Chạy migration một lần trên database `do_an_1`:

```powershell
Get-Content scripts/001_auth_tables.sql | mysql -u root -p do_an_1
```

Migration tạo bảng `User` và `Auth_session`, không thay đổi các bảng nội dung hiện có. `Role` và `Status` chỉ nhận các giá trị đã định nghĩa; đăng ký luôn tạo tài khoản `user`, `active`.

## Cấu hình máy chủ

Đặt `JWT_SECRET_KEY` thành chuỗi ngẫu nhiên tối thiểu 32 byte. Có thể tạo giá trị bằng:

```powershell
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Cấu hình bổ sung:

| Biến | Mặc định | Ý nghĩa |
| --- | --- | --- |
| `AUTH_JWT_TTL_MINUTES` | `60` | Hạn JWT khi không chọn ghi nhớ đăng nhập, giới hạn 5 phút đến 24 giờ |
| `AUTH_REMEMBER_JWT_TTL_MINUTES` | `525600` | Hạn JWT khi chọn ghi nhớ đăng nhập, mặc định 1 năm |
| `AUTH_COOKIE_NAME` | `hcd_session` | Tên cookie phiên |
| `AUTH_COOKIE_SECURE` | `false` khi development, `true` khi production | Chỉ truyền cookie qua HTTPS khi bật |
| `AUTH_COOKIE_SAMESITE` | `lax` | `lax`, `strict` hoặc `none`; `none` luôn bật `Secure` |
| `CORS_ALLOWED_ORIGINS` | `http://localhost:5173,http://127.0.0.1:5173` | Danh sách origin frontend, phân tách bằng dấu phẩy |

Đặt `AUTH_COOKIE_SECURE=true` khi chạy qua HTTPS. Không đưa JWT vào JSON response hoặc `localStorage`; JWT chỉ được gửi trong cookie `HttpOnly`. Logout thu hồi `jti` trong `Auth_session` và xóa cookie. Phiên được xác thực lại với MySQL ở mỗi request cần đăng nhập.

## API

- `POST /auth/register`: `{ "username", "display_name", "password", "confirm_password" }`; `display_name` có thể `null` hoặc bỏ trống. Username trùng trả `409`.
- `POST /auth/login`: `{ "username", "password", "remember_me" }`; tạo JWT cookie và trả thông tin công khai cùng role.
- `POST /auth/logout`: thu hồi phiên hiện tại và xóa cookie.
- `GET /auth/me`: trả thông tin tài khoản hiện tại; yêu cầu cookie phiên còn hiệu lực.

Đăng nhập có chọn ghi nhớ sẽ giữ cookie qua việc tải lại trang và mở lại trình duyệt, tối đa một năm hoặc đến khi người dùng đăng xuất. Website không thể nhận biết riêng việc tắt máy; thao tác tắt máy không tự xóa cookie của trình duyệt.

Route quản trị mới phải dùng `Depends(require_admin)` từ `app.security`. Không có API quản trị dữ liệu trong các router hiện có. Endpoint đăng ký từ chối trường `role`. Tạo admin đầu tiên bằng lệnh cục bộ; mật khẩu được nhập ẩn và chỉ lưu dưới dạng Argon2 hash:

```powershell
python scripts/create_admin_account.py <username>
```

Nếu cần nâng role cho tài khoản đã tồn tại, chỉ người vận hành được phép chạy trực tiếp trong MySQL:

```sql
UPDATE `User` SET Role = 'admin' WHERE Username = 'trusted_username';
```

## Kiểm thử bằng Postman

Import `postman/Hanoi Cultural Discovery.postman_collection.json`, khởi động FastAPI và MySQL, rồi chạy collection với `baseUrl` mặc định `http://127.0.0.1:8000`. Collection tạo username riêng cho mỗi lượt chạy, kiểm tra đăng ký, trùng Username, mật khẩu xác nhận, từ chối tự nâng quyền, đăng nhập, `/auth/me`, logout và từ chối phiên đã đăng xuất. Postman/Newman cần bật cookie jar để chuyển tiếp cookie giữa request.
