# HanoiCulturalMap — triển khai demo online

## Trạng thái hiện tại

**Chưa có website demo công khai.** Chưa tạo tài khoản hosting, cloud database hay deployment; chưa có URL frontend/backend để kiểm tra từ Internet. Cấu hình trong tài liệu và `render.yaml` chỉ chuẩn bị cho chủ project triển khai sau khi cấp quyền dịch vụ và cung cấp thông tin database. Không có dữ liệu MySQL local, tài khoản local, ảnh nhật ký hoặc giá trị `.env` nào được đưa lên cloud.

| Thành phần | Phương án chuẩn bị | Trạng thái |
| --- | --- | --- |
| Frontend | Vercel, project root `frontend` | Chưa tạo |
| Backend | Render Web Service, cấu hình tại `render.yaml` | Chưa tạo |
| Database | MySQL cloud riêng, do chủ project chọn | Chưa chọn/tạo |
| Ảnh upload | Filesystem backend; cần storage bền vững để giữ ảnh | Chưa cấu hình |
| URL demo và health check | Do Vercel/Render cấp sau deploy | Chưa có |

## Kiến trúc

```mermaid
flowchart LR
    B[Trình duyệt] --> V[Vercel: React + Vite]
    V -->|HTTPS, API, cookie| R[Render: FastAPI + Uvicorn]
    R -->|MySQL Connector/Python + TLS| M[(MySQL cloud riêng)]
    R -. tùy chọn, server-side .-> O[OpenAI API]
    R --> F[Filesystem upload]
```

Kế hoạch là để trình duyệt gọi cùng origin Vercel tại `/api/*` và `/media/*`, rồi Vercel rewrite request tới Render. Backend đặt cookie `SameSite=Lax; Secure`. Source hiện chưa có CSRF token hoặc kiểm tra `Origin`/`Referer`; không dùng cấu hình browser gọi trực tiếp backend khác site cho thao tác đăng nhập và thay đổi dữ liệu. Sau deploy phải xác nhận rewrite chuyển tiếp cookie đúng.

## Cấu hình triển khai

### Frontend — Vercel

Tạo project từ repository, đặt **Root Directory** là `frontend`, framework Vite, build command `npm run build`, output directory `dist`. Giữ `VITE_API_BASE_URL=/api` để browser gọi cùng origin Vercel. Sau khi có Render URL, tạo `frontend/vercel.json` với hai rewrites sau và thay `<backend-host>` bằng hostname thật:

```json
{
  "rewrites": [
    { "source": "/api/:path*", "destination": "https://<backend-host>/:path*" },
    { "source": "/media/:path*", "destination": "https://<backend-host>/media/:path*" }
  ]
}
```

`/api` hiện dùng local thông qua proxy trong `frontend/vite.config.js`; production rewrite chưa có vì backend host chưa được cấp. Không đặt API key, token hoặc secret trong bất kỳ biến `VITE_*` nào.

Vercel tự phục vụ SPA tĩnh; sau khi tạo deployment, kiểm tra tải lại trực tiếp các URL/routes đang dùng trong giao diện.

### Backend — Render

`render.yaml` khai báo Render Web Service tại Singapore, Python 3.13.14, build bằng `pip install -r requirements.txt`, start bằng Uvicorn trên `0.0.0.0:$PORT`, và readiness check `/health/db`. Blueprint yêu cầu nhập các giá trị `DB_*`, `DB_SSL_CA` và `CORS_ALLOWED_ORIGINS` trong dashboard. Chưa tạo dịch vụ nào bằng file này.

`/health/db` cần database cloud hoạt động, nên Render chưa thể đánh dấu service healthy cho tới khi các biến DB và TLS đúng. Upload CA certificate qua cơ chế secret file của provider rồi đặt `DB_SSL_CA` bằng đường dẫn tới file đó. Code xác minh certificate và hostname khi biến này trỏ tới CA; nếu để trống thì code không bật xác minh TLS.

Các biến backend trong blueprint:

| Biến | Cách thiết lập |
| --- | --- |
| `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD`, `DB_NAME` | Thông tin từ MySQL cloud riêng; không dùng cấu hình MySQL local |
| `DB_SSL_CA` | Đường dẫn tới CA file đã tải lên hosting |
| `CORS_ALLOWED_ORIGINS` | Origin Vercel chính xác, gồm `https://`; không dùng `*` với cookie credentials |
| `JWT_SECRET_KEY` | Render tạo secret ngẫu nhiên riêng khi tạo Blueprint |
| `APP_ENV` | Đặt `production`; cookie được buộc `Secure` |
| `AUTH_COOKIE_SAMESITE` | Blueprint đặt `lax` cho Vercel same-origin rewrite; cookie vẫn cần `Secure` trong production |
| `DB_POOL_SIZE` | Bắt đầu ở `5` để hạn chế số connection |
| `DB_POOL_WAIT_SECONDS`, `DB_CONNECT_TIMEOUT_SECONDS` | `5` giây |
| `OPENAI_API_KEY` | Tùy chọn; nhập qua secret dashboard nếu muốn bật tìm kiếm AI |
| `MEDIA_ROOT` | Chưa đặt; mặc định lưu trong filesystem của service |

