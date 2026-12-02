# OWNER TASK - EMAIL CONFIGURATION SETUP

**Priority**: 🟡 MEDIUM - Complete before Phase 3 code execution
**Owner**: You (manual setup required)
**Time**: 10-15 minutes
**Status**: ⏳ PENDING

---

## CURRENT STATE

✅ **Cloudflare Email Service**: Configured for `vrenum.app`
- REST API available
- SMTP relay available (smtp.mx.cloudflare.net:465)
- Limitation: Can only send to verified destination addresses
- Verified address: `vrenum@proton.me`
- Status: Active

✅ **Resend Account**: Active
- Inbox: `admin@vrenum.app` (receiving emails)
- Domain: `solouintei.resend.app` (for sending)

---

## DECISION: USE CLOUDFLARE + RESEND HYBRID

**Primary (Transactional)**: Cloudflare Email Service
- Use for: Welcome, verification, payment, refund emails
- From: `welcome@vrenum.app` or `noreply@vrenum.app`
- API: REST API or SMTP
- Limitation: Only to verified addresses (add as needed)

**Secondary (Admin Alerts)**: Resend
- Use for: Admin alerts, system notifications
- From: `alerts@solouintei.resend.app`
- To: `admin@solouintei.resend.app`
- No verification needed

---

## WHAT YOU NEED TO DO

### Task 1: Add Verified Email Addresses to Cloudflare (5 minutes)

1. Go to Cloudflare Dashboard → Email Sending
2. Under "Verified destination addresses", add:
   - `support@vrenum.app` (or your support email)
   - `billing@vrenum.app` (or your billing email)
   - Any other email addresses you want to receive from

3. Verify each address (check email inbox)

### Task 2: Get Cloudflare API Token (3 minutes)

1. Go to Cloudflare Dashboard → Email Sending → Connect to Email Service
2. Click "Create Email Sending token"
3. Copy the token
4. Store in `.env.production`:

```bash
CLOUDFLARE_API_TOKEN=<token_from_step_2>
CLOUDFLARE_ACCOUNT_ID=80702c3c1f624a6f05dc1671e3c64652
CLOUDFLARE_EMAIL_FROM=noreply@vrenum.app
```

### Task 3: Get Resend API Key (2 minutes)

1. Go to https://resend.com/api-keys
2. Copy the API key
3. Store in `.env.production`:

```bash
RESEND_API_KEY=<key_from_step_1>
RESEND_FROM_EMAIL=alerts@solouintei.resend.app
RESEND_ADMIN_EMAIL=admin@solouintei.resend.app
```

### Task 4: Update Email Configuration (5 minutes)

Update `.env.production` with all email addresses:

```bash
# Cloudflare Email Service (Transactional)
CLOUDFLARE_API_TOKEN=<token>
CLOUDFLARE_ACCOUNT_ID=80702c3c1f624a6f05dc1671e3c64652
CLOUDFLARE_EMAIL_FROM=noreply@vrenum.app

# Resend (Admin Alerts)
RESEND_API_KEY=<key>
RESEND_FROM_EMAIL=alerts@solouintei.resend.app
RESEND_ADMIN_EMAIL=admin@solouintei.resend.app

# Email Addresses
VRENUM_SUPPORT_EMAIL=support@vrenum.app
VRENUM_NOREPLY_EMAIL=noreply@vrenum.app
VRENUM_ADMIN_EMAIL=admin@solouintei.resend.app
VRENUM_BILLING_EMAIL=billing@vrenum.app
VRENUM_ALERTS_EMAIL=alerts@solouintei.resend.app
```

---

## VERIFICATION CHECKLIST

- [ ] Verified email addresses added to Cloudflare
- [ ] Cloudflare API token obtained
- [ ] Resend API key obtained
- [ ] `.env.production` updated with all variables
- [ ] Test email sent via Cloudflare REST API
- [ ] Test email sent via Resend

---

## TEST EMAIL SENDING

### Test Cloudflare (REST API)

```bash
curl -X POST "https://api.cloudflare.com/client/v4/accounts/80702c3c1f624a6f05dc1671e3c64652/email/sending/send" \
  -H "Authorization: Bearer <CLOUDFLARE_API_TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{
    "to": "vrenum@proton.me",
    "from": "noreply@vrenum.app",
    "subject": "Test Email",
    "html": "<p>This is a test email from Vrenum SMS</p>"
  }'
```

### Test Resend

```bash
curl -X POST "https://api.resend.com/emails" \
  -H "Authorization: Bearer <RESEND_API_KEY>" \
  -H "Content-Type: application/json" \
  -d '{
    "from": "alerts@solouintei.resend.app",
    "to": "admin@solouintei.resend.app",
    "subject": "Test Alert",
    "html": "<p>This is a test alert from Vrenum SMS</p>"
  }'
```

---

## EMAIL ROUTING

**Transactional Emails** (via Cloudflare):
- Welcome email → `noreply@vrenum.app`
- Verification initiated → `noreply@vrenum.app`
- Verification completed → `noreply@vrenum.app`
- Payment receipt → `billing@vrenum.app`
- Low balance alert → `noreply@vrenum.app`
- Tier upgrade → `noreply@vrenum.app`
- Refund notification → `billing@vrenum.app`

**Admin Alerts** (via Resend):
- System alerts → `alerts@solouintei.resend.app` → `admin@solouintei.resend.app`

---

## BLOCKERS

🟡 **Can proceed with Phase 3 code, but email sending will fail until**:
1. Verified email addresses added to Cloudflare
2. Cloudflare API token obtained
3. Resend API key obtained
4. Environment variables updated
5. Test emails sent successfully

---

## TIMELINE

- **Now**: Complete this owner task (10-15 min)
- **After**: Proceed with Phase 3 code execution (8.5 hours)
- **Email sending**: Will work once env vars are set

---

## SUPPORT

If you encounter issues:
1. Check Cloudflare docs: https://developers.cloudflare.com/email-routing/
2. Check Resend docs: https://resend.com/docs
3. Verify API tokens are correct
4. Test with simple email first

---

**⏳ WAITING FOR YOU TO COMPLETE THIS TASK**

Once done, reply with:
- ✅ Verified email addresses added to Cloudflare
- ✅ Cloudflare API token obtained
- ✅ Resend API key obtained
- ✅ Environment variables updated
- ✅ Test emails sent

Then we proceed with Phase 3 code execution.
