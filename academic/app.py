import json
import uuid

import requests
from flask import Flask, request

from common import db, rabbit
from common.config import FINANCE_API_URL, now_utc

app = Flask(__name__)


def create_request(mode):
    """Đọc body, sinh request_id, ghi mốc gửi vào academic_db."""
    data = request.get_json(silent=True) or {}
    if not all(k in data for k in ("student_id", "semester", "amount")):
        return None
    data["request_id"] = str(uuid.uuid4())
    data["sent_at"] = now_utc().isoformat()          # mốc gửi
    status = "SENDING" if mode == "SYNC" else "PUBLISHING"
    with db.connect("academic_db") as conn:
        conn.execute(
            """INSERT INTO tuition_requests
                   (request_id, mode, student_id, semester, amount, status, sent_at)
               VALUES (%s, %s, %s, %s, %s, %s, %s)""",
            (data["request_id"], mode, data["student_id"], data["semester"],
             data["amount"], status, data["sent_at"]))
    return data


def update_status(request_id, status, http_status=None, error=None):
    with db.connect("academic_db") as conn:
        conn.execute(
            """UPDATE tuition_requests
               SET status = %s, http_status = %s, error = %s, responded_at = %s
               WHERE request_id = %s""",
            (status, http_status, error, now_utc(), request_id))
    print(f"{request_id} -> {status}")


@app.post("/sync/tuition")
def sync_tuition():
    data = create_request("SYNC")
    if data is None:
        return {"error": "cần student_id, semester, amount"}, 400
    rid = data["request_id"]

    try:
        resp = requests.post(f"{FINANCE_API_URL}/api/tuition",
                             json=data, timeout=3)
    except requests.Timeout:
        update_status(rid, "TIMEOUT")
        return {"request_id": rid, "status": "TIMEOUT"}, 504
    except requests.ConnectionError:
        update_status(rid, "UNAVAILABLE")
        return {"request_id": rid, "status": "UNAVAILABLE"}, 503

    status = {200: "SUCCESS", 201: "SUCCESS", 400: "REJECTED"}.get(
        resp.status_code, "FAILED")
    update_status(rid, status, resp.status_code)
    return {"request_id": rid, "status": status}, resp.status_code


@app.post("/async/tuition")
def async_tuition():
    data = create_request("ASYNC")
    if data is None:
        return {"error": "cần student_id, semester, amount"}, 400
    rid = data["request_id"]

    try:
        rabbit.publish(json.dumps(data), rid)        # chờ broker xác nhận
    except Exception as e:
        update_status(rid, "PUBLISH_FAILED", error=str(e))
        return {"request_id": rid, "status": "PUBLISH_FAILED"}, 503

    update_status(rid, "QUEUED")
    return {"request_id": rid, "status": "QUEUED"}, 202   # đã nhận, chưa xử lý


@app.get("/requests/<request_id>")
def get_request(request_id):
    with db.connect("academic_db") as conn:
        row = conn.execute("SELECT * FROM tuition_requests WHERE request_id = %s",
                           (request_id,)).fetchone()
    return (row, 200) if row else ({"error": "không tìm thấy"}, 404)


if __name__ == "__main__":
    app.run(port=5001)
