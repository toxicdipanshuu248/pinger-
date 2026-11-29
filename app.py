import os
import time
import json
import threading
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

TARGET_URL = os.environ.get("TARGET_URL", "http://103.127.30.214:8080/ping").strip()
PING_INTERVAL = max(30, int(os.environ.get("PING_INTERVAL", "180") or "180"))
PORT = int(os.environ.get("PORT", "10000") or "10000")

stats = {
    "target": TARGET_URL,
    "interval_sec": PING_INTERVAL,
    "pings_sent": 0,
    "last_status": "starting",
    "last_ping_at": None,
}


def pinger_loop():
    while True:
        try:
            req = urllib.request.Request(TARGET_URL, headers={"User-Agent": "Render-KeepAlive/1.0"})
            with urllib.request.urlopen(req, timeout=15) as resp:
                stats["last_status"] = f"HTTP {resp.status}"
        except Exception as e:
            stats["last_status"] = f"ERR: {str(e)[:100]}"
        stats["pings_sent"] += 1
        stats["last_ping_at"] = time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime())
        time.sleep(PING_INTERVAL)


class Handler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        return

    def do_GET(self):
        body = json.dumps({"status": "ok", **stats}, indent=2).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


if __name__ == "__main__":
    threading.Thread(target=pinger_loop, daemon=True).start()
    print(f"Render Pinger running on port {PORT} -> pinging {TARGET_URL} every {PING_INTERVAL}s")
    ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()
