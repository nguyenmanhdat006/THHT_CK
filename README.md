# Chủ đề 06 – Tích hợp đồng bộ và bất đồng bộ (Academic → Finance)

## Cài đặt (Git Bash)
```bash
docker compose up -d
python -m venv .venv
source .venv/Scripts/activate
python -m pip install -r requirements.txt
python -m common.check_infra
```
- RabbitMQ UI: http://localhost:15672 (admin / admin123)
- PostgreSQL: localhost:5432 (app / app123)

## Chạy (mỗi lệnh một terminal)
```bash
python -m finance.api          # cổng 5002
python -m finance.consumer
python -m academic.app         # cổng 5001
```

## API của Academic
- `POST /sync/tuition`  – gọi Finance API, chờ phản hồi
- `POST /async/tuition` – gửi qua RabbitMQ, trả 202 ngay
- `GET /requests/<id>`  – xem trạng thái

Body: `{"student_id": "SV001", "semester": "2026-1", "amount": 5000000}`

## Công cụ
```bash
python -m tools.reset              # xoá dữ liệu + làm trống queue
python -m tools.send_batch sync 3  # gửi 3 yêu cầu đồng bộ
python -m tools.send_batch async 5 # gửi 5 yêu cầu bất đồng bộ
python -m tools.report             # bảng thời gian và trạng thái
```

## Kịch bản kiểm thử
| Mã | Thao tác |
|---|---|
| TC1 | Chạy finance.api, academic.app; `send_batch sync 1` |
| TC2 | Dừng finance.api; `send_batch sync 1`; chạy lại finance.api |
| TC3 | Chạy finance.consumer, academic.app; `send_batch async 1` |
| TC4 | Dừng consumer; `send_batch async 5`; xem UI (Ready = 5); chờ ~60 giây; chạy lại consumer |
| TC5 | Dừng consumer; `send_batch async 3`; `docker restart tuition-rabbitmq`; chạy lại consumer |
| TC6 | `CRASH_AFTER_COMMIT=1 python -m finance.consumer`; `send_batch async 1`; chạy lại consumer bình thường |

Chạy `tools.reset` trước và `tools.report` sau mỗi kịch bản.

## Làm lại từ đầu
```bash
docker compose down -v   # xoá toàn bộ dữ liệu
```


## Chạy trên Windows (PowerShell)

Các lệnh ở trên viết cho Git Bash. Nếu dùng PowerShell trong VS Code thì làm như sau.

### Cài đặt lần đầu
```powershell
docker compose up -d
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
python -m common.check_infra
```

Nếu `Activate.ps1` báo lỗi chặn script, chạy một lần lệnh sau rồi kích hoạt lại:
```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

### Lưu ý
- Docker Desktop phải đang chạy. Nếu không, `check_infra` sẽ đứng im.
- Trên Windows, `localhost` thử IPv6 trước nên mỗi request chậm thêm khoảng 2 giây. Vì vậy code dùng `127.0.0.1`.
- Request đầu tiên sau khi khởi động thường chậm hơn. Khi đo TC1 và TC3, nên gửi một request làm nóng rồi mới đo.
- Trong Terminal của VS Code, chuột phải là dán. Muốn xóa màn hình thì dùng Ctrl + Shift + P → `Terminal: Clear`.

### Chạy TC1–TC3 (chia Terminal làm 3 ô)
| Kịch bản | Ô 1 | Ô 2 | Ô 3 |
|---|---|---|---|
| TC1 | `python -m finance.api` | `python -m academic.app` | `python -m tools.reset` → `python -m tools.send_batch sync 1` → `python -m tools.report` |
| TC2 | Ctrl + C (tắt Finance) | `python -m academic.app` | `python -m tools.reset` → `python -m tools.send_batch sync 1` (nhận 503), sau đó bật lại Finance ở ô 1 rồi `python -m tools.report` |
| TC3 | `python -m finance.consumer` | `python -m academic.app` | `python -m tools.reset` → `python -m tools.send_batch async 1` → `python -m tools.report` |