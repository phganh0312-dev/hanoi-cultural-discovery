# Checklist chuẩn bị public GitHub lần đầu

> Đây là danh sách staging đề xuất, không phải xác nhận đã publish. Không có lệnh Git nào trong tài liệu này được chạy.

## Trạng thái được kiểm toán

- `git status --short`: 19 file modified, 2 file deleted và 9 dòng untracked (Git gộp một số thư mục). `git ls-files --others --exclude-standard` mở rộng thành **16 file untracked**, gồm checklist này.
- Có **130 file đã được Git track** trong baseline hiện tại. Các file không đổi vẫn thuộc repository và không cần `git add` lại; danh sách chính xác có thể xem bằng `git ls-files`.
- Không có thay đổi staged.
- Có 6.326 đường dẫn local bị ignore, gồm `.env`, `node_modules`, Python cache, ảnh upload/nhật ký riêng tư và artifact kiểm thử. Không dùng `git add -f` với các đường dẫn này.
- Các file ứng dụng đã sửa trước master task được giữ như một nhóm: thay đổi connection pool/TLS, xử lý lỗi và phân trang API, cache tra cứu trợ lý, cấu hình ảnh và cập nhật client/test tương ứng. Không thấy hunk xóa chức năng; bộ test gần nhất đã ghi nhận 78 backend tests và 19 frontend tests pass. Những file này cần được stage cùng nhau để tránh lệch API-client/server.

### INCLUDE — 32 đường dẫn thay đổi/untracked đã kiểm tra

#### Cấu hình và source/test (18 file modified)

- `.env.example`
- `.gitignore`
- `app/database/connection.py`
- `app/routers/admin.py`
- `app/routers/assistant.py`
- `app/routers/categories.py`
- `app/routers/events.py`
- `app/routers/memories.py`
- `app/routers/places.py`
- `app/routers/reviews.py`
- `app/routers/tags.py`
- `app/services/assistant_search.py`
- `app/services/image_upload.py`
- `frontend/src/services/adminApi.js`
- `frontend/src/services/api.js`
- `tests/test_assistant_api.py`
- `tests/test_assistant_http.py`
- `tests/test_memories_api.py`

#### File không dùng trong source, staging thành hai xóa (2 file)

- `frontend/src/assets/react.svg`
- `frontend/src/assets/vite.svg`

Hai ảnh starter này không có tham chiếu trong source/docs đã quét. `git add` đúng path sẽ stage deletion; không có sticker nào nằm trong nhóm xóa này.

#### Tài liệu và database (12 file untracked)

- `SYSTEM_TEST_REPORT.md`
- `database/Database_Design.md`
- `database/ERD.png`
- `database/README.md`
- `database/erd.dot`
- `database/migrations/README.md`
- `database/render_erd.py`
- `database/schema.sql`
- `database/seed_demo.sql`
- `docs/DEPLOYMENT.md`
- `frontend/.env.example`
- `pytest.ini`

`schema.sql` đã kiểm đếm 16 bảng/22 FK; `seed_demo.sql` chỉ chứa dữ liệu catalog, địa điểm, event và bảng nối. ERD được sinh từ schema bằng source trong repository. Không có SQL dump trong nhóm này.

#### Lệnh staging INCLUDE — chỉ chạy sau khi chủ repo duyệt

```powershell
git add -- .env.example .gitignore app/database/connection.py app/routers/admin.py app/routers/assistant.py app/routers/categories.py app/routers/events.py app/routers/memories.py app/routers/places.py app/routers/reviews.py app/routers/tags.py app/services/assistant_search.py app/services/image_upload.py frontend/src/services/adminApi.js frontend/src/services/api.js tests/test_assistant_api.py tests/test_assistant_http.py tests/test_memories_api.py
git add -- SYSTEM_TEST_REPORT.md database/Database_Design.md database/ERD.png database/README.md database/erd.dot database/migrations/README.md database/render_erd.py database/schema.sql database/seed_demo.sql docs/DEPLOYMENT.md frontend/.env.example pytest.ini
git add -- frontend/src/assets/react.svg frontend/src/assets/vite.svg
```

## REVIEW — 27 đường dẫn hoặc quyết định cần chủ project xác nhận

README đang tham chiếu năm badge Shields.io; cả năm trả HTTP 200 với `image/svg+xml`. Hai ảnh nội bộ mà README nhúng (`docs/images/hanoi-cultural-map-desktop.png` và `database/ERD.png`) đều tồn tại. Screenshot vẫn ở REVIEW do chưa có provenance/license trong repository; ERD có source/script sinh trong project.

| Đường dẫn / quyết định | Lý do |
| --- | --- |
| `README.md` | Link tương đối hợp lệ, nhưng ảnh screenshot được nhúng bên dưới chưa có bằng chứng người chụp/giấy phép. README hiện đã được track; quyết định stage bản sửa sau khi giải quyết ảnh. |
| `docs/images/hanoi-cultural-map-desktop.png` | Screenshot thật của ứng dụng, 1440×1000, không thấy dữ liệu tài khoản. Metadata PNG không ghi tác giả/nguồn; attribution Leaflet/OpenStreetMap hiện trên ảnh nhưng không chứng minh quyền cho toàn screenshot. |
| `docs/place-image-report.csv` | Có tên địa điểm, URL/credit ảnh bên ngoài và trạng thái xác minh; cần chủ repo rà nguồn, giấy phép và việc có nên public toàn bộ CSV. Không thấy dữ liệu user trong các cột. |
| `frontend/src/assets/hero.png` | File đã track nhưng không có tham chiếu trong source và không có metadata nguồn/giấy phép. |
| `frontend/public/stickers/*.svg` (23 file) | Được giữ nguyên. 25 vị trí trong `frontend/src/map/decorations.js` trỏ tới đủ 23 file; 0 thiếu, 0 thừa. Repository không có provenance/giấy phép cho artwork. |
| `LICENSE` (chưa có file) | Chưa có LICENSE được track. Chủ repo cần chọn điều khoản cấp phép trước khi public; không tự thêm license thay chủ repo. |

