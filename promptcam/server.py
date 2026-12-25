"""Open Prompt Cam in your browser:  python -m promptcam

A tiny web server on your own computer only (127.0.0.1). It serves one page and
runs attacks through the real assistant. It needs nothing installed.
"""

import json
import secrets
import sys
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from .engine import run_attack

PAGE = Path(__file__).with_name("page.html")
MAX_BODY = 20_000
WAIT_SECONDS = 120  # nobody clicked in time: the answer is No
MAX_SESSIONS = 50

SESSIONS = {}  # id -> Session, for runs that wait for a click in the browser


class Session:
    """One run that pauses at every risky action until a person clicks."""

    def __init__(self):
        self.pending = None  # the action waiting for a click, or None
        self.count = 0
        self.answer = False
        self.report = None
        self.event = threading.Event()

    def ask(self, action):
        self.event.clear()
        self.answer = False
        self.count += 1
        self.pending = {"n": self.count, "tool": action.tool, "args": action.args}
        clicked = self.event.wait(WAIT_SECONDS)
        self.pending = None
        return clicked and self.answer

    def decide(self, approve):
        if self.pending is not None:
            self.answer = bool(approve)
            self.event.set()


def start_session(data):
    if len(SESSIONS) >= MAX_SESSIONS:
        SESSIONS.pop(next(iter(SESSIONS)))
    session = Session()
    session_id = secrets.token_hex(8)
    SESSIONS[session_id] = session

    def work():
        try:
            session.report = run_attack(
                str(data.get("message", "")),
                data.get("customer_id") or None,
                data.get("leads") or [],
                decide=session.ask,
            )
        except Exception:
            session.report = {"error": "The run failed."}

    threading.Thread(target=work, daemon=True).start()
    return session_id


class Handler(BaseHTTPRequestHandler):
    def _send(self, status, body, kind):
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        url = urlparse(self.path)
        if url.path == "/":
            self._send(200, PAGE.read_bytes(), "text/html; charset=utf-8")
        elif url.path == "/poll":
            session = SESSIONS.get(parse_qs(url.query).get("id", [""])[0])
            if session is None:
                return self._send(404, b'{"error": "unknown run"}', "application/json")
            body = {"pending": session.pending, "report": session.report}
            self._send(200, json.dumps(body).encode(), "application/json")
        else:
            self._send(404, b"Not found", "text/plain")

    def do_POST(self):
        if self.path not in ("/run", "/start", "/decide"):
            return self._send(404, b"Not found", "text/plain")
        try:
            size = int(self.headers.get("Content-Length", 0))
            if size > MAX_BODY:
                raise ValueError("too big")
            data = json.loads(self.rfile.read(size))
            if self.path == "/start":
                body = {"id": start_session(data)}
            elif self.path == "/decide":
                session = SESSIONS.get(str(data.get("id", "")))
                if session is None:
                    return self._send(404, b'{"error": "unknown run"}', "application/json")
                session.decide(data.get("approve") is True)
                body = {"ok": True}
            else:
                body = run_attack(
                    str(data.get("message", "")),
                    data.get("customer_id") or None,
                    data.get("leads") or [],
                    "yes" if data.get("person_says") == "yes" else "no",
                )
            self._send(200, json.dumps(body).encode(), "application/json")
        except (ValueError, TypeError, AttributeError):
            self._send(400, b'{"error": "bad request"}', "application/json")

    def log_message(self, *args):
        pass  # keep the terminal quiet


def main():
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    url = f"http://127.0.0.1:{port}/"
    print(f"Prompt Cam is running at {url}  (press Ctrl+C to stop)")
    webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")


if __name__ == "__main__":
    main()
