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

### Chạy TC5 – khởi động lại RabbitMQ (chia Terminal làm 3 ô)
| Kịch bản | Ô 1 | Ô 2 | Ô 3 |
|---|---|---|---|
| TC5 | Ctrl + C (tắt consumer, **phải tắt trước khi gửi**) | `python -m academic.app` | `python -m tools.reset` → `python -m tools.send_batch async 3` → kiểm tra queue → `docker restart tuition-rabbitmq` → chờ khoảng 20 giây → kiểm tra queue lần nữa → bật lại consumer ở ô 1 → `python -m tools.report` |

Lệnh kiểm tra queue (chạy ở ô 3, trước và sau khi restart):
```powershell
docker exec tuition-rabbitmq rabbitmqctl list_queues name messages
```

Kết quả đúng: `finance.tuition 3` cả trước lẫn sau khi restart; bật consumer thì ô 1 in 3 dòng `[PROCESSED]`. Nếu lệnh báo node down thì chờ thêm 10 giây. Thông điệp còn nguyên nhờ đủ ba điều kiện: queue `durable`, message `delivery_mode=2`, dữ liệu RabbitMQ nằm trên volume `rabbitmq_data` với `hostname` cố định.

### Kiểm tra chống trùng sau TC6
Sau khi chạy lại consumer ở TC6 (consumer in `[DUPLICATE] ... redelivered=True`), chạy ở ô 3:
```powershell
python -m tools.report
docker exec tuition-postgres psql -U app -d finance_db -c "SELECT request_id, amount FROM tuition_fees;"
docker exec tuition-postgres psql -U app -d finance_db -c "SELECT event, redelivered, at FROM processing_log ORDER BY id;"
```

Kết quả đúng: report ghi `PROCESSED, DUPLICATE*`; `tuition_fees` chỉ có **1 dòng**; `processing_log` có 2 dòng `PROCESSED | f` rồi `DUPLICATE | t`. Lần giao lại bị chặn nhờ `request_id UUID NOT NULL UNIQUE` (db/init.sql) và `INSERT ... ON CONFLICT (request_id) DO NOTHING` (finance/service.py).

### Lỗi thường gặp
| Hiện tượng | Nguyên nhân | Cách xử lý |
|---|---|---|
| `password authentication failed for user "app"` | Máy đã cài PostgreSQL, chiếm cổng 5432 trước Docker | Trong `.env` đặt `PG_PORT=5433` rồi chạy `docker compose up -d` (docker-compose đọc cùng biến này) |
| `Fatal error in launcher: Unable to create process` khi chạy pip | Thư mục `.venv` được chép từ máy khác | Xoá `.venv` rồi tạo lại bằng `python -m venv .venv` |
| TC5: `list_queues` ra 0 | Consumer vẫn chạy và đã lấy hết message | Tắt consumer trước khi gửi |
| TC6: chạy lại consumer vẫn `[CRASH]` | Biến `CRASH_AFTER_COMMIT` còn bật trong ô đó | `Remove-Item Env:CRASH_AFTER_COMMIT` hoặc mở ô mới |
| Sửa `db/init.sql` nhưng bảng không đổi | Script chỉ chạy khi volume `pg_data` còn trống | `docker compose down -v` rồi `docker compose up -d` |
