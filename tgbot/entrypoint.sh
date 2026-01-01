#!/usr/bin/env sh
set -e

python - <<'PY'
import os
import time
import urllib.request

base_url = os.environ["MANAGER_API_BASE_URL"]
base_path = os.environ.get("MANAGER_API_BASE_PATH", "")
url = f"{base_url}{base_path}/health"

for _ in range(60):
    try:
        urllib.request.urlopen(url, timeout=2)
        break
    except Exception:
        time.sleep(2)
else:
    raise SystemExit("Manager health check failed")
PY

exec python3 -m tgbot.main
