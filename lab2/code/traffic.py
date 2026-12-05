"""Test traffic for the live run, on 127.0.0.1 only.

serve   a small web server that answers every GET with a 10 kB page
run     four phases against it, written to a phases JSON file:
        normal        a user loading the page with browser-like requests
        flood         many connections that each send the shortest valid request
        normal_noopt  like normal, but without TCP options
        flood_noopt   like flood, but without TCP options
"""
import argparse
import json
import os
import random
import socket
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

# BSD/macOS socket option that turns off all TCP options (timestamps, window scaling, ...).
# The Windows 8.1 attackers in the dataset sent 20-byte TCP headers, macOS adds a 12-byte timestamp.
TCP_NOOPT = 0x08
HOST = "127.0.0.1"
PAGE = b"<html><body>" + b"x" * 9974 + b"</body></html>"

NORMAL_REQUEST = (
    "GET /index.html HTTP/1.0\r\nHost: 127.0.0.1\r\n"
    "User-Agent: Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 "
    "(KHTML, like Gecko) Version/18.0 Safari/605.1.15\r\n"
    "Accept: text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8\r\n"
    "Accept-Language: en-US,en;q=0.9\r\nConnection: close\r\n\r\n"
).encode()
FLOOD_REQUEST = b"GET / HTTP/1.0\r\n\r\n"


class Page(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.0"

    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.send_header("Content-Length", str(len(PAGE)))
        self.end_headers()
        self.wfile.write(PAGE)

    def log_message(self, *args):
        pass


def fetch(port, payload, no_options):
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    if no_options:
        s.setsockopt(socket.IPPROTO_TCP, TCP_NOOPT, 1)
    s.settimeout(5)
    try:
        s.connect((HOST, port))
        s.sendall(payload)
        while s.recv(65536):
            pass
    finally:
        s.close()


def normal(port, count, no_options):
    for _ in range(count):
        fetch(port, NORMAL_REQUEST, no_options)
        time.sleep(random.uniform(0.2, 1.0))
    return count


def flood(port, seconds, workers, pause, no_options):
    stop = time.time() + seconds
    counts = [0] * workers

    def worker(i):
        while time.time() < stop:
            fetch(port, FLOOD_REQUEST, no_options)
            counts[i] += 1
            time.sleep(pause)

    threads = [threading.Thread(target=worker, args=(i,)) for i in range(workers)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    return sum(counts)


def run(port, out, normal_count, flood_seconds, workers, pause):
    plan = [
        ("normal", "browser-like requests, normal macOS TCP stack",
         lambda: normal(port, normal_count, False)),
        ("flood", "shortest valid requests, normal macOS TCP stack",
         lambda: flood(port, flood_seconds, workers, pause, False)),
        ("normal_noopt", "browser-like requests, TCP options off",
         lambda: normal(port, normal_count, True)),
        ("flood_noopt", "shortest valid requests, TCP options off",
         lambda: flood(port, flood_seconds, workers, pause, True)),
    ]
    phases = []
    for name, description, action in plan:
        start = time.time()
        connections = action()
        phases.append({"name": name, "description": description, "start": start, "end": time.time(),
                       "connections": connections})
        print(f"{name:13s} {connections:6d} connections in {phases[-1]['end'] - start:5.1f} s", flush=True)
        time.sleep(12)
    with open(out, "w") as f:
        json.dump(phases, f, indent=2)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("serve")
    p.add_argument("--port", type=int, default=8080)
    p = sub.add_parser("run")
    p.add_argument("--port", type=int, default=8080)
    p.add_argument("--out", required=True)
    p.add_argument("--normal-count", type=int, default=30)
    p.add_argument("--flood-seconds", type=float, default=15)
    p.add_argument("--workers", type=int, default=2)
    p.add_argument("--pause", type=float, default=0.02, help="seconds each flood worker waits between connections")
    args = parser.parse_args()
    if args.cmd == "serve":
        server = ThreadingHTTPServer((HOST, args.port), Page)
        if os.geteuid() == 0 and "SUDO_UID" in os.environ:
            # root was only needed to bind a port below 1024
            os.setgroups([])
            os.setgid(int(os.environ["SUDO_GID"]))
            os.setuid(int(os.environ["SUDO_UID"]))
        server.serve_forever()
    else:
        run(args.port, args.out, args.normal_count, args.flood_seconds, args.workers, args.pause)


if __name__ == "__main__":
    main()
