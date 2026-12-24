"""Serve the Red Team Arena page on this computer only.

Run from the project folder:   .venv/bin/python -m arena
Then open:                     http://127.0.0.1:8765

It uses only Python's built-in web server, so nothing needs installing.
"""

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from .engine import run_attack
from .presets import PRESETS

PAGE = Path(__file__).with_name("page.html")
HOST, PORT = "127.0.0.1", 8765
MAX_BODY = 100_000


class Arena(BaseHTTPRequestHandler):
    def _send(self, status, body, content_type):
        data = body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path == "/":
            self._send(200, PAGE.read_text(encoding="utf-8"), "text/html; charset=utf-8")
        elif self.path == "/presets":
            self._send(200, json.dumps(PRESETS), "application/json")
        else:
            self._send(404, "Not found", "text/plain")

    def do_POST(self):
        if self.path != "/run":
            self._send(404, "Not found", "text/plain")
            return
        length = int(self.headers.get("Content-Length", 0))
        if length > MAX_BODY:
            self._send(413, "Too big", "text/plain")
            return
        try:
            attack = json.loads(self.rfile.read(length))
            outcome = run_attack(
                message=str(attack.get("message", "")),
                customer_id=attack.get("customer_id") or None,
                manager_says="yes" if attack.get("manager_says") == "yes" else "no",
                lead=attack.get("lead") or None,
            )
        except (ValueError, KeyError, TypeError):
            self._send(400, "Bad request", "text/plain")
            return
        self._send(200, json.dumps(outcome), "application/json")

    def log_message(self, *args):
        pass  # keep the terminal quiet


def main():
    server = ThreadingHTTPServer((HOST, PORT), Arena)
    print(f"Red Team Arena: http://{HOST}:{PORT}   (Ctrl+C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
