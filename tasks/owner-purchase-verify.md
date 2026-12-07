# OWNER TASK: FK-001 — Verify Purchase Fix on Production

**ID**: FK-001
**Owner**: You (manual production test)
**Priority**: P1
**Status**: ⚠️ Pending
**Created**: December 7, 2026

---

## Context

A purchase fix was deployed to production. It has not been verified with a real end-to-end purchase. This test confirms the fix is live and working correctly.

---

## Steps

### 1. Fund a test account

- Log into vrenum.app with a test account (not your main account)
- Add credits via Paystack: **Settings → Wallet → Add Credits**
- Add minimum amount (NGN 500 or equivalent)
- Confirm balance appears in wallet

### 2. Make a real purchase

- Go to **Verify**
- Select a service (e.g. Google, WhatsApp)
- Select United States
- Click **Get Number**
- Watch the SSE purchase flow — steps should progress: `initiating → purchasing → number_assigned`

### 3. Check logs on server

```bash
ssh root@<vps-ip>
docker logs vrenum-app --tail=50 | grep -E "purchase|verification|error"
```

Look for:
- No `500` errors
- `verification created` log line
- No `balance deducted` without a corresponding `number_assigned`

### 4. Verify balance deducted correctly

- After purchase, check wallet balance
- Deduction should match the service price shown before purchase
- No double-deduction

### 5. Receive SMS code

- Wait up to 5 minutes for an SMS code
- Code should appear on the verification screen
- If using Telegram forwarding (A-005 complete): also arrives via bot

### 6. Check refund path (optional but recommended)

- Cancel a verification before SMS arrives
- Confirm credits are refunded within 60 seconds (orphan reconciliation worker)

---

## Done when

- Full purchase flow completes without errors
- Balance deducted correctly (no double-charge, no missing deduction)
- SMS code received
- No errors in server logs
- Update `FK-001` status to ✅ in ACTIVE_SPRINT.md
