# Kiểm toán GitHub HanoiCulturalMap

Ngày kiểm toán: 30/12/2026

## 1. Kết luận

- **GitHub readiness: Có điều kiện.** Chưa thấy secret được Git track hoặc dấu hiệu credential trong Git history theo các mẫu kiểm tra; tuy nhiên history có metadata email tác giả không phải GitHub noreply cần chủ repo tự xem xét; có hướng dẫn cấu hình noreply cho commit tương lai bên dưới. Working tree còn nhiều thay đổi có trước master task và chưa stage.
- **Security readiness: Chưa có blocker đã xác nhận.** `.env` cục bộ có mặt nhưng bị ignore; không đưa giá trị nhạy cảm vào báo cáo. Cần rà lại file/ảnh và danh sách stage trước khi public.
- **README readiness: Đạt cho mục tiêu giới thiệu và cài local.** Đường dẫn file tương đối tồn tại; ảnh giao diện và ERD có thật. Không xác minh cài mới hoàn toàn hoặc import schema lên DB mới trong audit này.
- **Database documentation readiness: Đạt về số lượng và quan hệ.** `schema.sql`, `Database_Design.md`, `erd.dot` và `ERD.png` đều thể hiện 16 bảng, 22 quan hệ.
- **Deployment readiness: Đủ để bắt đầu cấu hình dịch vụ, chưa xác minh deploy thực tế.** Cloud DB, CORS/cookie trên domain thật và lưu ảnh sau redeploy còn cần kiểm thử thủ công.

## 2. Git status và nguồn gốc thay đổi

`git status --short` được kiểm tra; **không có thay đổi staged**. Các mục dưới đây tồn tại trước master task, trừ phần giao nhau được ghi rõ.

### Đã modified trước master task

- `.gitignore`
- `app/routers/admin.py`, `assistant.py`, `categories.py`, `events.py`, `memories.py`, `places.py`, `reviews.py`, `tags.py`
- `app/services/assistant_search.py`
- `frontend/src/services/adminApi.js`, `frontend/src/services/api.js`
- `tests/test_assistant_api.py`, `tests/test_assistant_http.py`, `tests/test_memories_api.py`

### Đã deleted trước master task

- `frontend/src/assets/react.svg`
- `frontend/src/assets/vite.svg`

Không tìm thấy tham chiếu đến hai SVG mặc định này trong source/docs đã quét; hiện có thể loại khỏi repository.

### Đã untracked trước master task

- Database: `database/Database_Design.md`, `ERD.png`, `README.md`, `erd.dot`, `render_erd.py`, `schema.sql`, `seed_demo.sql`, `migrations/README.md`
- `docs/images/hanoi-cultural-map-desktop.png`, `docs/place-image-report.csv`
- `frontend/.env.example`, `pytest.ini`, `SYSTEM_TEST_REPORT.md`

### Thuộc master task hoặc được cập nhật tiếp trong master task

- `README.md`, `.env.example`, `.gitignore`, `app/database/connection.py`, `app/services/image_upload.py` đã dirty từ trước và được cập nhật tiếp trong master task/audit. `.gitignore` được bổ sung đúng bốn đuôi backup; các rule hợp lệ khác được giữ nguyên.
- Tạo `docs/DEPLOYMENT.md`; cập nhật `SYSTEM_TEST_REPORT.md` để bỏ PID cục bộ và số FK cũ.
- Báo cáo này là file mới của lượt audit.

Không có file nào được stage, commit, push hoặc deploy.

## 3. GitHub: public / loại trừ / kiểm tra thêm

### Nên public sau khi xem staged diff

- Source ứng dụng và test: `app/`, `frontend/src/`, `frontend/public/`, `tests/`, `scripts/`.
- README, tài liệu Markdown, `requirements*.txt`, `frontend/package.json`, `frontend/package-lock.json`, `pytest.ini`, `.gitignore`.
- Mẫu cấu hình `.env.example`, `frontend/.env.example` (giá trị secret để trống).
- Database structure và tài liệu: `database/schema.sql`, `database/seed_demo.sql`, `database/Database_Design.md`, `database/ERD.png`, `database/erd.dot`, `database/render_erd.py`, `database/README.md`, `database/migrations/README.md`.
- Ảnh giao diện `docs/images/hanoi-cultural-map-desktop.png`; ảnh đã mở kiểm tra, không thấy thông tin tài khoản cá nhân.
- 23 file SVG trong `frontend/public/stickers/`; 25 vị trí map decoration đều trỏ tới file hợp lệ, không thiếu hoặc thừa asset.
- `docs/DEPLOYMENT.md`, `SYSTEM_TEST_REPORT.md`, báo cáo audit này.

