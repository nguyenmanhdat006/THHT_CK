from flask import Flask, request

from common.config import now_utc
from finance.service import InvalidTuition, create_tuition, log_invalid

app = Flask(__name__)


@app.post("/api/tuition")
def api_tuition():
    received_at = now_utc()                          # mốc tiếp nhận
    data = request.get_json(silent=True)
    try:
        event = create_tuition(data, "SYNC", received_at)
    except InvalidTuition as e:
        log_invalid(data, "SYNC", str(e))
        print(f"[INVALID] {e}")
        return {"error": str(e)}, 400

    print(f"[{event}] {data['request_id']}")
    code = 201 if event == "PROCESSED" else 200
    return {"request_id": data["request_id"], "status": event}, code


if __name__ == "__main__":
    app.run(port=5002)
