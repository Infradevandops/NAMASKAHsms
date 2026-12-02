# OWNER TASK - EMAIL CONFIGURATION SETUP (UPDATED)

**Priority**: 🟡 MEDIUM - Complete before Phase 3 code execution
**Owner**: You (manual setup required)
**Time**: 5-10 minutes
**Status**: ⏳ PENDING

---

## CURRENT STATE

✅ **Cloudflare Email Service**: Configured for `vrenum.app`
- REST API available
- SMTP relay available (smtp.mx.cloudflare.net:465)
- Verified address: `vrenum@proton.me`

✅ **Resend Account**: Active
- Inbox: `admin@vrenum.app`
- Domain: `solouintei.resend.app`

✅ **Environment Variables**: Already exist in `.env.production.example`
- `RESEND_API_KEY` - exists
- `FROM_EMAIL_ADDRESS` - exists (noreply@vrenum.app)
- `SUPPORT_EMAIL` - exists (support@vrenum.app)
- `ADMIN_NOTIFY_EMAIL` - exists (vrenum.proton.me)

---

## WHAT YOU NEED TO DO

### Task 1: Add Verified Email Addresses to Cloudflare (3 min)

1. Go to Cloudflare Dashboard → Email Sending
2. Add verified destination addresses:
   - `support@vrenum.app`
   - `billing@vrenum.app`
3. Verify each address

### Task 2: Get Cloudflare API Token (2 min)

1. Cloudflare Dashboard → Email Sending → Connect to Email Service
2. Click "Create Email Sending token"
3. Copy token to `.env.production`:

```bash
CLOUDFLARE_API_TOKEN=<token>
CLOUDFLARE_ACCOUNT_ID=80702c3c1f624a6f05dc1671e3c64652
CLOUDFLARE_EMAIL_FROM=noreply@vrenum.app
```

### Task 3: Verify Resend API Key (2 min)

1. Go to https://resend.com/api-keys
2. Copy API key
3. Verify in `.env.production`:

```bash
RESEND_API_KEY=<key>
RESEND_FROM_EMAIL=alerts@solouintei.resend.app
RESEND_ADMIN_EMAIL=admin@solouintei.resend.app
```

### Task 4: Update `.env.production` (3 min)

Add/update these variables:

```bash
# Cloudflare
CLOUDFLARE_API_TOKEN=<token>
CLOUDFLARE_ACCOUNT_ID=80702c3c1f624a6f05dc1671e3c64652
CLOUDFLARE_EMAIL_FROM=noreply@vrenum.app

# Resend
RESEND_API_KEY=<key>
RESEND_FROM_EMAIL=alerts@solouintei.resend.app
RESEND_ADMIN_EMAIL=admin@solouintei.resend.app

# Email Addresses (Already exist, verify)
FROM_EMAIL_ADDRESS=noreply@vrenum.app
SUPPORT_EMAIL=support@vrenum.app
ADMIN_NOTIFY_EMAIL=admin@solouintei.resend.app
BILLING_EMAIL=billing@vrenum.app
ALERTS_EMAIL=alerts@solouintei.resend.app
```

---

## VERIFICATION CHECKLIST

- [ ] Verified email addresses added to Cloudflare
- [ ] Cloudflare API token obtained
- [ ] Resend API key verified
- [ ] `.env.production` updated
- [ ] Test email sent via Cloudflare
- [ ] Test email sent via Resend

---

## EMAIL ROUTING

**Transactional** (Cloudflare):
- Welcome, verification, payment, refund → `noreply@vrenum.app`
- Billing emails → `billing@vrenum.app`

**Admin Alerts** (Resend):
- System alerts → `alerts@solouintei.resend.app` → `admin@solouintei.resend.app`

---

**⏳ READY FOR PHASE 3 ONCE COMPLETE**

Reply with checklist items marked ✅ to proceed.
