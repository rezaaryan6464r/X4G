#!/usr/bin/env bash
# اجرای n8n بدون Docker روی سیستم خودت (Node 20/22 لازم است)
set -euo pipefail
export N8N_PORT="${N8N_PORT:-5678}"
export N8N_HOST="${N8N_HOST:-0.0.0.0}"
export N8N_SECURE_COOKIE="${N8N_SECURE_COOKIE:-false}"   # روی HTTP باید false باشد
export N8N_DIAGNOSTICS_ENABLED=false
export N8N_VERSION_NOTIFICATIONS_ENABLED=false
export GENERIC_TIMEZONE=Asia/Tehran
[ -f .env ] && set -a && . ./.env && set +a

echo "→ n8n روی http://localhost:${N8N_PORT} بالا می‌آید (بار اول چند دقیقه طول می‌کشد)"
exec npx --yes n8n@latest start
