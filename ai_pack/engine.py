#!/usr/bin/env python3
"""
موتور مدل — بدون هیچ وابستگی بیرونی (فقط کتابخانه‌ی استاندارد پایتون).

سه حالت دارد و به‌صورت خودکار انتخاب می‌شود:

  1. ollama    → مدل محلی روی سیستم خودت (پیش‌فرض: qwen3:8b روی localhost:11434)
  2. openai    → هر سروری که API سازگار با OpenAI دارد (OpenRouter، Groq، vLLM، LM Studio…)
  3. offline   → بدون مدل هم کار می‌کند: خروجی ساختاریافته‌ی قالبی تولید می‌کند
                 (برای دمو، تست، و وقتی اینترنت/مدل قطع است)

متغیرهای محیطی:
  AI_PROVIDER      auto | ollama | openai | offline      (پیش‌فرض auto)
  OLLAMA_URL       پیش‌فرض http://127.0.0.1:11434
  OLLAMA_MODEL     پیش‌فرض qwen3:8b
  OPENAI_BASE_URL  پیش‌فرض https://openrouter.ai/api/v1
  OPENAI_API_KEY   کلید سرویس سازگار با OpenAI
  OPENAI_MODEL     پیش‌فرض qwen/qwen3-8b
  AI_TIMEOUT       ثانیه (پیش‌فرض ۱۲۰)
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request

PROVIDER = os.environ.get("AI_PROVIDER", "auto").strip().lower()
OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434").rstrip("/")
OLLAMA_MODEL = os.environ.get("OLLAMA_MODEL", "qwen3:8b")
OPENAI_BASE_URL = os.environ.get("OPENAI_BASE_URL", "https://openrouter.ai/api/v1").rstrip("/")
OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY", "").strip()
OPENAI_MODEL = os.environ.get("OPENAI_MODEL", "qwen/qwen3-8b")
TIMEOUT = float(os.environ.get("AI_TIMEOUT", "120"))


class ModelUnavailable(RuntimeError):
    """وقتی هیچ مدلی پاسخ نمی‌دهد تا فراخوان به موتور آفلاین برگردد."""


def _post_json(url: str, payload: dict, headers: dict | None = None) -> dict:
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=body,
        headers={"Content-Type": "application/json", **(headers or {})},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _ask_ollama(system: str, user: str, temperature: float) -> str:
    data = _post_json(
        f"{OLLAMA_URL}/api/chat",
        {
            "model": OLLAMA_MODEL,
            "stream": False,
            "options": {"temperature": temperature},
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
        },
    )
    return (data.get("message") or {}).get("content", "").strip()


def _ask_openai(system: str, user: str, temperature: float) -> str:
    if not OPENAI_API_KEY:
        raise ModelUnavailable("OPENAI_API_KEY تنظیم نشده است")
    data = _post_json(
        f"{OPENAI_BASE_URL}/chat/completions",
        {
            "model": OPENAI_MODEL,
            "temperature": temperature,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
        },
        {"Authorization": f"Bearer {OPENAI_API_KEY}"},
    )
    choices = data.get("choices") or [{}]
    return ((choices[0].get("message") or {}).get("content") or "").strip()


def generate(system: str, user: str, temperature: float = 0.6) -> tuple[str, str]:
    """متن مدل را برمی‌گرداند و (متن، نام پرووایدر) می‌دهد. اگر مدل نبود، خطا می‌دهد."""
    order: list[str] = []
    if PROVIDER in ("ollama", "auto"):
        order.append("ollama")
    if PROVIDER in ("openai", "auto") and OPENAI_API_KEY:
        order.append("openai")
    if PROVIDER in ("ollama", "openai") and PROVIDER not in order:
        order.append(PROVIDER)

    errors: list[str] = []
    for provider in order:
        try:
            if provider == "ollama":
                text = _ask_ollama(system, user, temperature)
                used = f"ollama:{OLLAMA_MODEL}"
            else:
                text = _ask_openai(system, user, temperature)
                used = f"openai:{OPENAI_MODEL}"
            if text:
                return text, used
            errors.append(f"{provider}: پاسخ خالی")
        except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, OSError, ValueError) as exc:
            errors.append(f"{provider}: {type(exc).__name__} {exc}")
        except ModelUnavailable as exc:
            errors.append(f"{provider}: {exc}")

    raise ModelUnavailable(" | ".join(errors) or "هیچ مدلی در دسترس نیست")


def status() -> dict:
    """وضعیت موتور برای /api/health — بدون این‌که منتظر مدل بماند."""
    info = {
        "provider_mode": PROVIDER,
        "ollama_url": OLLAMA_URL,
        "ollama_model": OLLAMA_MODEL,
        "openai_base_url": OPENAI_BASE_URL if OPENAI_API_KEY else None,
        "openai_model": OPENAI_MODEL if OPENAI_API_KEY else None,
        "offline_fallback": True,
    }
    try:
        with urllib.request.urlopen(f"{OLLAMA_URL}/api/tags", timeout=2) as resp:
            names = [m.get("name", "") for m in json.loads(resp.read()).get("models", [])]
        info["ollama_reachable"] = True
        info["ollama_models"] = names[:12]
    except Exception:  # noqa: BLE001 - هر خطایی یعنی «در دسترس نیست»
        info["ollama_reachable"] = False
    return info
