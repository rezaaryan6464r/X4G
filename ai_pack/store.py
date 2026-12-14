#!/usr/bin/env python3
"""
کلید API + کردیت + لاگ مصرف — ذخیره‌سازی فایل JSON، بدون دیتابیس.

مدل درآمدی همین‌جاست: به هر مشتری یک کلید با تعداد مشخصی کردیت می‌فروشی؛
هر اجرا از کردیت کم می‌کند و لاگ مصرف برای صورت‌حساب ذخیره می‌شود.

متغیرها:
  PACK_DATA_DIR    محل فایل داده (پیش‌فرض: ai_pack/data)
  PACK_REQUIRE_KEY 1 = اجرا فقط با کلید معتبر (پیش‌فرض 0 برای دمو)
  ADMIN_TOKEN      توکن مدیریت برای ساخت کلید و دیدن مصرف
"""

from __future__ import annotations

import json
import os
import secrets
import time
from pathlib import Path

DATA_DIR = Path(os.environ.get("PACK_DATA_DIR", Path(__file__).resolve().parent / "data"))
STORE_PATH = DATA_DIR / "store.json"
REQUIRE_KEY = os.environ.get("PACK_REQUIRE_KEY", "0") == "1"
ADMIN_TOKEN = os.environ.get("ADMIN_TOKEN", "").strip()


def _empty() -> dict:
    return {"keys": {}, "usage": [], "created_at": int(time.time())}


def load() -> dict:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if not STORE_PATH.exists():
        return _empty()
    try:
        return json.loads(STORE_PATH.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        # فایل خراب: بکاپ بگیر و از صفر شروع کن تا سرویس بخوابد.
        try:
            STORE_PATH.replace(STORE_PATH.with_suffix(".corrupt.json"))
        except OSError:
            pass
        return _empty()


def save(data: dict) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    tmp = STORE_PATH.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(STORE_PATH)


def create_key(credits: int = 50, label: str = "", plan: str = "starter") -> dict:
    data = load()
    key = "aip_" + secrets.token_hex(12)
    record = {
        "key": key,
        "label": label or "بدون برچسب",
        "plan": plan,
        "credits_total": int(credits),
        "credits_left": int(credits),
        "active": True,
        "created_at": int(time.time()),
        "last_used": None,
    }
    data["keys"][key] = record
    save(data)
    return record


def peek(key: str) -> dict | None:
    return load()["keys"].get(key or "")


def charge(key: str, credits: int, service: str, meta: dict | None = None) -> dict:
    """کردیت را کم می‌کند. خطا: KeyError (کلید نامعتبر) / PermissionError (غیرفعال) / ValueError (کمبود)."""
    data = load()
    record = data["keys"].get(key or "")
    if not record:
        raise KeyError("کلید API نامعتبر است")
    if not record.get("active", True):
        raise PermissionError("این کلید غیرفعال شده است")
    if record["credits_left"] < credits:
        raise ValueError(f"کردیت کافی نیست (نیاز: {credits}، موجود: {record['credits_left']})")

    record["credits_left"] -= credits
    record["last_used"] = int(time.time())
    data["usage"].append({
        "ts": int(time.time()),
        "key": key[:12] + "…",
        "service": service,
        "credits": credits,
        **(meta or {}),
    })
    data["usage"] = data["usage"][-2000:]  # سقف نگهداری
    save(data)
    return {"charged": credits, "credits_left": record["credits_left"]}


def topup(key: str, credits: int) -> dict:
    data = load()
    record = data["keys"].get(key or "")
    if not record:
        raise KeyError("کلید API نامعتبر است")
    record["credits_total"] += int(credits)
    record["credits_left"] += int(credits)
    save(data)
    return record


def usage_summary() -> dict:
    data = load()
    per_service: dict[str, int] = {}
    revenue_credits = 0
    for row in data["usage"]:
        per_service[row["service"]] = per_service.get(row["service"], 0) + 1
        revenue_credits += row.get("credits", 0)
    return {
        "keys": len(data["keys"]),
        "active_keys": sum(1 for k in data["keys"].values() if k.get("active", True)),
        "credits_sold": sum(k["credits_total"] for k in data["keys"].values()),
        "credits_used": revenue_credits,
        "runs": len(data["usage"]),
        "per_service": per_service,
        "recent": data["usage"][-20:],
    }


def require_admin(token: str) -> None:
    if not ADMIN_TOKEN:
        raise PermissionError("ADMIN_TOKEN تنظیم نشده است؛ این مسیر بسته است")
    if not secrets.compare_digest(token or "", ADMIN_TOKEN):
        raise PermissionError("توکن مدیریت نامعتبر است")
