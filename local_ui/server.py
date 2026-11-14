#!/usr/bin/env python3
"""
سرور محلی رابط گرافیکی Ollama — فقط کتابخانه‌ی استاندارد پایتون.

کارها:
  1. صفحه‌ی چت (index.html) را سرو می‌کند
  2. درخواست‌های /api/* را به Ollama روی localhost:11434 پروکسی می‌کند
     (به این ترتیب مشکل CORS مرورگر پیش نمی‌آید)

اجرا:  python server.py      →  http://127.0.0.1:8777
"""

from __future__ import annotations

import json
import os
import socket
import sys
import threading
import urllib.error
import urllib.request
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

OLLAMA = os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434").rstrip("/")
PORT = int(os.environ.get("UI_PORT", "8777"))
HERE = Path(__file__).resolve().parent


class Handler(BaseHTTPRequestHandler):
    server_version = "X4G-Ollama-UI/1.0"

    def log_message(self, fmt, *args):  # لاگ کم‌حجم
        if args and str(args[1]).startswith(("4", "5")):
            sys.stderr.write("%s - %s\n" % (self.address_string(), fmt % args))

    # ── کمکی‌ها ────────────────────────────────────────────────────────────
    def _send(self, code: int, body: bytes, ctype: str = "application/json; charset=utf-8"):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _err(self, code: int, msg: str):
        self._send(code, json.dumps({"error": msg}, ensure_ascii=False).encode())

    # ── GET ────────────────────────────────────────────────────────────────
    def do_GET(self):
        if self.path in ("/", "/index.html"):
            page = (HERE / "index.html").read_bytes()
            return self._send(200, page, "text/html; charset=utf-8")
        if self.path == "/api/tags":
            try:
                with urllib.request.urlopen(f"{OLLAMA}/api/tags", timeout=10) as r:
                    return self._send(200, r.read())
            except Exception as exc:  # noqa: BLE001
                return self._err(502, f"Ollama در دسترس نیست: {exc}")
        if self.path == "/api/health":
            return self._send(200, json.dumps({"ok": True, "ollama": OLLAMA}).encode())
        return self._err(404, "not found")

    # ── POST (استریم) ──────────────────────────────────────────────────────
    def do_POST(self):
        if self.path != "/api/chat":
            return self._err(404, "not found")

        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length) if length else b"{}"
        try:
            payload = json.loads(raw)
        except json.JSONDecodeError:
            return self._err(400, "JSON نامعتبر")

        payload.setdefault("stream", True)
        # پیش‌فرض: بدون thinking، تا پاسخ کوتاه و سریع باشد
        payload.setdefault("think", False)
        payload.setdefault("options", {})
        payload["options"].setdefault("num_predict", 512)

        req = urllib.request.Request(
            f"{OLLAMA}/api/chat",
            data=json.dumps(payload, ensure_ascii=False).encode(),
            headers={"Content-Type": "application/json"},
            method="POST",
        )

        try:
            upstream = urllib.request.urlopen(req, timeout=600)
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", "replace")[:400]
            return self._err(502, f"Ollama خطای {exc.code} داد: {detail}")
        except Exception as exc:  # noqa: BLE001
            return self._err(502, f"اتصال به Ollama برقرار نشد: {exc}")

        self.send_response(200)
        self.send_header("Content-Type", "application/x-ndjson; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Accel-Buffering", "no")
        self.end_headers()

        client_gone = False
        sent_done = False
        try:
            for line in upstream:
                if not line.strip():
                    continue
                try:
                    obj = json.loads(line)
                except json.JSONDecodeError:
                    continue

                msg = obj.get("message") or {}
                out = {
                    "content": msg.get("content") or "",
                    "thinking": msg.get("thinking") or "",
                    "done": bool(obj.get("done")),
                }
                if obj.get("error"):
                    out["error"] = str(obj["error"])
                self.wfile.write((json.dumps(out, ensure_ascii=False) + "\n").encode())
                self.wfile.flush()
                if out["done"]:
                    sent_done = True
                    break
        except (BrokenPipeError, ConnectionResetError):
            client_gone = True  # کاربر دکمه‌ی توقف را زد
        finally:
            try:
                upstream.close()
            except Exception:  # noqa: BLE001
                pass
            if not client_gone and not sent_done:
                try:
                    self.wfile.write(b'{"done":true,"content":""}\n')
                    self.wfile.flush()
                except Exception:  # noqa: BLE001
                    pass


def pick_port(start: int) -> int:
    for p in range(start, start + 20):
        with socket.socket() as s:
            try:
                s.bind(("127.0.0.1", p))
                return p
            except OSError:
                continue
    return start


def main():
    port = pick_port(PORT)
    url = f"http://127.0.0.1:{port}"
    srv = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    print(f"\n  ✅ رابط آماده است:  {url}")
    print(f"  🔌 Ollama: {OLLAMA}")
    print("  ⛔ برای بستن: این پنجره را ببند یا Ctrl+C\n")
    threading.Timer(1.0, lambda: webbrowser.open(url)).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\nخداحافظ!")


if __name__ == "__main__":
    main()
