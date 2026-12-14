#!/usr/bin/env bash
# بکاپ شبانهٔ n8n با چرخش ۷ روزه (برای سرور مشتری)
# cron: 0 3 * * * /opt/automation_kit/scripts/backup.sh >> /var/log/n8n-backup.log 2>&1
set -euo pipefail
DEST="${BACKUP_DIR:-/var/backups/n8n}"
STAMP="$(date +%F-%H%M)"
mkdir -p "$DEST"

if docker inspect n8n >/dev/null 2>&1; then
  docker run --rm -v n8n_data:/data -v "$DEST":/backup alpine \
    tar czf "/backup/n8n-$STAMP.tar.gz" -C /data .
else
  tar czf "$DEST/n8n-$STAMP.tar.gz" -C "$HOME" .n8n
fi

find "$DEST" -name 'n8n-*.tar.gz' -mtime +7 -delete
echo "[$(date -Is)] backup ok → $DEST/n8n-$STAMP.tar.gz"
