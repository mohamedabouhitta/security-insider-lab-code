"""Lab 4, Task 3: web interface for the real-time cycle of Task 2.

The page (index.html) lets the user choose an interface and a time span and start a capture.
The server then runs one cycle (capture, flowmeter, classifier, XDP filter) and returns the flows.
"""
import json
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, "/lab4/task2")
from classify import classify, load_model  # noqa: E402
from realtime import block, capture, flowmeter  # noqa: E402

HERE = Path(__file__).resolve().parent
WORK = Path("/tmp/ui")
BUNDLE = load_model()
BLOCKED = set()
BUSY = threading.Lock()
PORT = 8080


def interfaces():
    out = subprocess.run(["ip", "-o", "link", "show"], capture_output=True, text=True).stdout
    names = [line.split(":")[1].strip().split("@")[0] for line in out.splitlines()]
    return [n for n in names if n != "lo"]


def run_cycle(iface, seconds):
    """One cycle: capture -> flowmeter -> classifier -> XDP filter."""
    (WORK / "pcap").mkdir(parents=True, exist_ok=True)
    (WORK / "flows").mkdir(parents=True, exist_ok=True)
    pcap = WORK / "pcap" / f"ui{int(time.time())}.pcap"
    capture(pcap, seconds, iface)
    flows = classify(flowmeter(pcap, WORK / "flows"), BUNDLE)
    rows = []
    for f in flows.itertuples():
        action = "-"
        if f.verdict == "attack" and f.src not in BLOCKED:
            block(f.src)
            BLOCKED.add(f.src)
            action = "blocked"
        rows.append({"src": f.src, "sport": int(f.sport), "dst": f.dst, "dport": int(f.dport), "time": f.time,
                     "result": "Malicious" if f.verdict == "attack" else "Normal", "action": action})
    return rows


class Handler(BaseHTTPRequestHandler):
    def send(self, code, body, ctype="application/json"):
        data = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            self.send(200, (HERE / "index.html").read_bytes(), "text/html; charset=utf-8")
        elif self.path == "/api/interfaces":
            self.send(200, interfaces())
        else:
            self.send(404, {"error": "not found"})

    def do_POST(self):
        if self.path != "/api/capture":
            return self.send(404, {"error": "not found"})
        try:
            req = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
            iface, seconds = str(req["iface"]), int(req["seconds"])
        except (KeyError, ValueError, TypeError):
            return self.send(400, {"error": "iface and seconds are needed"})
        if iface not in interfaces():
            return self.send(400, {"error": "unknown interface"})
        if not 1 <= seconds <= 60:
            return self.send(400, {"error": "timespan must be between 1 and 60 seconds"})
        if not BUSY.acquire(blocking=False):
            return self.send(409, {"error": "a capture is already running"})
        try:
            rows = run_cycle(iface, seconds)
        finally:
            BUSY.release()
        self.send(200, {"flows": rows, "blocked": sorted(BLOCKED)})

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    print(f"interface on http://localhost:{PORT}", flush=True)
    ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()
