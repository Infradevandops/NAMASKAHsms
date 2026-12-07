# OWNER TASK: A-005 — Telegram E2E Verification

**ID**: A-005
**Owner**: You (manual test)
**Priority**: P1
**Status**: ⚠️ Pending
**Created**: December 7, 2026

---

## Context

The Telegram SMS forwarding feature is code-complete:
- Bot: `@vrenum_sms_bot` created
- Webhook registered
- Redis token linking for secure bot connection flow
- Telegram router mounted (was missing — caused 404, now fixed)
- Telegram settings page dark theme fixed

E2E verification has never been performed on a real device with a real Telegram account.

---

## Steps

1. **Log into vrenum.app** with a real user account.

2. **Navigate to Settings → Telegram**
   - Click "Connect Telegram"
   - A unique token/link should appear (e.g. `t.me/vrenum_sms_bot?start=<token>`)

3. **Open Telegram on your phone**
   - Open `@vrenum_sms_bot`
   - Send `/start <token>` (or tap the deep link)
   - Bot should reply: "✅ Your Telegram is connected to Vrenum"

4. **Trigger an SMS verification**
   - Go to Verify tab on vrenum.app
   - Purchase a number and wait for an SMS code
   - The SMS code should also arrive as a Telegram message from `@vrenum_sms_bot`

5. **Verify the message format**
   Expected message:
   ```
   📱 New SMS from +1XXXXXXXXXX
   Service: [service name]
   Code: XXXXXX
   ```

6. **Test disconnect**
   - Go to Settings → Telegram → Disconnect
   - Confirm bot sends no further messages for new verifications

---

## If it fails

| Symptom | Check |
|---------|-------|
| Deep link does nothing | Redis token TTL — check if token expired (default 10 min) |
| Bot doesn't reply | Webhook registration — `GET https://api.telegram.org/bot<TOKEN>/getWebhookInfo` |
| SMS arrives on web but not Telegram | Check `app/api/telegram.py` — is it calling `send_telegram_message()` after SMS received? |
| 404 on `/api/telegram/*` | Confirm router is mounted in `main.py` |

---

## Done when

- Bot connects successfully via deep link
- SMS code delivered to Telegram within 30s of arriving on platform
- Disconnect stops forwarding
- Update `A-005` status to ✅ in ACTIVE_SPRINT.md and PLATFORM_STATUS.md
