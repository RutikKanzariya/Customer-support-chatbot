#!/usr/bin/env python3
"""Web server: the React chat page (web/dist) and the /ask API.

Usage: python app.py, then open http://127.0.0.1:8000
"""
import inspect
import json
import mimetypes
import os
import time
from collections import deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from bot import llm
from bot.engine import Bot

DIST = Path(__file__).resolve().parent / "web" / "dist"
# Read the built files once. Only these exact paths can ever be served.
FILES = {"/" + p.relative_to(DIST).as_posix(): p.read_bytes()
         for p in DIST.rglob("*") if p.is_file()}


def quick_ask(system, question):
    """A person is waiting, so retry less when the model client allows it."""
    options = {"retries": 2} if "retries" in inspect.signature(llm.ask).parameters else {}
    return llm.ask(system, question, **options)


BOT = Bot(ask=quick_ask)
LIMIT = 15  # questions per minute for the whole site, to protect the API quota
RECENT = deque()


def too_busy():
    now = time.monotonic()
    while RECENT and now - RECENT[0] > 60:
        RECENT.popleft()
    if len(RECENT) >= LIMIT:
        return True
    RECENT.append(now)
    return False


class Handler(BaseHTTPRequestHandler):
    def send(self, status, kind, body):
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def send_json(self, data):
        self.send(200, "application/json; charset=utf-8", json.dumps(data).encode())

    def do_GET(self):
        path = self.path.split("?")[0]
        if path == "/mode":
            return self.send(200, "text/plain; charset=utf-8", BOT.mode.encode())
        path = "/index.html" if path == "/" else path
        if path not in FILES:
            return self.send(404, "text/plain", b"not found")
        kind = "text/javascript" if path.endswith(".js") else mimetypes.guess_type(path)[0]
        self.send(200, kind or "application/octet-stream", FILES[path])

    def do_POST(self):
        # JSON only, so other websites cannot silently post here.
        if self.path != "/ask" or self.headers.get("Content-Type") != "application/json":
            return self.send(404, "text/plain", b"not found")
        try:
            size = min(int(self.headers.get("Content-Length", 0)), 4000)
            question = str(json.loads(self.rfile.read(size))["question"])[:500]
        except (ValueError, KeyError, TypeError):
            return self.send(400, "text/plain", b"bad request")
        if too_busy():
            return self.send_json({"answer": "The bot is busy. Please try again in a minute."})
        try:
            reply = BOT.answer(question)
        except Exception as error:  # never show internal errors to a customer
            print(f"answer failed: {type(error).__name__}: {error}", flush=True)
            return self.send_json(
                {"answer": "The help bot is unavailable. Please call 1800-200-4141."})
        self.send_json({
            "answer": reply["answer"],
            "status": reply["status"],
            "sources": [{"id": i, **BOT.articles[i]} for i in reply["article_ids"]],
        })


if __name__ == "__main__":
    # Hosting services provide PORT and need the server to accept outside traffic.
    port = os.environ.get("PORT")
    host = "0.0.0.0" if port else "127.0.0.1"
    port = int(port or 8000)
    print(f"Mode: {BOT.mode}\nListening on http://{host}:{port}", flush=True)
    ThreadingHTTPServer((host, port), Handler).serve_forever()
