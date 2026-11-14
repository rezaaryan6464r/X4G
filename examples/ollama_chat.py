#!/usr/bin/env python3
"""
نمونه‌ی تماس با Ollama از طریق OpenAI-Compatible API (بدون هیچ وابستگی بیرونی).

پیش‌نیاز:
    ollama serve            # یا اپ Ollama را باز کنید (پورت 11434)
    ollama pull qwen3:8b

اجرا:
    python3 examples/ollama_chat.py "سلام، خودت را معرفی کن"
    python3 examples/ollama_chat.py --model llama3.2 --stream "یک تابع فیبوناچی بنویس"
    python3 examples/ollama_chat.py --host http://192.168.1.20:11434 "سلام"

نکته: هیچ کلید API لازم نیست؛ SDKهای OpenAI فقط یک رشته‌ی غیرخالی می‌خواهند.
"""

from __future__ import annotations

import argparse
import json
import sys
import urllib.error
import urllib.request

DEFAULT_HOST = "http://localhost:11434"
DEFAULT_MODEL = "qwen3:8b"
SYSTEM_PROMPT = "تو یک دستیار فارسی‌زبان دقیق و کوتاه‌گو هستی."


def _post(url: str, payload: dict, timeout: float = 300.0):
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": "Bearer ollama",  # اختیاری، ولی بعضی کلاینت‌ها لازم دارند
        },
        method="POST",
    )
    return urllib.request.urlopen(req, timeout=timeout)


def chat(host: str, model: str, prompt: str, stream: bool, temperature: float) -> None:
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ],
        "temperature": temperature,
        "stream": stream,
    }

    try:
        resp = _post(f"{host.rstrip('/')}/v1/chat/completions", payload)
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", "replace")[:500]
        sys.exit(f"[!] خطای HTTP {exc.code} از Ollama: {body}")
    except urllib.error.URLError as exc:
        sys.exit(
            f"[!] اتصال به {host} برقرار نشد ({exc.reason}).\n"
            "    اول سرور را بالا بیاورید: ollama serve\n"
            "    و مطمئن شوید مدل دانلود شده است: ollama pull " + model
        )

    if not stream:
        data = json.loads(resp.read().decode("utf-8"))
        print(data["choices"][0]["message"]["content"])
        usage = data.get("usage") or {}
        if usage:
            print(
                f"\n[tokens] prompt={usage.get('prompt_tokens')} "
                f"completion={usage.get('completion_tokens')}",
                file=sys.stderr,
            )
        return

    # حالت استریم: هر خط یک قطعه‌ی SSE با پیشوند "data: "
    for raw in resp:
        line = raw.decode("utf-8").strip()
        if not line.startswith("data: "):
            continue
        chunk = line[len("data: "):]
        if chunk == "[DONE]":
            break
        try:
            delta = json.loads(chunk)["choices"][0]["delta"].get("content")
        except (json.JSONDecodeError, KeyError, IndexError):
            continue
        if delta:
            print(delta, end="", flush=True)
    print()


def main() -> None:
    parser = argparse.ArgumentParser(description="چت ساده با مدل‌های محلی Ollama")
    parser.add_argument("prompt", help="متن پرسش")
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--host", default=DEFAULT_HOST)
    parser.add_argument("--temperature", type=float, default=0.2)
    parser.add_argument("--stream", action="store_true", help="نمایش پاسخ به‌صورت تدریجی")
    args = parser.parse_args()
    chat(args.host, args.model, args.prompt, args.stream, args.temperature)


if __name__ == "__main__":
    main()
