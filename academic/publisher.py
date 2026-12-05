"""Publisher của Academic: một kết nối RabbitMQ dùng lâu dài, có publisher confirm.

- Dùng chung một connection cho mọi request (tránh mở/đóng liên tục),
  khoá bằng Lock vì Flask xử lý request trên nhiều luồng.
- heartbeat=0: kết nối nhàn rỗi giữa các request không bị broker cắt.
- Nếu kết nối hỏng (ví dụ broker vừa khởi động lại) -> mở lại và thử MỘT lần nữa.
  Lần thử lại có thể gây gửi trùng -> phía Finance đã chống trùng bằng request_id.
"""
import threading

import pika

from common import rabbit


class PublishError(Exception):
    pass


class Publisher:
    def __init__(self):
        self._lock = threading.Lock()
        self._conn = None
        self._ch = None

    def _open(self):
        self._conn, self._ch = rabbit.connect(heartbeat=0)
        rabbit.declare_topology(self._ch)
        self._ch.confirm_delivery()            # bật publisher confirms

    def _close(self):
        try:
            if self._conn and self._conn.is_open:
                self._conn.close()
        except Exception:
            pass
        self._conn = self._ch = None

    def publish(self, body, properties):
        """Gửi và CHỜ broker xác nhận. Lỗi -> PublishError."""
        with self._lock:
            for attempt in (1, 2):
                try:
                    if self._ch is None or self._ch.is_closed:
                        self._open()
                    self._ch.basic_publish(exchange=rabbit.EXCHANGE,
                                           routing_key=rabbit.ROUTING_KEY,
                                           body=body, properties=properties,
                                           mandatory=True)
                    return
                except pika.exceptions.UnroutableError:
                    raise PublishError("không có queue nào nhận message")
                except pika.exceptions.NackError:
                    raise PublishError("broker từ chối message (nack)")
                except pika.exceptions.AMQPError as e:
                    self._close()
                    if attempt == 2:
                        raise PublishError(f"không kết nối được RabbitMQ: {e!r}")


publisher = Publisher()