Không thêm secret vào `.env.example`, `render.yaml`, Git hoặc frontend. Chỉ sử dụng giá trị cloud demo riêng. Không sửa/copy database local để tạo DB online.

### CORS và cookie

- Đặt `CORS_ALLOWED_ORIGINS` bằng origin Vercel thật, gồm scheme và hostname. Backend đã bật `allow_credentials`; không dùng origin `*`.
- Vercel rewrites giúp browser gọi cùng origin. Backend không đặt cookie `Domain`, nên cần kiểm tra `Set-Cookie` từ rewrite được Vercel chuyển tiếp và browser lưu đúng cookie.
- Giữ `AUTH_COOKIE_SAMESITE=lax`, `APP_ENV=production`; production cookie được `Secure` và `HttpOnly`.
- `CORS` không phải biện pháp chống CSRF. Hiện code chưa có CSRF token hoặc kiểm tra `Origin`/`Referer`; vì vậy không bật direct cross-site cookie (`SameSite=None`) cho các thao tác thay đổi dữ liệu nếu chưa thêm và kiểm tra biện pháp CSRF.

### MySQL cloud

Chủ project cần chọn provider/plan và xác nhận chi phí trước khi tạo database. Repository chưa xác minh một dịch vụ cloud hoặc kết nối Internet nào. Ưu tiên MySQL thật để giảm khác biệt tương thích.

Tạo database hoàn toàn mới dành riêng cho demo, sau đó import `database/schema.sql` và chạy `database/seed_demo.sql` đúng một lần. `schema.sql` có `CREATE DATABASE`/`USE do_an_1`; cần kiểm tra quyền và tên database mặc định do provider cấp trước khi import. Không import dump từ máy local hoặc dữ liệu người dùng, session, favorite, review, nhật ký cá nhân và upload.

Tạo admin online riêng sau khi cấu hình process/console an toàn để trỏ tới cloud demo. Không sửa `.env` local để chạy script vào một database không rõ đích. Không dùng mật khẩu đơn giản hoặc dùng lại mật khẩu local cho admin công khai; đặt mật khẩu ngẫu nhiên mạnh, lưu ngoài repository và chỉ gửi riêng cho người được giao quản trị.

## Lưu ý về giới hạn hosting

- Render Free ngủ sau 15 phút không có traffic; yêu cầu đầu tiên sau khi ngủ có thể chờ khoảng một phút. Filesystem Free là ephemeral, upload biến mất khi service restart, redeploy hoặc ngủ; gói Free không gắn persistent disk. Vì vậy tính năng upload ảnh/avatar/nhật ký **không bền vững** trên cấu hình miễn phí hiện tại. Không khuyến khích người trải nghiệm tải ảnh riêng tư lên demo này. Muốn giữ ảnh cần plan/dịch vụ storage bền vững và kiểm thử tích hợp riêng.
- Database phải là dịch vụ độc lập với filesystem của Render. Xác nhận giới hạn connection, TLS, backup, chi phí và chính sách dữ liệu của provider trước khi nhập dữ liệu.
- Bộ giới hạn đăng nhập hiện ở memory của một process; không dùng nhiều instance nếu chưa thay bằng rate limiter dùng chung.
- AI phụ thuộc `OPENAI_API_KEY` phía backend và có thể phát sinh phí theo tài khoản/model. Chưa kiểm thử request AI online và không tự chuyển API key local lên hosting.
- `requirements.txt` hiện chưa khóa phiên bản toàn bộ dependency. `.python-version` khóa Python đã kiểm tra; dependency resolution vẫn có thể thay đổi khi build mới. Cần cân nhắc lockfile Python trước khi dùng lâu dài.
- Frontend build được nhưng Vite cảnh báo main bundle vượt ngưỡng 500 kB. Đây chưa phải lỗi build, nhưng tải lần đầu có thể chậm hơn.

## Kết quả kiểm tra local

Kết quả dưới đây là từ môi trường local, không xác nhận deployment public:

| Kiểm tra | Kết quả |
| --- | --- |
| Python | 3.13.14 |
| Node.js / npm | v26.13.1 / 11.20.0 |
| `python -m pytest -q` | 78 passed |
| `python -m compileall -q app tests` | Thành công |
| `python -m pip check` | Không có dependency conflict được pip báo |
| `npm.cmd test` | 19 passed |
| `npm.cmd run lint` | Exit 0; 3 cảnh báo React về set-state trong effect |
| `npm.cmd run build` | Thành công; Vite báo main bundle 503.05 kB, vượt cảnh báo 500 kB |
| API local | `/`, `/health/db`, places, categories, tags, events, schedules và `/docs` trả 200; `/auth/me` trả 401 khi chưa đăng nhập (đúng kỳ vọng); route không tồn tại trả 404 |
| CORS local | Preflight từ origin dev local trả 200 và đúng origin local |
| Bản đồ tile | Request tile từ `tile.openstreetmap.de` trả 200 trong môi trường kiểm tra local; chưa kiểm tra từ deployment public |

