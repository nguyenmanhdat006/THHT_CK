from common import db, rabbit

for name in ("academic_db", "finance_db"):
    with db.connect(name) as conn:
        conn.execute("SELECT 1")
    print(f"[OK] PostgreSQL {name}")

conn, ch = rabbit.connect()
conn.close()
print("[OK] RabbitMQ")
