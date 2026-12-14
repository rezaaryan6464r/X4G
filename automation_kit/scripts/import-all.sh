#!/usr/bin/env bash
# ایمپورت همهٔ ورک‌فلوهای این کیت در n8n
# استفاده: bash scripts/import-all.sh   (n8n باید در PATH باشد)
set -euo pipefail
cd "$(dirname "$0")/.."
shopt -s nullglob
for f in workflows/*.json; do
  echo "→ $f"
  n8n import:workflow --input="$f"
done
echo "✅ همه ورک‌فلوها ایمپورت شدند. داخل UI هر نود را باز و اعتبارنامه/آی‌دی‌ها را جایگزین کن."