Các test tự động xác nhận hành vi được test, không thay cho browser E2E trên hosting. Chưa xác minh login cookie cross-site, upload end-to-end, admin flow trên cloud, DB cloud TLS, production routes/404/500 hoặc AI online. Không có website public để thử.

## Chức năng và mức sẵn sàng

- **Địa điểm, bản đồ, lọc/tìm kiếm, trang chi tiết, danh mục/tag, sự kiện:** API local và frontend build đã kiểm tra; public hosting chưa kiểm tra. Bản đồ phụ thuộc tile service bên ngoài. Project hiện dùng `tile.openstreetmap.de`; attribution phải giữ `© OpenStreetMap contributors`. Dịch vụ này dành cho sử dụng phi thương mại và có giới hạn/không đảm bảo SLA; phù hợp demo đồ án phi thương mại nhưng không nên coi là tile host production ổn định.
- **Đăng ký/đăng nhập, profile, yêu thích, review, admin:** code và test backend hiện có; chưa chạy browser E2E hoặc cloud database. Cookie/rewrite/CORS cần kiểm tra bằng origin thật. Chỉ mở thao tác tài khoản qua same-origin rewrite cho đến khi CSRF được kiểm tra.
- **Tìm kiếm ngôn ngữ tự nhiên:** cần API key và model được phép; chưa kiểm thử online. Có thể tắt bằng cách không khai báo key, khi đó tính năng AI chưa sẵn sàng.
- **Upload ảnh/avatar/nhật ký:** code dùng filesystem, không có object storage; mất ảnh khi dùng Render Free theo giới hạn trên.
- **Database:** local `/health/db` hoạt động; chưa có MySQL cloud và chưa xác minh tương thích schema/seed với provider được chọn.

## Chạy local

1. Tạo `.env` local từ `.env.example`, điền MySQL phát triển và secret local. Không commit `.env`.
2. Cài dependencies backend bằng `python -m pip install -r requirements.txt`.
3. Cài frontend bằng `cd frontend; npm ci`.
4. Chạy backend từ repository root: `python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000`.
5. Chạy frontend ở terminal khác: `cd frontend; npm run dev`; Vite proxy mặc định dùng API local port 8000.
6. Mở `http://localhost:5173`; docs API local ở `http://localhost:8000/docs`.

## Cập nhật deployment

1. Tạo Vercel project với root `frontend` để lấy frontend origin; có thể để API chưa hoạt động cho tới khi thêm rewrite.
2. Tạo MySQL cloud demo mới, bật TLS, rồi import schema và seed demo.
3. Tạo Render Blueprint từ `render.yaml`; nhập DB/TLS secrets và origin Vercel vào `CORS_ALLOWED_ORIGINS`, sau đó xác nhận `/health/db` healthy.
4. Khi có Render URL, thêm `frontend/vercel.json` rewrites cho `/api/*` và `/media/*`; giữ `VITE_API_BASE_URL=/api` rồi deploy lại frontend.
5. Kiểm tra health, CORS, cookie, API, ảnh và log; chỉ ghi URL vào README sau khi mở URL public và xác minh được.

## Checklist chủ project

- [ ] Đăng nhập Vercel, tạo project với root `frontend` và ghi lại origin Vercel.
- [ ] Xác nhận MySQL provider/plan và mọi khoản phí; tạo database demo mới, bật TLS và lấy CA file.
- [ ] Import schema và seed vào database mới; xác nhận dữ liệu là dữ liệu demo.
- [ ] Kết nối Git provider và tạo Render service từ `render.yaml`; nhập DB secrets, CA path và origin Vercel chính xác.
- [ ] Giữ `JWT_SECRET_KEY` riêng; đợi `/health/db` trả healthy.
- [ ] Thêm Vercel rewrites tới Render URL rồi deploy lại frontend.
- [ ] Tạo tài khoản người trải nghiệm/admin mới; không dùng tài khoản local hoặc mật khẩu yếu.
- [ ] Kiểm thử browser thật trên máy tính/điện thoại: map, routes, login/logout, profile, favorite, review, admin, AI nếu cấu hình và media.
- [ ] Quyết định có chấp nhận mất upload trên Render Free hay cần storage bền vững.
- [ ] Gửi URL demo sau khi xác nhận có thể truy cập từ Internet.

## URL bàn giao

- Website demo: **chưa triển khai — chưa có URL**.
- Backend health check: **chưa triển khai — chưa có URL**.

Nguồn provider được tham khảo: [Vite on Vercel](https://vercel.com/docs/frameworks/frontend/vite), [Vercel environment variables](https://vercel.com/docs/environment-variables), [Render Blueprint specification](https://render.com/docs/blueprint-spec), [Render Python version](https://render.com/docs/python-version), [Render Free limitations](https://render.com/docs/free), [Render health checks](https://render.com/docs/health-checks), [OpenStreetMap Deutschland services](https://www.openstreetmap.de/nutzen/dienste-osm-de/) và [OpenStreetMap Deutschland map style](https://openstreetmap.de/germanstyle/).
