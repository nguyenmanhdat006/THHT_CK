import json
import os

from common import rabbit
from common.config import CRASH_AFTER_COMMIT, now_utc
from finance.service import InvalidTuition, create_tuition, log_invalid


def on_message(ch, method, props, body):
    received_at = now_utc()                          # mốc tiếp nhận
    data = None
    try:
        data = json.loads(body)
        event = create_tuition(data, "ASYNC", received_at, method.redelivered)
    except (InvalidTuition, ValueError) as e:
        log_invalid(data, "ASYNC", str(e), method.redelivered)
        ch.basic_reject(method.delivery_tag, requeue=False)    # -> DLQ
        print(f"[INVALID -> DLQ] {e}")
        return

    print(f"[{event}] {data['request_id']} redelivered={method.redelivered}")

    if CRASH_AFTER_COMMIT and event == "PROCESSED":
        print("[CRASH] Đã commit nhưng chưa ack -> dừng")
        os._exit(1)

    ch.basic_ack(method.delivery_tag)                # ack SAU khi commit


def main():
    conn, ch = rabbit.connect()
    ch.basic_qos(prefetch_count=1)
    ch.basic_consume(rabbit.QUEUE, on_message)       # manual ack
    print("Finance consumer đang chờ message (Ctrl+C để dừng)")
    try:
        ch.start_consuming()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
