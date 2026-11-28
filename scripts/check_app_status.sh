#!/bin/bash

echo "╔════════════════════════════════════════════════════════════════╗"
echo "║           APP STATUS & DIAGNOSTICS — vm800zlhy                ║"
echo "╚════════════════════════════════════════════════════════════════╝"
echo ""

echo "=== 1. CHECK PROCESS STATUS ==="
echo "Gunicorn processes:"
ps aux | grep -E "gunicorn|uvicorn" | grep -v grep
PROC_COUNT=$(ps aux | grep -E "gunicorn|uvicorn" | grep -v grep | wc -l)
echo "Total: $PROC_COUNT processes"

echo ""
echo "=== 2. CHECK PORT 8000 ==="
if command -v lsof &> /dev/null; then
  lsof -i :8000 2>/dev/null || echo "Port 8000: Not found"
elif command -v netstat &> /dev/null; then
  netstat -tlnp 2>/dev/null | grep 8000 || echo "Port 8000: Not listening"
else
  echo "lsof/netstat not available"
fi

echo ""
echo "=== 3. TEST HEALTH ENDPOINT ==="
HEALTH=$(curl -s -w "\n%{http_code}\n" http://localhost:8000/health)
HTTP_CODE=$(echo "$HEALTH" | tail -1)
BODY=$(echo "$HEALTH" | head -n -1)

echo "HTTP Code: $HTTP_CODE"
echo "Response:"
echo "$BODY" | jq . 2>/dev/null || echo "$BODY"

if [ "$HTTP_CODE" = "200" ]; then
  echo "✅ App is healthy"
else
  echo "❌ App not responding properly (code: $HTTP_CODE)"
fi

echo ""
echo "=== 4. CHECK APP LOGS ==="
if [ -f /var/log/vrenum/app.log ]; then
  echo "Recent app.log entries:"
  tail -20 /var/log/vrenum/app.log | tail -5
else
  echo "app.log not found at /var/log/vrenum/app.log"
fi

if [ -f /var/log/vrenum/error.log ]; then
  echo ""
  echo "Recent error.log entries:"
  tail -20 /var/log/vrenum/error.log | tail -5
else
  echo "error.log not found"
fi

echo ""
echo "=== 5. TEST LOGIN ENDPOINT ==="
echo "Attempting test login..."
LOGIN=$(curl -s -w "\n%{http_code}\n" -X POST http://localhost:8000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"test@example.com","password":"testpass123"}')

LOGIN_CODE=$(echo "$LOGIN" | tail -1)
LOGIN_BODY=$(echo "$LOGIN" | head -n -1)

echo "HTTP Code: $LOGIN_CODE"
echo "Response:"
echo "$LOGIN_BODY" | jq . 2>/dev/null || echo "$LOGIN_BODY"

echo ""
echo "════════════════════════════════════════════════════════════════"
echo ""

if [ "$HTTP_CODE" != "200" ]; then
  echo "⚠️  APP IS DOWN OR NOT RESPONDING"
  echo ""
  echo "RECOVERY STEPS:"
  echo "1. Check if supervisor is managing the app:"
  echo "   supervisorctl status"
  echo ""
  echo "2. If supervisor shows the app stopped:"
  echo "   supervisorctl start vrenum"
  echo ""
  echo "3. If using systemd:"
  echo "   systemctl status vrenum"
  echo "   systemctl restart vrenum"
  echo ""
  echo "4. Wait 10 seconds and check again:"
  echo "   sleep 10 && bash /root/vrenum/scripts/check_app_status.sh"
else
  echo "✅ App is running and responding"
fi
