#!/usr/bin/env bash
set -euo pipefail
APP_URL="${1:-http://localhost:5000/health}"
HTTP_CODE=$(curl -s -o /dev/null -w "%{http_code}" "$APP_URL" || true)
HTTP_CODE="${HTTP_CODE:-000}"
if [ "$HTTP_CODE" -ne 200 ]; then
  echo "$(date -u +"%Y-%m-%dT%H:%M:%SZ") | CRITICAL | Health check failed ($HTTP_CODE)" >> ./logs/cron_health_monitor.log
  exit 1
fi
echo "$(date -u +"%Y-%m-%dT%H:%M:%SZ") | INFO | Healthy (HTTP 200)" >> ./logs/cron_health_monitor.log
