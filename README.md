# Hanoi Cultural Map – Bản đồ văn hóa Hà Nội

Hanoi Cultural Map là ứng dụng giúp người dùng tìm kiếm và khám phá các địa
điểm giao lưu văn hóa tại Hà Nội. Ứng dụng kết nối với cơ sở dữ liệu MySQL
`do_an_1` hiện có; mã nguồn không tạo, sửa hoặc xóa bảng hay dữ liệu.

## Công nghệ

- Python
- FastAPI và Uvicorn
- MySQL và MySQL Connector/Python
- python-dotenv

## Cấu trúc thư mục

```text
app/
  database/       Kết nối MySQL
  models/         Mô hình dữ liệu
  routers/        Các nhóm API
  schemas/        Lược đồ API
  services/       Logic nghiệp vụ
  main.py         Ứng dụng FastAPI và các endpoint kiểm tra
tests/            Kiểm thử
docs/             Tài liệu dự án
scripts/          Tiện ích và tập lệnh
.env.example      Mẫu cấu hình môi trường
requirements.txt  Các thư viện Python
```

## Cài đặt

Yêu cầu Python 3.10 trở lên và một máy chủ MySQL đã có cơ sở dữ liệu
`do_an_1`.

1. Tạo và kích hoạt môi trường ảo:

   ```powershell
   python -m venv .venv
   .venv\Scripts\Activate.ps1
   ```

2. Cài đặt thư viện:

   ```powershell
   pip install -r requirements.txt
   ```

3. Sao chép `.env.example` thành `.env`, sau đó cập nhật thông tin kết nối
   MySQL trên máy của bạn. Không chia sẻ hoặc commit `.env`.

## Chạy ứng dụng

```powershell
uvicorn app.main:app --reload
```

- `GET /`: kiểm tra API đang hoạt động.
- `GET /health/db`: kiểm tra khả năng kết nối MySQL.
- Tài liệu API tương tác: `http://127.0.0.1:8000/docs`.