`seed_demo.sql` chỉ insert category, tag, place, event, event schedule và bảng nối; không insert user/session/diary.

### Không public

- `.env`, `frontend/.env`, file chứa API key, password, JWT/token thật.
- File upload trong `app/uploads/` ngoài `.gitkeep`, `app/private-memory-images/`, ảnh nhật ký/avatar riêng tư.
- `node_modules/`, `.venv/`, cache, log, `frontend/dist/`, output kiểm thử cục bộ.
- Database backup/dump chứa dữ liệu thật. `.gitignore` hiện chặn `*.sql.gz`, `*.dump`, `*.bak`, `*.backup`; các file SQL nguồn không bị ignore.

Kiểm tra tracking không thấy `.env` thật, key file hay dump đã commit. `app/uploads/.gitkeep` là file duy nhất đang track trong upload folder và an toàn. Đã kiểm tra bốn mẫu backup mới bị ignore; `database/schema.sql`, `database/seed_demo.sql` và đường dẫn migration SQL không bị ignore.

### Cần kiểm tra thêm trước khi public

- **Git author metadata:** lịch sử có một địa chỉ email tác giả không phải GitHub noreply. Không in địa chỉ ra báo cáo; chủ repo cần xác nhận có muốn công khai metadata này không.
- **Ảnh:** rà tiếp license/credit và URL trong `docs/place-image-report.csv`; nguồn/quyền của screenshot và `frontend/src/assets/hero.png` chưa được chứng minh trong repository.
- Rà staged diff cuối cùng; không stage nguyên workspace vì có nhiều thay đổi từ trước master task.

## 4. Bảo mật

