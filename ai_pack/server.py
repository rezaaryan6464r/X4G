#!/usr/bin/env python3
"""
سرور AI Money Pack — فقط کتابخانه‌ی استاندارد پایتون.

اجرا:
    python3 ai_pack/server.py                 # http://0.0.0.0:8099
    PACK_PORT=9100 python3 ai_pack/server.py

مسیرها:
    GET  /                 داشبورد فارسی (RTL)
    GET  /api/health       وضعیت موتور مدل و حالت کلید
    GET  /api/services     کاتالوگ سرویس‌ها و قیمت‌ها
    POST /api/run          {service, text, context?, params?, key?}
    POST /api/quote        {items:[{service, qty}]}
    POST /api/keys         (ادمین) {credits, label, plan} → کلید جدید
    GET  /api/usage        (ادمین) خلاصه‌ی مصرف و درآمد
"""

from __future__ import annotations

import json
import os
import sys
import time
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import engine  # noqa: E402
import rag  # noqa: E402
import services  # noqa: E402
import store  # noqa: E402

PORT = int(os.environ.get("PACK_PORT") or os.environ.get("PORT") or "8099")
HOST = os.environ.get("PACK_HOST", "0.0.0.0")
WEB_DIR = HERE / "web"
MAX_BODY = 2 * 1024 * 1024  # ۲ مگابایت


def _rag_prompt(question: str, context: str) -> str:
    return (
        "به پرسش کاربر فقط بر اساس «متن مرجع» پاسخ بده. "
        "اگر پاسخ در متن نبود، صریح بگو در سند پیدا نشد. "
        "بعد از هر ادعا شماره‌ی منبع را در قلاب بنویس، مثل [منبع ۲].\n\n"
        f"متن مرجع:\n<<<\n{context}\n>>>\n\nپرسش: {question}"
    )


def run_service(service_id: str, text: str, context: str, params: dict) -> dict:
    svc = services.SERVICES.get(service_id)
    if not svc:
        raise KeyError(f"سرویس ناشناخته: {service_id}")
    if service_id != "rag" and not text.strip():
        raise ValueError("متن ورودی خالی است")

    started = time.time()
    hits: list[tuple[float, str]] = []

    if service_id == "rag":
        source = (context or text).strip()
        if not source:
            raise ValueError("برای این سرویس متن مرجع (context) لازم است")
        question = (params.get("question") or text).strip()
        if not question:
            raise ValueError("پرسش خالی است")
        chunks = rag.chunk_text(source)
        if not chunks:
            raise ValueError("متن مرجع قابل استفاده نبود")
        index = rag.build_index(chunks)
        hits = rag.search(index, question, k=4)

    try:
        if service_id == "rag":
            if not hits:
                raise engine.ModelUnavailable("هیچ تکه‌ی مرتبطی پیدا نشد")
            out, used = engine.generate(
                services.SYSTEM_FA,
                _rag_prompt(question, rag.context_block(hits)),
                0.2,
            )
        else:
            out, used = engine.generate(
                services.SYSTEM_FA,
                services.build_prompt(service_id, text, params),
                0.6,
            )
        mode = "model"
    except engine.ModelUnavailable as exc:
        builder = services.OFFLINE_BUILDERS.get(service_id)
        if service_id == "rag":
            out = rag.extractive_answer(params.get("question") or text, hits)
        elif builder:
            out = builder(text, params)
        else:
            raise
        used = "offline"
        mode = "offline"
        out = out  # متن آفلاین دست‌نخورده تحویل می‌شود
        note = f"موتور مدل در دسترس نبود ({exc}); خروجی با موتور آفلاین ساخته شد."
    else:
        note = ""

    result = {
        "ok": True,
        "service": service_id,
        "title": svc.title,
        "mode": mode,
        "engine": used,
        "text": out,
        "credits": svc.credits,
        "elapsed_ms": int((time.time() - started) * 1000),
    }
    if note:
        result["note"] = note
    if service_id == "rag":
        result["sources"] = [
            {"rank": i, "score": round(score, 4), "excerpt": chunk.replace("\n", " ")[:280]}
            for i, (score, chunk) in enumerate(hits, start=1)
        ]
    return result


