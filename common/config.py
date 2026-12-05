import os
from datetime import datetime, timezone

from dotenv import load_dotenv

load_dotenv()

RABBIT_HOST = os.getenv("RABBIT_HOST", "localhost")
RABBIT_USER = os.getenv("RABBIT_USER", "admin")
RABBIT_PASS = os.getenv("RABBIT_PASS", "admin123")

PG = {
    "host": os.getenv("PG_HOST", "localhost"),
    "port": int(os.getenv("PG_PORT", "5432")),
    "user": os.getenv("PG_USER", "app"),
    "password": os.getenv("PG_PASSWORD", "app123"),
}

FINANCE_API_URL = os.getenv("FINANCE_API_URL", "http://127.0.0.1:5002")
CRASH_AFTER_COMMIT = os.getenv("CRASH_AFTER_COMMIT") == "1"


def now_utc():
    return datetime.now(timezone.utc)
