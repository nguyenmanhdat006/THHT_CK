import uuid

from common import db
from common.config import now_utc


class InvalidTuition(Exception):
    pass


def validate(data):
    if not isinstance(data, dict):
        raise InvalidTuition("dữ liệu phải là JSON object")
    if not is_uuid(data.get("request_id")):
        raise InvalidTuition("request_id không hợp lệ")
    if not data.get("student_id") or not data.get("semester"):
        raise InvalidTuition("thiếu student_id hoặc semester")
    if not isinstance(data.get("amount"), int) or data["amount"] <= 0:
        raise InvalidTuition("amount phải là số nguyên dương")


def create_tuition(data, mode, received_at, redelivered=None):
    """Ghi khoản học phí. Trùng request_id thì không ghi thêm.
    Trả về "PROCESSED" hoặc "DUPLICATE"."""
    validate(data)
    with db.connect("finance_db") as conn:      # một transaction
        row = conn.execute(
            """INSERT INTO tuition_fees (request_id, student_id, semester, amount,
                                         mode, sent_at, received_at, processed_at)
               VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
               ON CONFLICT (request_id) DO NOTHING
               RETURNING id""",
            (data["request_id"], data["student_id"], data["semester"],
             data["amount"], mode, data.get("sent_at"), received_at, now_utc()),
        ).fetchone()
        event = "PROCESSED" if row else "DUPLICATE"
        write_log(conn, data["request_id"], mode, event, redelivered)
    return event


def log_invalid(data, mode, detail, redelivered=None):
    request_id = data.get("request_id") if isinstance(data, dict) else None
    if not is_uuid(request_id):
        request_id = None
    with db.connect("finance_db") as conn:
        write_log(conn, request_id, mode, "INVALID", redelivered, detail)


def write_log(conn, request_id, mode, event, redelivered=None, detail=None):
    conn.execute(
        """INSERT INTO processing_log (request_id, mode, event, redelivered, detail)
           VALUES (%s, %s, %s, %s, %s)""",
        (request_id, mode, event, redelivered, detail))


def is_uuid(value):
    try:
        uuid.UUID(str(value))
        return True
    except ValueError:
        return False