class Handler(BaseHTTPRequestHandler):
    server_version = "AIMoneyPack/1.0"
    protocol_version = "HTTP/1.1"

    # ------------------------------------------------------------ کمکی‌ها
    def _send(self, code: int, payload: bytes, ctype: str = "application/json; charset=utf-8") -> None:
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, X-API-Key, X-Admin-Token")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(payload)

    def _json(self, code: int, obj: dict | list) -> None:
        self._send(code, json.dumps(obj, ensure_ascii=False).encode("utf-8"))

    def _body(self) -> dict:
        length = int(self.headers.get("Content-Length") or 0)
        if length > MAX_BODY:
            raise ValueError("بدنه‌ی درخواست بیش از ۲ مگابایت است")
        raw = self.rfile.read(length) if length else b"{}"
        try:
            data = json.loads(raw.decode("utf-8") or "{}")
        except json.JSONDecodeError as exc:
            raise ValueError("JSON نامعتبر") from exc
        if not isinstance(data, dict):
            raise ValueError("بدنه باید یک آبجکت JSON باشد")
        return data

    def log_message(self, fmt: str, *args) -> None:  # صدای لاگ کمتر
        sys.stderr.write(f"[ai_pack] {self.address_string()} {fmt % args}\n")

    # ------------------------------------------------------------- مسیرها
    def do_OPTIONS(self) -> None:  # noqa: N802
        self._send(204, b"")

    def do_GET(self) -> None:  # noqa: N802
        path = urlparse(self.path).path
        if path in ("/", "/index.html"):
            page = WEB_DIR / "index.html"
            if not page.exists():
                return self._json(500, {"ok": False, "error": "داشبورد پیدا نشد"})
            return self._send(200, page.read_bytes(), "text/html; charset=utf-8")
        if path == "/api/health":
            return self._json(200, {
                "ok": True,
                "engine": engine.status(),
                "require_key": store.REQUIRE_KEY,
                "admin_enabled": bool(store.ADMIN_TOKEN),
                "services": len(services.SERVICES),
            })
        if path == "/api/services":
            return self._json(200, {"ok": True, "services": services.catalog()})
        if path == "/api/usage":
            try:
                store.require_admin(self.headers.get("X-Admin-Token", ""))
            except PermissionError as exc:
                return self._json(403, {"ok": False, "error": str(exc)})
            return self._json(200, {"ok": True, **store.usage_summary()})
        if path == "/favicon.ico":
            return self._send(204, b"")
        return self._json(404, {"ok": False, "error": "مسیر پیدا نشد"})

    def do_POST(self) -> None:  # noqa: N802
        path = urlparse(self.path).path
        try:
            body = self._body()
        except ValueError as exc:
            return self._json(400, {"ok": False, "error": str(exc)})

        if path == "/api/run":
            return self._handle_run(body)
        if path == "/api/quote":
            items = body.get("items") or []
            if not isinstance(items, list):
                return self._json(400, {"ok": False, "error": "items باید لیست باشد"})
            return self._json(200, {"ok": True, "quote": services.quote(items)})
        if path == "/api/keys":
            try:
                store.require_admin(self.headers.get("X-Admin-Token", "") or body.get("admin_token", ""))
            except PermissionError as exc:
                return self._json(403, {"ok": False, "error": str(exc)})
            credits = max(1, min(100_000, int(body.get("credits", 50) or 50)))
            record = store.create_key(credits, body.get("label", ""), body.get("plan", "starter"))
            return self._json(200, {"ok": True, "key": record})
        if path == "/api/topup":
            try:
                store.require_admin(self.headers.get("X-Admin-Token", "") or body.get("admin_token", ""))
            except PermissionError as exc:
                return self._json(403, {"ok": False, "error": str(exc)})
            try:
                record = store.topup(body.get("key", ""), int(body.get("credits", 0)))
            except KeyError as exc:
                return self._json(404, {"ok": False, "error": str(exc)})
            return self._json(200, {"ok": True, "key": record})
        return self._json(404, {"ok": False, "error": "مسیر پیدا نشد"})

    def _handle_run(self, body: dict) -> None:
        service_id = str(body.get("service", "")).strip()
        if service_id not in services.SERVICES:
            return self._json(400, {"ok": False, "error": f"سرویس ناشناخته: {service_id or '—'}"})
        svc = services.SERVICES[service_id]
        key = str(body.get("key") or self.headers.get("X-API-Key") or "").strip()

        if store.REQUIRE_KEY or key:
            record = store.peek(key)
            if store.REQUIRE_KEY and not record:
                return self._json(401, {"ok": False, "error": "کلید API لازم است (X-API-Key)"})
            if record:
                if not record.get("active", True):
                    return self._json(403, {"ok": False, "error": "این کلید غیرفعال شده است"})
                if record["credits_left"] < svc.credits:
                    return self._json(402, {
                        "ok": False,
                        "error": f"کردیت کافی نیست (نیاز: {svc.credits}، موجود: {record['credits_left']})",
                    })

        try:
            result = run_service(
                service_id,
                str(body.get("text") or ""),
                str(body.get("context") or ""),
                body.get("params") or {},
            )
        except (KeyError, ValueError) as exc:
            return self._json(400, {"ok": False, "error": str(exc)})
        except Exception as exc:  # noqa: BLE001
            traceback.print_exc()
            return self._json(500, {"ok": False, "error": f"خطای داخلی: {type(exc).__name__}"})

        if key:
            try:
                billing = store.charge(key, svc.credits, service_id, {"mode": result["mode"]})
                result["billing"] = billing
            except (KeyError, PermissionError, ValueError) as exc:
                return self._json(402, {"ok": False, "error": str(exc)})
        else:
            result["billing"] = None
        return self._json(200, result)


def main() -> None:
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    engine_info = engine.status()
    print(f"🧰 AI Money Pack روی http://{HOST}:{PORT} بالا آمد")
    print(f"   موتور: {engine_info['provider_mode']} | ollama reachable: {engine_info['ollama_reachable']}")
    print(f"   کلید اجباری: {store.REQUIRE_KEY} | توکن ادمین: {'دارد' if store.ADMIN_TOKEN else 'ندارد'}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nخاموش شد.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
