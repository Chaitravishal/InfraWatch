import psutil
import time
import json
import platform
import urllib.request
from datetime import datetime, timezone

while True:
    metrics = {
        "hostname": platform.node(),
        "cpu_usage": psutil.cpu_percent(interval=1),
        "memory_usage": psutil.virtual_memory().percent,
        "disk_usage": psutil.disk_usage("/").percent,
        "uptime_seconds": int(time.time() - psutil.boot_time()),
        "process_count": len(psutil.pids()),
        "timestamp": datetime.now(timezone.utc).isoformat()
    }

    data = json.dumps(metrics).encode("utf-8")

    request = urllib.request.Request(
        "http://127.0.0.1:8000/metrics",
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST"
    )

    try:
        with urllib.request.urlopen(request) as response:
            print("Metrics sent:", response.status)
    except Exception as error:
        print("Error:", error)

    time.sleep(5)
