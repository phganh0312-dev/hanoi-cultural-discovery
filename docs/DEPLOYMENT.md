# HanoiCulturalMap — triển khai demo frontend

## Trạng thái

Cấu hình frontend đã deploy thành công lên GitHub Pages từ branch `main`. Workflow run đầu tiên hoàn tất cả job build và deploy; website, bundle JavaScript, stylesheet và favicon đã trả HTTP 200 khi kiểm tra.

| Thành phần | Trạng thái |
| --- | --- |
| Frontend | React + Vite, build tĩnh lên GitHub Pages |
| Backend FastAPI | Chưa có hosting online |
| MySQL online | Chưa có database online |
| Website demo | [https://phganh0312-dev.github.io/hanoi-cultural-discovery/](https://phganh0312-dev.github.io/hanoi-cultural-discovery/) |
| Backend health check | Chưa có URL vì backend chưa deploy |

## Kiến trúc demo hiện tại

```mermaid
flowchart LR
    B[Trình duyệt] --> P[GitHub Pages: React + Vite]
    P --> D[Dữ liệu mẫu tĩnh từ seed_demo.sql]
    B -. tile chính / dự phòng .-> O[OpenStreetMap France / Deutschland]
    P -. các chức năng cần API .-> N[Thông báo backend chưa kết nối]
```

GitHub Pages chỉ phục vụ file tĩnh. Workflow bật `VITE_DEMO_MODE=true` khi build. Demo dùng danh mục mẫu công khai trong `database/seed_demo.sql` để xem bản đồ, tìm kiếm, lọc theo danh mục/quận phường/tag, xem chi tiết địa điểm và lịch sự kiện. Đây không phải dữ liệu cập nhật trực tuyến. Seed không có URL ảnh địa điểm nên giao diện dùng placeholder thay vì tự thêm ảnh.

Đăng nhập, đăng ký, hồ sơ, yêu thích, đánh giá, nhật ký cá nhân, quản trị và tìm kiếm AI cần backend. Demo không giả lập các chức năng này; giao diện báo rằng cần kết nối backend. Không có API key hoặc secret nào cần đặt trong Pages.

## Cấu hình GitHub Pages

Workflow [`.github/workflows/deploy-pages.yml`](../.github/workflows/deploy-pages.yml) chạy test, lint, build rồi deploy artifact khi push lên branch `main`. Build dùng Node.js 24 và `npm ci`.

Vite lấy tên repository từ `GITHUB_REPOSITORY` trong Actions để đặt base thành `/hanoi-cultural-discovery/`. Khi chạy local, base là `/`. Favicon, bundle Vite và sticker dùng base path; điều hướng admin dùng hash URL để tải lại trang không yêu cầu GitHub Pages trả một đường dẫn con như `/admin`.

Repository deploy Pages bằng **GitHub Actions**. Có thể xem source ở **Settings → Pages → Build and deployment → Source**. Workflow tiếp tục chạy khi push lên `main` hoặc được khởi chạy thủ công. URL ở bảng trên đã được mở kiểm tra sau deployment.

Không cần đặt `VITE_API_BASE_URL` trên GitHub Pages trong chế độ demo. Workflow tự đặt `VITE_DEMO_MODE=true`; giá trị này không phải secret. Không đặt API key, mật khẩu, token hoặc thông tin DB trong biến `VITE_*`.

## Chạy local

### Chạy frontend với backend local

1. Tạo `.env` local từ `.env.example` và cấu hình MySQL phát triển; không commit `.env`.
2. Cài backend: `python -m pip install -r requirements.txt`.
3. Cài frontend từ thư mục `frontend`: `npm ci`.
4. Chạy backend từ repository root: `python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000`.
5. Ở terminal khác, chạy `npm run dev` trong `frontend`, rồi mở `http://localhost:5173`.

### Chạy frontend demo tĩnh

Trong PowerShell, từ thư mục `frontend`:

```powershell
npm ci
$env:VITE_DEMO_MODE = "true"
npm run dev
```

Tắt biến môi trường ở terminal sau khi dùng demo tĩnh bằng `Remove-Item Env:VITE_DEMO_MODE`.

## Cập nhật phiên bản

Sau khi thay đổi được chủ project duyệt, push lên `main`. GitHub Actions sẽ tự chạy test, lint và build; deploy chỉ chạy nếu các bước build thành công. Xem log trong tab Actions nếu workflow thất bại. Không cần commit thư mục `frontend/dist`.

## Giới hạn và hạng mục backend còn lại

- Tile nền ưu tiên raster style OSM France tại `*.tile.openstreetmap.fr/osmfr/`. Nếu hai tile đầu bị lỗi tải, frontend tự chuyển sang `tile.openstreetmap.de`. Attribution của dịch vụ tile đang dùng luôn hiển thị. Cả hai tile source chứa dữ liệu OpenStreetMap; dịch vụ được vận hành best-effort và không có SLA. Style Deutschland có thể hiển thị tên địa danh bằng cả ngôn ngữ địa phương và tiếng Đức.
- Dữ liệu địa điểm/sự kiện là mẫu tĩnh. Một số lịch sự kiện trong seed có ngày năm 2026 và có thể đã qua; không xem chúng là lịch hiện hành.
- Chưa có ảnh địa điểm trong seed demo; placeholder là có chủ ý.
- Không có endpoint backend hoặc health check online. `render.yaml` chỉ là cấu hình chuẩn bị, không chứng minh Render service đã được tạo.
- Không thể bật auth, cookie, hồ sơ, yêu thích, review, upload, nhật ký, admin, AI hoặc MySQL online chỉ bằng GitHub Pages. Muốn bật các chức năng này cần host FastAPI và MySQL riêng, sau đó thiết kế/cấu hình kết nối API, CORS, cookie/CSRF và storage ảnh phù hợp.
- Trước khi public, kiểm tra lại nội dung mẫu và quyền sử dụng tài nguyên hiển thị. Không thêm dữ liệu tài khoản hoặc dữ liệu cá nhân vào seed công khai.

## Kết quả kiểm tra

Kiểm tra local trên working tree hiện tại (Node.js 26.13.1; Vite build với `GITHUB_ACTIONS=true`, repository `phganh0312-dev/hanoi-cultural-discovery` và `VITE_DEMO_MODE=true`):

| Kiểm tra | Kết quả |
| --- | --- |
| `npm.cmd test` | 22 passed |
| `npm.cmd run lint` | Exit 0; 3 cảnh báo React `set-state-in-effect` trong PlaceReviews, ProfilePage và AdminPage |
| `npm.cmd run build` | Thành công; bundle chính 516.12 kB, vượt ngưỡng cảnh báo 500 kB |
| Vite preview tại `/hanoi-cultural-discovery/` | HTML, bundle JavaScript và favicon đều trả HTTP 200 |
| Sticker trong build output | 23 file SVG được copy vào `dist/stickers` |

Các kiểm tra local ở trên chưa xác minh GitHub Actions hoặc URL public; phần kiểm tra sau push ghi riêng kết quả remote.

Kiểm tra sau push: [GitHub Actions run #1](https://github.com/phganh0312-dev/hanoi-cultural-discovery/actions/runs/53265483244) có job `build` và `deploy` đều thành công. Website public, bundle JavaScript, stylesheet và favicon trả HTTP 200. Một tile PNG quanh trung tâm Hà Nội cũng trả HTTP 200; điều này chỉ xác nhận tile host có phản hồi tại thời điểm kiểm tra.

## URL bàn giao

- Website demo: https://phganh0312-dev.github.io/hanoi-cultural-discovery/ (đã kiểm tra HTTP 200).
- Backend health check: **chưa có; backend chưa được host online**.
