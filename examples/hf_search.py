#!/usr/bin/env python3
"""
جست‌وجو در Hugging Face Hub بدون نیاز به کلید API (فقط REST عمومی).

اجرا:
    python3 examples/hf_search.py "persian text generation"
    python3 examples/hf_search.py --task text-generation --limit 5 "qwen"
    python3 examples/hf_search.py --datasets "persian"

اگر huggingface_hub نصب باشد از HfApi استفاده می‌کند، در غیر این صورت
همان درخواست را با urllib به https://huggingface.co/api/models می‌فرستد.
"""

from __future__ import annotations

import argparse
import json
import sys
import urllib.parse
import urllib.request

API_ROOT = "https://huggingface.co/api"


def _get_json(url: str, timeout: float = 30.0):
    req = urllib.request.Request(url, headers={"User-Agent": "x4g-hf-search/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def search(kind: str, query: str, task: str | None, limit: int) -> list[dict]:
    params = {"search": query, "limit": str(limit), "sort": "downloads", "direction": "-1"}
    if task and kind == "models":
        params["filter"] = task
    url = f"{API_ROOT}/{kind}?{urllib.parse.urlencode(params)}"
    return _get_json(url)


def main() -> None:
    parser = argparse.ArgumentParser(description="جست‌وجوی مدل/دیتاست در Hugging Face")
    parser.add_argument("query")
    parser.add_argument("--task", default=None, help="مثل text-generation یا automatic-speech-recognition")
    parser.add_argument("--datasets", action="store_true", help="جست‌وجو در دیتاست‌ها به‌جای مدل‌ها")
    parser.add_argument("--limit", type=int, default=5)
    args = parser.parse_args()

    kind = "datasets" if args.datasets else "models"
    try:
        items = search(kind, args.query, args.task, args.limit)
    except Exception as exc:  # noqa: BLE001 - نمایش خطای شبکه به کاربر
        sys.exit(f"[!] درخواست به Hugging Face ناموفق بود: {exc}")

    if not items:
        print("چیزی پیدا نشد. عبارت جست‌وجو یا فیلتر task را تغییر دهید.")
        return

    print(f"{'#':<3} {'id':<55} {'downloads':>10}  license")
    print("-" * 90)
    for i, item in enumerate(items, 1):
        card = item.get("cardData") or {}
        license_name = card.get("license") or (item.get("tags") or [""])[0] or "-"
        print(f"{i:<3} {item.get('id', '?')[:55]:<55} {item.get('downloads', 0):>10}  {license_name}")

    print("\nبرای اجرای هر مدل با Ollama:")
    print(f"  ollama run hf.co/{items[0].get('id', '<org>/<model>')}")


if __name__ == "__main__":
    main()
