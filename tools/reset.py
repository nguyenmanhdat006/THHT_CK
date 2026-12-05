# Xoá dữ liệu cũ trước mỗi kịch bản.
from common import db, rabbit

with db.connect("academic_db") as conn:
    conn.execute("TRUNCATE tuition_requests")
with db.connect("finance_db") as conn:
    conn.execute("TRUNCATE tuition_fees, processing_log")

conn, ch = rabbit.connect()
ch.queue_purge(rabbit.QUEUE)
ch.queue_purge(rabbit.DLQ)
conn.close()
print("Đã xoá dữ liệu và làm trống queue.")
