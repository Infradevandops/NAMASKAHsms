# OWNER TASK: E-002 — TextVerified IP Whitelist

**ID**: E-002
**Owner**: You (TextVerified dashboard + server action)
**Priority**: P2
**Status**: 📋 TODO
**Created**: December 7, 2026

---

## Context

TextVerified returns `quantity: null` on all services. This is caused by the VPS IP not being whitelisted in the TextVerified account. The platform has a price fallback active so purchases still work, but `quantity: null` means stock availability is unknown — users may attempt to purchase unavailable numbers.

---

## Steps

### 1. Get the VPS public IP

SSH into the server:
```bash
curl -s https://ifconfig.me
```
Note the IP address.

### 2. Whitelist in TextVerified dashboard

- Log into https://www.textverified.com
- Go to **Account → API Settings** (or similar)
- Find **IP Whitelist / Allowed IPs**
- Add the VPS IP address
- Save

### 3. Verify fix

On the server, test the TextVerified API directly:
```bash
curl -H "X-API-Username: <username>" \
     -H "Authorization: Bearer <api-key>" \
     https://www.textverified.com/api/pub/v2/services | python3 -m json.tool | grep quantity | head -5
```

Expected after fix: `"quantity": 50` (or any non-null integer).

### 4. Confirm in app

- Log into vrenum.app
- Go to Verify → pick any service
- Service picker should show stock counts instead of "Available" fallback label

---

## Impact of fixing

- Stock counts become accurate — out-of-stock services correctly greyed out
- Reduces failed purchases from users selecting unavailable numbers
- Removes price fallback dependency

---

## Done when

- `quantity` field returns non-null values from TextVerified API
- Service picker shows real stock counts
- Update `E-002` status to ✅ in ACTIVE_SPRINT.md
