#!/usr/bin/env python3
"""بررسی سلامت ساختاری فایل‌های ورک‌فلوی n8n قبل از ایمپورت."""
import glob
import json
import sys
from pathlib import Path

REQUIRED_NODE_KEYS = {"parameters", "name", "type", "typeVersion", "position"}


def check(path: str) -> list[str]:
    problems: list[str] = []
    try:
        wf = json.load(open(path, encoding="utf-8"))
    except json.JSONDecodeError as exc:
        return [f"JSON نامعتبر: {exc}"]

    nodes = wf.get("nodes") or []
    if not nodes:
        return ["هیچ نودی ندارد"]

    names = set()
    for node in nodes:
        missing = REQUIRED_NODE_KEYS - set(node)
        if missing:
            problems.append(f"نود {node.get('name', '?')} بدون کلید: {', '.join(sorted(missing))}")
        if not str(node.get("type", "")).startswith("n8n-nodes-base."):
            problems.append(f"نوع نامعتبر در نود {node.get('name')}: {node.get('type')}")
        names.add(node.get("name"))

    for src, conn in (wf.get("connections") or {}).items():
        if src not in names:
            problems.append(f"اتصال از نود ناموجود: {src}")
        for branch in conn.get("main", []):
            for target in branch:
                if target.get("node") not in names:
                    problems.append(f"اتصال به نود ناموجود: {target.get('node')}")

    if not wf.get("name"):
        problems.append("نام ورک‌فلو خالی است")
    return problems


def main() -> int:
    root = Path(__file__).resolve().parents[1]
    files = sorted(str(p) for p in (root / "workflows").glob("*.json"))
    if not files:
        print("فایلی پیدا نشد")
        return 1
    bad = 0
    for f in files:
        problems = check(f)
        status = "✅" if not problems else "❌"
        print(f"{status} {f.split('/')[-1]}")
        for p in problems:
            print(f"   - {p}")
            bad += 1
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
