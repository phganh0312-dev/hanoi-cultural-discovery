# HanoiCulturalMap

**Đề tài:** Thiết kế và xây dựng hệ thống khám phá không gian văn hóa cá nhân tại Hà Nội ứng dụng trí tuệ nhân tạo.

HanoiCulturalMap kết hợp bản đồ văn hóa Hà Nội với tìm kiếm thông minh và nhật ký khám phá cá nhân, giúp người dùng tìm địa điểm phù hợp rồi lưu lại trải nghiệm của mình.

[![React](https://img.shields.io/badge/React-UI-61DAFB?logo=react&logoColor=20232A)](https://react.dev/)
[![Vite](https://img.shields.io/badge/Vite-build-646CFF?logo=vite&logoColor=white)](https://vite.dev/)
[![FastAPI](https://img.shields.io/badge/FastAPI-API-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![MySQL](https://img.shields.io/badge/MySQL-database-4479A1?logo=mysql&logoColor=white)](https://www.mysql.com/)
[![Leaflet](https://img.shields.io/badge/Leaflet-maps-199900?logo=leaflet&logoColor=white)](https://leafletjs.com/)

**Demo:** Đang chuẩn bị triển khai. Hiện chưa có URL công khai.

![Giao diện bản đồ HanoiCulturalMap](docs/images/hanoi-cultural-map-desktop.png)

## Giới thiệu

HanoiCulturalMap là ứng dụng web giúp người dân và khách tham quan khám phá các địa điểm văn hóa tại Hà Nội trên bản đồ. Người dùng có thể tìm theo tên, danh mục hoặc tag, xem sự kiện gắn với địa điểm và lưu lại nơi mình quan tâm.

Sản phẩm hướng tới trải nghiệm khám phá có tính cá nhân: mỗi tài khoản có danh sách yêu thích, lịch sử ghé thăm, địa điểm riêng và nhật ký kèm cảm nhận, ảnh. Trợ lý AI có thể phân tích yêu cầu bằng ngôn ngữ tự nhiên để gợi ý địa điểm; việc gửi ngữ cảnh nhật ký riêng tư cần người dùng bật đồng ý.

## Chức năng

Các chức năng dưới đây đã có trong mã nguồn ứng dụng. Khả năng dùng AI cần cấu hình `OPENAI_API_KEY`; việc tải và giữ ảnh trên máy chủ demo phụ thuộc cấu hình lưu trữ của môi trường triển khai.

### Khám phá văn hóa

- Xem bản đồ và danh sách địa điểm.
- Tìm kiếm, lọc theo danh mục, phường và tag.
- Xem thông tin địa điểm, đánh giá và sự kiện liên quan.

### Cá nhân hóa

- Đăng ký, đăng nhập, cập nhật hồ sơ và đổi mật khẩu.
- Lưu địa điểm yêu thích, lịch sử ghé thăm và đánh giá.
- Tạo địa điểm cá nhân và nhật ký khám phá.
- Đính kèm ảnh vào địa điểm cá nhân và bài nhật ký.

### Trợ lý AI

- Nhận yêu cầu tìm kiếm bằng ngôn ngữ tự nhiên và chuyển thành tiêu chí tra cứu địa điểm.
- Có thể dùng thông tin nhật ký cá nhân khi người dùng chủ động cho phép.

### Sự kiện và quản trị

- Xem sự kiện, lịch diễn ra và địa điểm tổ chức.
- Tài khoản quản trị có thể quản lý địa điểm, danh mục, tag, sự kiện và trạng thái tài khoản.

## Kiến trúc

```mermaid
flowchart LR
    U[Người dùng] --> FE[React + Vite + Leaflet]
    FE -->|HTTP API| BE[FastAPI]
    BE -->|MySQL Connector/Python| DB[(MySQL)]
    BE -. tìm kiếm ngôn ngữ tự nhiên .-> AI[OpenAI API, tùy chọn]
```

Frontend và backend giao tiếp qua API HTTP. Backend quản lý kết nối MySQL; khóa OpenAI chỉ được cấu hình ở backend. Sơ đồ này mô tả kiến trúc trong mã nguồn, không phải sơ đồ hạ tầng đã triển khai.

## Công nghệ

| Phần | Công nghệ đang dùng |
| --- | --- |
| Frontend | React, Vite, React Leaflet, Leaflet, Leaflet MarkerCluster, Axios, Lucide React |
| Backend | Python, FastAPI, Uvicorn, Pydantic, MySQL Connector/Python |
| Xác thực | Argon2, PyJWT, cookie HttpOnly |
| Ảnh | Pillow, pillow-heif, python-multipart |
| AI | Thư viện OpenAI; API key tùy chọn, cấu hình ở backend |
| Database | MySQL |
| Kiểm thử | pytest, HTTPX, Node.js test runner, oxlint |

## Cấu trúc thư mục

```text
.
├── app/                 # FastAPI, router, schema API, service và kết nối DB
├── frontend/            # Ứng dụng React/Vite và kiểm thử frontend
├── database/            # Schema, seed demo, ERD và tài liệu database
├── docs/                # Tài liệu tính năng và ảnh giao diện đã kiểm tra
├── scripts/             # Script quản trị và các migration lịch sử
├── tests/               # Kiểm thử backend
├── requirements.txt     # Dependencies backend
├── requirements-dev.txt # Dependencies kiểm thử
├── .env.example         # Mẫu biến môi trường backend
└── README.md
```

Các script migration trong `scripts/` là lịch sử nâng cấp database hiện có; không chạy chúng trên database đã khớp với `database/schema.sql`. Xem hướng dẫn trong [database/migrations/README.md](database/migrations/README.md).

## Database

Schema hiện có **16 bảng và 22 khóa ngoại**. Ảnh ERD hiển thị khóa và đường quan hệ; có thể mở ảnh để phóng to.

[![ERD HanoiCulturalMap](database/ERD.png)](database/ERD.png)

- [Hướng dẫn tạo database và nhập seed](database/README.md)
- [Mô tả bảng, khóa và quan hệ](database/Database_Design.md)
- [Schema MySQL](database/schema.sql)
- [Dữ liệu demo công khai](database/seed_demo.sql)

`schema.sql` là snapshot cấu trúc, không chứa hàng dữ liệu. `seed_demo.sql` cung cấp dữ liệu danh mục văn hóa, địa điểm, tag và sự kiện; không tạo tài khoản hay dữ liệu cá nhân. Chỉ nhập schema vào database mới hoặc môi trường demo riêng; không chạy lên database local đang dùng.

## Cài đặt và chạy local

Yêu cầu: Python 3.10 trở lên, Node.js `^20.19.0` hoặc `>=22.12.0` theo yêu cầu Vite hiện khóa trong project, npm và MySQL 8.x.

### 1. Clone và cài backend

```powershell
git clone https://github.com/phganh0312-dev/hanoi-cultural-discovery.git HanoiCulturalMap
cd HanoiCulturalMap
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Để chạy kiểm thử backend, cài thêm:

```powershell
python -m pip install -r requirements-dev.txt
```

### 2. Tạo database demo mới

Chỉ chạy hai lệnh này khi MySQL local sẵn sàng tạo database `do_an_1` mới. Lệnh schema tạo các bảng; lệnh seed thêm dữ liệu danh mục, địa điểm và sự kiện. Hướng dẫn và lưu ý chi tiết ở [database/README.md](database/README.md).

```powershell
cmd /c "mysql -u root -p --default-character-set=utf8mb4 < database\schema.sql"
cmd /c "mysql -u root -p do_an_1 < database\seed_demo.sql"
```

### 3. Cấu hình backend

Tạo `.env` ở thư mục gốc từ file mẫu rồi điền thông tin MySQL local và một JWT secret riêng:

```powershell
Copy-Item .env.example .env
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Giữ `.env` ở máy local, không commit file này. `OPENAI_API_KEY` chỉ cần khi muốn bật trợ lý AI.

### 4. Cài và chạy frontend

Mở terminal thứ hai:

```powershell
cd frontend
Copy-Item .env.example .env
npm.cmd ci
npm.cmd run dev
```

Mặc định Vite dùng `VITE_API_BASE_URL=/api` rồi proxy `/api` và `/media` tới FastAPI ở `http://127.0.0.1:8000`. Mở địa chỉ frontend được in trong terminal, thường là `http://127.0.0.1:5173`.

Chạy backend từ thư mục gốc:

```powershell
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

API docs: `http://127.0.0.1:8000/docs`. Endpoint `GET /health/db` kiểm tra khả năng lấy kết nối MySQL từ pool.

## Biến môi trường

Backend dùng `.env` tại thư mục gốc:

| Biến | Mục đích |
| --- | --- |
| `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD`, `DB_NAME` | Kết nối MySQL |
| `DB_POOL_SIZE`, `DB_POOL_WAIT_SECONDS`, `DB_CONNECT_TIMEOUT_SECONDS` | Giới hạn và thời gian chờ connection pool |
| `DB_SSL_CA` | Đường dẫn CA tùy chọn; khi đặt, backend xác minh certificate và hostname TLS |
| `JWT_SECRET_KEY` | Khóa ký JWT, cần ít nhất 32 byte |
| `AUTH_JWT_TTL_MINUTES`, `AUTH_REMEMBER_JWT_TTL_MINUTES` | Thời hạn session |
| `AUTH_COOKIE_NAME`, `AUTH_COOKIE_SECURE`, `AUTH_COOKIE_SAMESITE` | Cấu hình cookie đăng nhập |
| `APP_ENV` | Môi trường ứng dụng; đặt `production` khi deploy |
| `CORS_ALLOWED_ORIGINS` | Danh sách origin frontend, phân cách bằng dấu phẩy |
| `OPENAI_API_KEY`, `OPENAI_MODEL` | Cấu hình trợ lý AI; chỉ lưu ở backend |
| `MEDIA_ROOT` | Thư mục ảnh; mặc định là `app/uploads`, thư mục riêng tư được tạo cạnh đó |

Frontend dùng `frontend/.env`; hiện có `VITE_API_BASE_URL`. Giá trị `/api` dành cho proxy cùng origin, còn khi gọi backend trực tiếp hãy đặt URL gốc của API, ví dụ `https://api.example.com` (không thêm `/api`). Biến `VITE_*` được đưa vào bundle trình duyệt, vì vậy không đặt secret ở frontend.

## Kiểm thử và build

Từ thư mục gốc:

```powershell
python -m pytest -q
python -m compileall -q app tests
```

Trong thư mục `frontend/`:

```powershell
npm.cmd test
npm.cmd run lint
npm.cmd run build
```

Backend unit test và kiểm tra logic/API được chạy bằng pytest. Bộ kiểm thử cũng có HTTP integration test dùng FastAPI `TestClient` với dependency giả lập; đây không phải kiểm thử tích hợp với MySQL thật. Frontend test dùng Node.js test runner. `npm.cmd run build` kiểm tra bundle production và xuất vào `frontend/dist/`. Có thể kiểm tra API đang chạy bằng `GET /` và `GET /health/db`; endpoint database cần cấu hình MySQL hoạt động.

Kết quả kiểm tra workspace ngày 30/12/2026: pytest **78 passed**, frontend test **19 passed**, Python compile **pass**, Vite build **pass**. Oxlint hoàn tất nhưng còn 3 cảnh báo `react(set-state-in-effect)` ở `ProfilePage.jsx`, `PlaceReviews.jsx` và `AdminPage.jsx`; build cảnh báo bundle JavaScript chính khoảng 502 kB vượt nhẹ ngưỡng 500 kB. Đây là cảnh báo, không phải lỗi build.

## Trạng thái dự án

Đây là sản phẩm Đồ án 1 đang được hoàn thiện. Repository hiện có mã nguồn ứng dụng, tài liệu database và dữ liệu demo tái tạo được. Chưa có URL demo công khai; việc chọn hosting, database online, lưu trữ ảnh bền vững và kiểm tra end-to-end trên môi trường cloud là các bước triển khai tiếp theo.

Thông tin về các bước đó nằm trong [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md). Không commit, push hoặc deploy khi chưa được chủ dự án cho phép.