**Lệnh staging sau khi được duyệt:** hiện chưa đề xuất lệnh cho REVIEW. Nếu screenshot được xác nhận dùng được cùng README hiện tại, staging hai file liên quan bằng `git add -- README.md docs/images/hanoi-cultural-map-desktop.png`.

Các file `README.md`, `frontend/src/assets/hero.png` và 23 sticker đã nằm trong baseline tracked. Chỉ bỏ chúng khỏi public tree bằng cách tạo thay đổi xóa được duyệt sau này; bỏ khỏi `git add` không làm chúng biến mất khỏi HEAD hoặc Git history.

## EXCLUDE — file nội bộ và dữ liệu local

### Không đưa vào lần public đầu

- `docs/GITHUB_AUDIT.md` — báo cáo kiểm toán nội bộ, chứa ghi chú về trạng thái local và lịch sử email tác giả.
- `docs/GITHUB_RELEASE_CHECKLIST.md` — checklist staging nội bộ.
- `.env`, `frontend/.env` và mọi file credential/token/secret thật. `.env` hiện tồn tại cục bộ, bị ignore; không in hoặc stage giá trị.
- `app/uploads/**` ngoại trừ `app/uploads/.gitkeep`; `app/private-memory-images/**`; avatar/ảnh nhật ký riêng tư.
- `artifacts/**`, `assistant_test_artifacts/**`, `frontend/node_modules/**`, `frontend/dist/**`, `.venv/**`, `__pycache__/**`, `.pytest_cache/**`, `.ruff_cache/**`, log/cache và file tạm.
- Backup database: `*.sql.gz`, `*.dump`, `*.bak`, `*.backup`. `.gitignore` đã chặn các mẫu này, còn `database/schema.sql`, `database/seed_demo.sql` và migration `.sql` không bị ignore.

Các `git add` ở trên dùng file path cụ thể và không bao gồm nhóm EXCLUDE. Không dùng `git add .`, `git add -A` hay `git add -f` cho lần staging này.

## Quy trình kiểm tra trước commit

1. Chủ repo quyết định provenance/giấy phép screenshot, CSV ảnh, sticker và `hero.png`; chọn LICENSE nếu muốn cấp phép code.
2. Xem lại nhóm INCLUDE và REVIEW. Chú ý các source/API-client/test đã thay đổi từ trước; không loại riêng một phía của cập nhật phân trang/cache.
3. Chạy các lệnh staging INCLUDE đã duyệt ở trên. Không stage các file REVIEW/EXCLUDE.
4. Kiểm tra secret và file riêng tư:

   ```powershell
   git status --short
   git diff --cached --name-status
   git diff --cached --check
   git diff --cached
   git ls-files --stage
   ```

5. Xác nhận `.env`, ảnh upload/private, artifact, dependency/cache và backup không xuất hiện trong `git diff --cached --name-status`.
6. Xác nhận README và toàn bộ ảnh được README tham chiếu đều nằm trong staged set; trước khi staging screenshot cần có xác nhận quyền sử dụng.
7. Chạy lại `python -m pytest -q`, `python -m compileall -q app tests`, rồi trong `frontend/`: `npm.cmd test`, `npm.cmd run lint`, `npm.cmd run build`.
8. Xác nhận lại số database là 16 bảng/22 FK và không có thay đổi database local.
9. Xem `git diff --cached` lần cuối. Chỉ sau khi chủ repo duyệt mới tạo commit; chưa push hoặc deploy trong checklist này.

## Git author email

Lịch sử hiện tại có metadata tác giả không phải GitHub noreply; email đầy đủ không được in ở đây. Chủ repo có thể bật “Keep my email addresses private” trong GitHub Settings → Emails, lấy địa chỉ noreply từ trang đó rồi đặt cho các commit tương lai:

```powershell
git config --global user.email "ID+USERNAME@users.noreply.github.com"
```

Có thể dùng `git config user.email "ID+USERNAME@users.noreply.github.com"` để chỉ áp dụng ở repository này. Thay placeholder bằng đúng địa chỉ GitHub hiển thị. Cấu hình mới không sửa metadata commit cũ; checklist này không yêu cầu rewrite history. Tham khảo [GitHub Docs: Setting your commit email address](https://docs.github.com/en/account-and-profile/how-tos/email-preferences/setting-your-commit-email-address).

## Kết luận

Trong các đường dẫn thay đổi/untracked hiện tại: **32 INCLUDE**, **3 REVIEW trong `git status`** (README, screenshot, CSV), **2 EXCLUDE** (hai tài liệu nội bộ). Khi tính cả baseline tracked, REVIEW còn có 23 sticker và `hero.png`, tổng **27 đường dẫn**. Ngoài ra có **6.326 đường dẫn ignored local** không public. Vấn đề còn chờ chủ repo: provenance ảnh/artwork, lựa chọn LICENSE và quyết định email cũ có thể công khai hay không.

Không có file nào được stage, commit, push, deploy, xóa hoặc sửa ngoài việc tạo checklist này.