- `.env` tồn tại tại máy hiện tại và bị ignore. `.env.example` chỉ chứa mẫu trống; `frontend/.env.example` chỉ đặt API base `/api`.
- Scan file làm việc tìm thấy `.env` và `docs/AI_COMPANION.md` là ứng viên theo mẫu secret. `.env` là file local bị ignore; kết quả trong tài liệu AI là placeholder `OPENAI_API_KEY`, không phải key thật. Không ghi giá trị vào báo cáo.
- Scan Git history không thấy `.env`, key file, database dump hoặc mẫu token/password phổ biến trong object đã commit. Đây là kiểm tra theo pattern, không phải chứng minh tuyệt đối rằng lịch sử không có mọi loại secret.
- Metadata hiện tại có một định danh email tác giả không phải GitHub noreply; địa chỉ đầy đủ không được in trong báo cáo. Để dùng noreply cho commit tương lai: trong GitHub Settings → Emails bật “Keep my email addresses private”, lấy địa chỉ noreply được GitHub hiển thị rồi cấu hình `git config --global user.email "ID+USERNAME@users.noreply.github.com"` (hoặc `git config user.email ...` chỉ cho repository này). Nên dùng chính xác địa chỉ ID-based hiển thị trong tài khoản. Cấu hình này chỉ áp dụng cho commit mới; metadata commit cũ không tự đổi. Không rewrite history. Xem [GitHub: Setting your commit email address](https://docs.github.com/en/account-and-profile/how-tos/email-preferences/setting-your-commit-email-address).
- Upload và thư mục ảnh riêng tư đã được ignore. Không thấy file upload cá nhân được track.
- Không thấy route/API key client-side trong frontend; key OpenAI được cấu hình phía backend.

## 5. README và nguồn gốc ảnh

- Ảnh bản đồ có đường dẫn tương đối `docs/images/hanoi-cultural-map-desktop.png`, tồn tại và có kích thước 1440×1000.
- ERD nhúng từ `database/ERD.png`, tồn tại, kích thước 9320×7480. GitHub sẽ co ảnh theo chiều rộng trang; link ảnh cho phép mở bản gốc để đọc field và quan hệ.
- Các link nội bộ trong README trỏ tới file tồn tại, bao gồm database guide, schema, seed, design doc, migrations guide và deployment guide.
- Lệnh clone đặt tên thư mục `HanoiCulturalMap` khớp lệnh `cd`. Lệnh cài backend/frontend khớp cấu trúc và package hiện tại. Các lệnh import MySQL chưa chạy trong audit để không tác động database; chỉ chạy theo hướng dẫn khi tạo DB mới.
- Chức năng mô tả có trong source. Trợ lý AI phụ thuộc cấu hình API key; tính bền vững của ảnh phụ thuộc môi trường deploy. README ghi rõ chưa có URL demo.
- README trình bày kiến trúc, chức năng, database, cấu hình và kiểm thử đủ để hiểu sản phẩm mà chưa cần đọc toàn bộ source.

### Nguồn và giấy phép ảnh

| Ảnh | Phân loại | Bằng chứng và giới hạn |
| --- | --- | --- |
| `database/ERD.png` (nhúng trong README) | Do project tạo | `database/render_erd.py` tạo ảnh từ `database/schema.sql`; cả source và script đều có trong repository. |
| `docs/images/hanoi-cultural-map-desktop.png` (nhúng trong README) | Chưa xác định đầy đủ | Là ảnh giao diện project theo nội dung ảnh; PNG không có metadata ghi nguồn/tác giả, repository không có giấy phép hoặc biên bản xác nhận người chụp. Attribution Leaflet/OpenStreetMap hiển thị trên bản đồ. Không kết luận quyền sử dụng ảnh đã được xác nhận. |
| `frontend/src/assets/hero.png` (không nhúng trong README/docs/images) | Chưa xác định | Không tìm thấy tham chiếu trong source; file không có metadata nguồn/giấy phép. Nên xác nhận nguồn hoặc loại khỏi danh sách public. |
| `frontend/public/stickers/*.svg` | Chưa xác định đầy đủ | 23 file được tham chiếu bởi 25 vị trí trang trí; không có thông tin tác giả/giấy phép trong repository. Được giữ nguyên theo yêu cầu. |

`docs/images/` hiện chỉ có screenshot bản đồ ở trên. Chưa có bằng chứng ghi nhận ảnh tự chụp/tự tạo của người dự án; ERD là tài liệu hình được sinh từ source của project. Không ảnh nào được gán license bên thứ ba khi repository chưa có chứng cứ.

## 6. Database documents

| Nguồn | Kiểm tra |
| --- | ---: |
| `database/schema.sql` | 16 `CREATE TABLE`, 22 `FOREIGN KEY` |
| `database/Database_Design.md` | 16 mục bảng |
| `database/erd.dot` | 16 node bảng, 22 edge quan hệ R01–R22 |
| `database/ERD.png` | Mở kiểm tra ảnh, tiêu đề ghi 16 bảng và 22 FK |

ERD có đường nối gắn tại field FK, thể hiện khóa kết hợp trong `personal_diary_entry` tới `personal_place`, và khóa chính kết hợp ở bảng nối. `favorite` và `user_favorite` là hai node riêng. Không thấy quan hệ thừa hoặc thiếu khi đối chiếu số lượng và mã quan hệ trong DOT với schema.

Không sửa schema, seed hoặc database trong lượt audit.

## 7. Deploy audit

### Đã kiểm tra trong source/config

- Frontend dùng `VITE_API_BASE_URL`; `localhost` chỉ xuất hiện trong cấu hình Vite dev proxy, không hardcode vào client production API module.
- Backend có thể chạy Uvicorn trên `0.0.0.0:$PORT`; có `/health/db` và CORS theo environment variable.
- Cookie production buộc Secure; SameSite và CORS có cấu hình theo môi trường.
- `DB_SSL_CA` tùy chọn bật kiểm tra certificate và hostname trong MySQL Connector/Python.
- `MEDIA_ROOT` cho phép đưa upload ra khỏi source tree; thư mục ảnh nhật ký riêng nằm cạnh media root. Mặc định local vẫn giữ nguyên.
- Runtime đã kiểm tra trên Python 3.13.14, Node 26.13.1; frontend build thành công. Vite yêu cầu Node `^20.19.0 || >=22.12.0`.

### Chưa kiểm chứng ngoài local

- Không có hosting, cloud database, domain, persistent disk hay object storage được tạo.
- Chưa kiểm thử CORS/cookie liên domain, login trên browser production, TLS với CA của provider, ảnh tồn tại sau restart/redeploy, quota OpenAI hoặc health check trên cloud.
- `requirements.txt` chưa pin phiên bản Python packages và repo không có runtime file Python riêng; Python 3.13.14 là runtime đã chạy test, không phải xác nhận mọi hosting mặc định tương thích.
- Rate limiter hiện ở bộ nhớ process; khi scale nhiều instance cần đánh giá lại.

## 8. Việc chủ repo cần làm

1. Xác nhận provenance/quyền sử dụng screenshot, sticker SVG và asset chưa rõ nguồn; rà license/credit và URL trong CSV. Cân nhắc không public `frontend/src/assets/hero.png`, vì asset không có tham chiếu source.
2. Xác nhận metadata email trong Git history trước khi public; nếu muốn, đặt GitHub noreply cho commit tương lai theo hướng dẫn trên.
3. Rà `git diff` và `git status --short`, stage có chọn lọc, kiểm tra lại những gì sẽ public.
4. Nếu triển khai demo: tạo DB cloud riêng, nhập schema/seed vào DB mới, đặt secrets/TLS/CORS/domain và chọn persistent image storage; sau đó chạy end-to-end trên URL thật.

Báo cáo không stage, commit, push, deploy hoặc sửa database.
