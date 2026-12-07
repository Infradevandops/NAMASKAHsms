# OWNER TASK: E-001 — Upgrade Upstash Redis to Pay-As-You-Go

**ID**: E-001
**Owner**: You (Upstash dashboard action)
**Priority**: P2
**Status**: 📋 TODO
**Created**: December 7, 2026

---

## Context

The platform uses Upstash Redis for:
- JWT JTI blacklist (session invalidation)
- SMS verification state / polling cache
- Rate limiting counters
- Circuit breaker state (TextVerified)
- Telegram token linking
- WebSocket keepalive state

The current plan is the **free tier: 500,000 commands/month**. At scale this will be exhausted, causing silent failures in session invalidation and rate limiting — both security-critical.

---

## Steps

1. **Log into Upstash** — https://console.upstash.com

2. **Select the Vrenum Redis database**

3. **Go to** "Pricing" or "Upgrade Plan"

4. **Select Pay-As-You-Go**
   - $0.2 per 100K commands beyond free tier
   - No monthly minimum
   - No action needed until free tier is hit

5. **Add a payment method** if not already on file

6. **Set a spend cap** (optional but recommended)
   - Suggested: $10/month cap to prevent surprise bills
   - At $0.2/100K commands, $10 = 5M additional commands

7. **Confirm the database URL hasn't changed** — Upstash keeps the same endpoint on plan upgrade. No `.env` changes needed.

---

## Done when

- Upstash dashboard shows "Pay-As-You-Go" plan
- No Redis errors in Sentry after upgrade
- Update `E-001` status to ✅ in ACTIVE_SPRINT.md
