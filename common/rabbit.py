import pika

from common.config import RABBIT_HOST, RABBIT_PASS, RABBIT_USER

EXCHANGE = "academic"
ROUTING_KEY = "tuition.create"
QUEUE = "finance.tuition"
DLX = "dlx"
DLQ = "finance.tuition.dlq"


def connect():
    params = pika.ConnectionParameters(
        host=RABBIT_HOST,
        credentials=pika.PlainCredentials(RABBIT_USER, RABBIT_PASS))
    conn = pika.BlockingConnection(params)
    ch = conn.channel()
    declare_topology(ch)
    return conn, ch


def declare_topology(ch):
    ch.exchange_declare(DLX, "direct", durable=True)
    ch.queue_declare(DLQ, durable=True)
    ch.queue_bind(DLQ, DLX, ROUTING_KEY)

    ch.exchange_declare(EXCHANGE, "direct", durable=True)
    ch.queue_declare(QUEUE, durable=True,
                     arguments={"x-dead-letter-exchange": DLX})
    ch.queue_bind(QUEUE, EXCHANGE, ROUTING_KEY)


def publish(body, message_id):
    """Gửi message bền và chờ broker xác nhận (publisher confirm)."""
    conn, ch = connect()
    try:
        ch.confirm_delivery()
        props = pika.BasicProperties(delivery_mode=2,   # persistent
                                     message_id=message_id,
                                     content_type="application/json")
        ch.basic_publish(EXCHANGE, ROUTING_KEY, body, props, mandatory=True)
    finally:
        conn.close()
