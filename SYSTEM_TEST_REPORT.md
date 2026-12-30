# Báo cáo kiểm tra HanoiCulturalMap

Ngày kiểm tra: 30/12/2026

Báo cáo này ghi lại những kiểm tra đã chạy trong workspace hiện tại. Không có lệnh ghi dữ liệu MySQL nào được chạy trong lượt kiểm tra này.

## Môi trường và kiểm tra chạy được

| Hạng mục | Kết quả |
| --- | --- |
| Backend Python | Python 3.13.14 |
| Frontend | Node.js 26.13.1, npm 11.20.0 |
| MySQL | API kết nối được tới database development cục bộ qua cấu hình hiện có |
| API `GET /` | HTTP 200 |
| API `GET /health/db` | HTTP 200, database connected |
| API `GET /places/` | HTTP 200, phản hồi có 50 địa điểm |
| API routes | 51 route method/path sau khi làm phẳng router; không phát hiện route trùng |
| Schema | 16 bảng, 22 khóa ngoại được khai báo |

Các request API ở trên chỉ đọc dữ liệu. Schema, seed và dữ liệu MySQL cục bộ không bị sửa trong lượt kiểm tra.

## Kết quả tự động

| Lệnh | Kết quả |
| --- | --- |
| `python -m pytest -q` | 78 passed |
| `python -m compileall -q app tests` | Pass |
| `npm.cmd test` trong `frontend/` | 19 passed |
| `npm.cmd run lint` trong `frontend/` | Exit 0; còn 3 cảnh báo `react(set-state-in-effect)` tại `ProfilePage.jsx`, `PlaceReviews.jsx` và `AdminPage.jsx` |
| `npm.cmd run build` trong `frontend/` | Pass; Vite cảnh báo bundle JavaScript chính khoảng 502 kB, vượt ngưỡng 500 kB |
| `git diff --check` | Pass; Git chỉ báo khác biệt chuyển đổi LF/CRLF trên Windows |

Cảnh báo lint và bundle không làm lệnh kiểm tra/build thất bại. Chúng được ghi lại để xử lý riêng khi có chủ trương tối ưu.

## Giới hạn chưa kiểm chứng

- Chưa triển khai lên hosting hoặc database cloud; CORS, cookie liên miền và health check trên hạ tầng thật chưa được kiểm thử.
- Chưa xác minh tính bền vững của upload sau restart/redeploy trên dịch vụ hosting thật.
- Chưa chạy thao tác ghi CRUD trên database thật trong lượt này.
- Chưa thực hiện kiểm thử đầu cuối với OpenAI hoặc xác minh giới hạn/quota của API key.
- Kết quả giao diện và thao tác thủ công trong báo cáo lịch sử trước đó không được xem là kết quả hồi quy của ngày kiểm tra này.

## Phạm vi thay đổi liên quan

Các kiểm tra triển khai trong lượt này chỉ bổ sung cấu hình tùy chọn `DB_SSL_CA` để xác thực TLS MySQL và `MEDIA_ROOT` để chọn thư mục lưu ảnh. Giá trị mặc định cục bộ tiếp tục dùng cấu hình hiện có. Không thay đổi `database/schema.sql` hoặc `database/seed_demo.sql`.