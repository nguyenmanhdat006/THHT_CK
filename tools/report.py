# Ghép academic_db và finance_db theo request_id, tính thời gian (giây).
from common import db


def seconds(start, end):
    return f"{(end - start).total_seconds():.3f}" if start and end else "-"


with db.connect("academic_db") as conn:
    requests = conn.execute("SELECT * FROM tuition_requests ORDER BY sent_at").fetchall()
with db.connect("finance_db") as conn:
    fees = {f["request_id"]: f for f in conn.execute("SELECT * FROM tuition_fees")}
    logs = conn.execute("SELECT * FROM processing_log ORDER BY id").fetchall()

print(f"{'request':<9} {'mode':<6} {'SV':<6} {'academic':<15} "
      f"{'phản hồi':>9} {'chờ':>9} {'xử lý':>7}  finance")
for r in requests:
    f = fees.get(r["request_id"], {})
    events = [l["event"] + ("*" if l["redelivered"] else "")
              for l in logs if l["request_id"] == r["request_id"]]
    print(f"{str(r['request_id'])[:8]:<9} {r['mode']:<6} {r['student_id']:<6} "
          f"{r['status']:<15} {seconds(r['sent_at'], r['responded_at']):>9} "
          f"{seconds(r['sent_at'], f.get('received_at')):>9} "
          f"{seconds(f.get('received_at'), f.get('processed_at')):>7}  "
          f"{', '.join(events) or '-'}")
print("\n* = message được RabbitMQ giao lại (redelivered)")
