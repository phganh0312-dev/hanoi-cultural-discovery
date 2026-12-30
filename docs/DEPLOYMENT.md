# Chuẩn bị triển khai web demo

Tài liệu này ghi lại phương án để chủ dự án triển khai sau. Trong nhiệm vụ hiện tại chưa tạo tài khoản dịch vụ, database cloud, URL hay deployment nào.

## 1. Kiến trúc đề xuất

```mermaid
flowchart LR
    B[Trình duyệt] --> V[Vercel: React/Vite]
    V -->|HTTPS, API và cookie| R[Render: FastAPI/Uvicorn]
    R -->|MySQL Connector/Python + TLS| A[(Aiven MySQL)]
    R -->|tùy chọn, server-side| O[OpenAI API]
    R -->|MEDIA_ROOT trên persistent disk| P[(Ảnh tải lên)]
```

Local MySQL tiếp tục phục vụ phát triển. Môi trường demo cần database riêng, dữ liệu riêng và secret riêng. Không mở MySQL local ra Internet, không sao chép tài khoản hay nhật ký cá nhân từ máy local lên cloud.

## 2. Hosting frontend

Vercel hỗ trợ project Vite. Khi tạo project, chọn thư mục gốc `frontend`, build command `npm run build`, output directory `dist`; khai báo `VITE_API_BASE_URL` trong môi trường Production/Preview rồi build lại sau khi thay giá trị. Hướng dẫn hiện tại: [Vite on Vercel](https://vercel.com/docs/frameworks/frontend/vite) và [Vercel environment variables](https://vercel.com/docs/environment-variables).

Hai cách nối frontend với backend:

1. **API origin riêng:** đặt `VITE_API_BASE_URL=https://<backend-host>` (không thêm `/api`). Đặt backend `CORS_ALLOWED_ORIGINS` đúng origin frontend. Với cookie trên hai site khác nhau, cần `AUTH_COOKIE_SAMESITE=none`; `APP_ENV=production` tự buộc `Secure=true`. Trình duyệt có thể hạn chế cookie cross-site, vì vậy phải kiểm tra đăng nhập trong trình duyệt thật.
2. **Cùng site:** dùng custom domain và reverse proxy/rewrite cho `/api/*` và `/media/*` tới backend, để frontend gọi cùng origin. Vercel hỗ trợ rewrite tới origin ngoài; đích cụ thể chỉ thể hiện được sau khi backend có host thật. Xem [Vercel rewrites](https://vercel.com/docs/routing/rewrites).

Phương án cùng site được ưu tiên cho cookie đăng nhập. Không tạo URL hoặc rewrite đích giả trước khi host backend được chọn.

## 3. Hosting backend

Render Web Service có thể chạy Python/Uvicorn. Cấu hình gợi ý:

| Trường | Giá trị |
| --- | --- |
| Root directory | repository root |
| Build command | `pip install -r requirements.txt` |
| Start command | `python -m uvicorn app.main:app --host 0.0.0.0 --port $PORT` |
| HTTP health check path | `/health/db` |

Ứng dụng không bật reload trong lệnh start. Render yêu cầu web service bind `0.0.0.0` và cổng trong biến `PORT`; endpoint `/health/db` có thể dùng làm HTTP readiness check vì nó lấy một connection từ pool. Xem [Render Web Services](https://render.com/docs/web-services) và [Render health checks](https://render.com/docs/health-checks).

Khi chạy nhiều backend instance, rate limiter hiện tại nằm trong bộ nhớ từng process; giới hạn đăng nhập không được chia sẻ giữa các instance. Với demo học phần, bắt đầu bằng một instance và đánh giá lại trước khi tăng số instance.

## 4. MySQL cloud

Ứng dụng dùng MySQL Connector/Python, schema dùng InnoDB, khóa ngoại và kiểu dữ liệu MySQL. Ưu tiên database MySQL thật để tránh khác biệt tương thích của các sản phẩm chỉ hỗ trợ giao thức MySQL.

**Ứng viên dễ đánh giá:** Aiven for MySQL. Theo trang giá đang công bố khi viết tài liệu, Developer có giá 5 USD/tháng; Aiven thông báo đã ngừng tạo MySQL free mới từ 06/11/2026 và tắt các instance free còn lại vào 21/12/2026. Đây là gói development một node, không có HA/SLA production. Giá, vùng và quota có thể đổi; kiểm tra lại trước khi tạo dịch vụ. Nguồn: [Aiven MySQL pricing](https://aiven.io/pricing/mysql), [thông báo kết thúc free tier](https://aiven.io/changelog/507f8b1b-dd8f-4841-ac4a-940ac492b688).

**Ứng viên khác:** Railway có template MySQL dựa trên image MySQL, một node; tài liệu khuyến nghị bật backup hoặc HA nếu cần. Phí phụ thuộc plan và mức sử dụng, nên kiểm tra trang [MySQL](https://docs.railway.com/databases/mysql) và [pricing](https://docs.railway.com/pricing/plans) ngay trước khi chọn. Không coi trial hay credit một lần là free tier lâu dài.

Render cung cấp managed PostgreSQL và Key Value, không phải managed MySQL; tài liệu cho phép tự chạy database riêng nhưng việc tự vận hành MySQL cần disk và trách nhiệm backup. Vì vậy phương án gợi ý là backend trên Render, database MySQL managed riêng. Không mở cổng database cho mọi địa chỉ; giới hạn nguồn kết nối theo khả năng của nhà cung cấp và dùng TLS.

Khi tạo database demo:

1. Tạo service/database mới hoàn toàn tách khỏi MySQL local.
2. Dùng host, port, username và database name do nhà cung cấp cấp.
3. Tạo database/schema demo. `database/schema.sql` hiện có `CREATE DATABASE` và `USE do_an_1`; kiểm tra quyền và database mặc định của nhà cung cấp trước khi import. Nếu cần điều chỉnh tên database, thực hiện trên môi trường demo theo hướng dẫn nhà cung cấp, không sửa database local.
4. Import `database/schema.sql`, sau đó import `database/seed_demo.sql` đúng một lần.
5. Tạo tài khoản quản trị riêng cho demo bằng `python scripts/create_admin_account.py <username>` sau khi `.env` trỏ tới cloud demo; script hỏi mật khẩu tương tác. Không dùng lại tài khoản hoặc mật khẩu cá nhân.
6. Không import dữ liệu User, session, favorite, diary, review hay upload từ database local.

## 5. Biến môi trường

### Backend

Thiết lập ở phần Environment/Secrets của host backend, không đưa secret vào Git:

| Biến | Thiết lập demo |
| --- | --- |
| `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD`, `DB_NAME` | Thông tin cloud MySQL riêng |
| `DB_SSL_CA` | Đường dẫn tới CA file do DB provider cấp; khi có giá trị, code bật xác minh certificate và hostname |
| `DB_POOL_SIZE` | Bắt đầu nhỏ, ví dụ `5`, phù hợp giới hạn connection của gói DB |
| `DB_POOL_WAIT_SECONDS` | Thời gian chờ pool; mặc định `5` |
| `DB_CONNECT_TIMEOUT_SECONDS` | Timeout kết nối; mặc định `5` |
| `JWT_SECRET_KEY` | Giá trị ngẫu nhiên riêng cho demo, tối thiểu 32 byte |
| `APP_ENV` | `production`; cookie luôn được đặt Secure |
| `AUTH_COOKIE_NAME` | `hcd_session` hoặc tên riêng |
| `AUTH_COOKIE_SAMESITE` | `lax` khi cùng site; `none` khi frontend/backend khác site và HTTPS |
| `CORS_ALLOWED_ORIGINS` | Origin frontend chính xác, không dùng `*` với credential cookie |
| `OPENAI_API_KEY` | Tùy chọn; chỉ đặt ở backend nếu bật tính năng AI |
| `OPENAI_MODEL` | Model được tài khoản API cho phép |
| `MEDIA_ROOT` | Ví dụ `/var/data/uploads` nếu dùng disk Render tại `/var/data` |

`MEDIA_ROOT` mặc định là `app/uploads`; thư mục `private-memory-images` được đặt cạnh `MEDIA_ROOT`. Cấu hình hai thư mục cùng nằm trên vùng persistent disk để ảnh công khai và ảnh nhật ký riêng tư cùng tồn tại qua restart/redeploy.

### Frontend

`VITE_API_BASE_URL` được đóng gói vào JavaScript tại build time. Dùng `/api` nếu cấu hình proxy cùng origin; nếu gọi trực tiếp thì dùng `https://<backend-host>` không có `/api`. Chỉ đặt URL công khai, không đặt API key hay secret ở biến `VITE_*`. Khi đổi giá trị trên Vercel, tạo deployment mới để build lại bundle.

## 6. CORS, cookie và đường dẫn ảnh

- CORS phải liệt kê origin frontend đầy đủ, gồm scheme và hostname. Backend đã bật `allow_credentials`; không kết hợp cookie credential với origin `*`.
- `APP_ENV=production` buộc cookie `Secure`. Với frontend/backend khác site, đặt `AUTH_COOKIE_SAMESITE=none`; chỉ hoạt động trên HTTPS và cần kiểm thử browser vì chính sách cookie cross-site có thể khác nhau.
- API frontend gọi các route gốc như `/places`, vì vậy API base trực tiếp là origin backend, không phải origin cộng `/api`.
- Ảnh do admin/avatar upload được lưu với URL backend; ảnh nhật ký riêng tư được tạo qua `API_BASE_URL`. Với hai origin, kiểm tra ảnh địa điểm, avatar và endpoint `/auth/memories/photos/...` sau deploy.
- Ảnh upload hiện nằm trên filesystem. Không có persistent disk thì ảnh mới có thể mất khi service restart/redeploy. Render xác nhận filesystem mặc định ephemeral và persistent disk chỉ gắn được với service trả phí; xem [Render persistent disks](https://render.com/docs/disks). Với disk gắn tại `/var/data`, đặt `MEDIA_ROOT=/var/data/uploads`.
- Object storage như S3-compatible là hướng phù hợp nếu cần lưu ảnh bền vững mà không gắn disk vào service, nhưng repository hiện chưa tích hợp object storage. Cần triển khai và kiểm tra riêng trước khi dùng.

## 7. Kiểm tra sau deploy

1. Mở `https://<backend-host>/` và xác nhận API trả thông báo đang hoạt động.
2. Mở `https://<backend-host>/health/db`; cần nhận HTTP 200 và `database: connected`.
3. Mở `/docs` và kiểm tra các route GET dữ liệu công khai.
4. Truy cập frontend, mở bản đồ, lọc danh mục/tag và mở chi tiết địa điểm.
5. Tạo tài khoản demo không chứa thông tin cá nhân; đăng nhập, đăng xuất và tải lại trang để xác nhận cookie.
6. Kiểm tra ảnh địa điểm, avatar, địa điểm cá nhân và ảnh nhật ký; xác minh ảnh vẫn đọc được sau khi redeploy một lần nếu đã cấu hình persistent storage.
7. Kiểm tra AI với key/model hợp lệ. Nếu không cấu hình key, ghi nhận AI chưa sẵn sàng thay vì coi đó là lỗi toàn bộ website.
8. Xem log backend và xác nhận không có secret, password, token hay nội dung nhật ký cá nhân.

## 8. Checklist deploy

- [ ] Chọn provider, region, plan và ước tính chi phí hiện tại.
- [ ] Tạo cloud MySQL riêng và giới hạn quyền kết nối.
- [ ] Import schema vào database demo mới.
- [ ] Import seed demo một lần.
- [ ] Cấu hình CA/TLS và kiểm tra `/health/db`.
- [ ] Chọn giải pháp ảnh bền vững và đặt `MEDIA_ROOT`.
- [ ] Tạo secret JWT riêng và khai báo biến môi trường backend.
- [ ] Deploy backend, cấu hình host `0.0.0.0`, `PORT` và health check.
- [ ] Chọn domain/proxy để kiểm tra CORS và cookie.
- [ ] Cấu hình `VITE_API_BASE_URL`, build và deploy frontend.
- [ ] Tạo tài khoản demo mới; không dùng dữ liệu tài khoản local.
- [ ] Kiểm tra đăng nhập, bản đồ, tìm kiếm, ảnh, AI và nhật ký cá nhân.
- [ ] Cập nhật URL demo thật trong README sau khi kiểm tra.
- [ ] Kiểm tra lại secrets, upload riêng tư, backup và chi phí trước khi công khai.
