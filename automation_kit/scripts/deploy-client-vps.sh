#!/usr/bin/env bash
# نصب n8n روی سرور مشتری (Ubuntu 22.04/24.04) — قبل از اجرا، مقادیر بالا را پر کن
# اجرا: sudo bash deploy-client-vps.sh
set -euo pipefail

DOMAIN="${DOMAIN:?مثلا automation.client.com را ست کن}"
EMAIL="${EMAIL:?ایمیل برای گواهی SSL}"
BASIC_USER="${BASIC_USER:-admin}"
BASIC_PASS="${BASIC_PASS:-$(openssl rand -base64 12)}"

echo "== نصب پیش‌نیازها"
apt-get update -qq
apt-get install -y -qq docker.io docker-compose-plugin caddy >/dev/null

echo "== ساخت ولوم و کلید رمزنگاری"
docker volume create n8n_data >/dev/null
KEY_FILE=/root/.n8n-encryption-key
[ -f "$KEY_FILE" ] || openssl rand -hex 32 > "$KEY_FILE"
ENCRYPTION_KEY="$(cat "$KEY_FILE")"

echo "== بالا آوردن n8n (فقط روی localhost)"
docker rm -f n8n >/dev/null 2>&1 || true
docker run -d --name n8n --restart unless-stopped \
  -p 127.0.0.1:5678:5678 \
  -e N8N_HOST="$DOMAIN" \
  -e N8N_PORT=5678 \
  -e N8N_PROTOCOL=https \
  -e WEBHOOK_URL="https://$DOMAIN/" \
  -e N8N_ENCRYPTION_KEY="$ENCRYPTION_KEY" \
  -e N8N_BASIC_AUTH_ACTIVE=true \
  -e N8N_BASIC_AUTH_USER="$BASIC_USER" \
  -e N8N_BASIC_AUTH_PASSWORD="$BASIC_PASS" \
  -e N8N_SECURE_COOKIE=true \
  -e GENERIC_TIMEZONE=Asia/Tehran \
  -e N8N_DIAGNOSTICS_ENABLED=false \
  -v n8n_data:/home/node/.n8n \
  docker.n8n.io/n8nio/n8n >/dev/null

echo "== پروکسی HTTPS با Caddy"
cat > /etc/caddy/Caddyfile <<CADDY
$DOMAIN {
  reverse_proxy 127.0.0.1:5678
}
CADDY
systemctl enable --now caddy >/dev/null
systemctl reload caddy

echo
echo "✅ آماده: https://$DOMAIN"
echo "   کاربر: $BASIC_USER"
echo "   رمز:   $BASIC_PASS     ← همین را به مشتری بده و در جای امن ذخیره کن"
echo "   کلید رمزنگاری: $KEY_FILE  ← بکاپ بگیر؛ بدون آن اعتبارنامه‌ها بازیابی نمی‌شوند"
echo "   فراموش نکن: بکاپ شبانه را در cron اضافه کن."
