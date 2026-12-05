# Dùng: python -m tools.send_batch sync 3      hoặc      python -m tools.send_batch async 5
import sys

import requests

mode = sys.argv[1]
n = int(sys.argv[2]) if len(sys.argv) > 2 else 1

for i in range(1, n + 1):
    data = {"student_id": f"SV{i:03d}", "semester": "2026-1",
            "amount": 4_000_000 + i * 100_000}
    r = requests.post(f"http://127.0.0.1:5001/{mode}/tuition", json=data)
    print(data["student_id"], r.status_code, r.json())
