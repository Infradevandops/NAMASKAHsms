# CLOUDFLARE WORKERS → RESEND EMAIL ROUTING

**Current Setup**: Cloudflare Workers Email Service (limited to verified addresses)
**Target**: Route emails to Resend API (unlimited recipients)

---

## SOLUTION: Use Resend API in Worker

Replace Cloudflare Email Service with Resend API calls:

```typescript
export default {
  async fetch(request: Request, env: Env): Promise<Response> {
    try {
      // Call Resend API instead of Cloudflare EMAIL
      const response = await fetch('https://api.resend.com/emails', {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${env.RESEND_API_KEY}`,
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          from: 'noreply@vrenum.app',
          to: 'admin@vrenum.app',
          subject: 'Welcome to Vrenum SMS!',
          html: '<h1>Welcome!</h1><p>Thanks for signing up.</p>',
          text: 'Welcome! Thanks for signing up.',
        }),
      });

      const data = await response.json();

      if (!response.ok) {
        return new Response(`Email failed: ${data.message}`, { status: 400 });
      }

      return new Response(`Email sent: ${data.id}`);
    } catch (error) {
      return new Response(`Error: ${error.message}`, { status: 500 });
    }
  },
} satisfies ExportedHandler<Env>;
```

---

## SETUP STEPS

### 1. Add Resend API Key to `wrangler.toml`

```toml
[env.production]
vars = { RESEND_API_KEY = "re_xxxxx" }
```

Or use Cloudflare Secrets:
```bash
wrangler secret put RESEND_API_KEY
# Paste: re_xxxxx
```

### 2. Update Worker Code

Replace `env.EMAIL.send()` with Resend API fetch call (see code above)

### 3. Test

```bash
wrangler deploy
# Visit your worker URL
```

---

## EMAIL ROUTING LOGIC

**For different email types**:

```typescript
// Welcome email
const welcomeEmail = {
  from: 'noreply@vrenum.app',
  to: userEmail,
  subject: 'Welcome to Vrenum SMS',
  html: welcomeTemplate,
};

// Admin alert
const adminAlert = {
  from: 'alerts@solouintei.resend.app',
  to: 'admin@vrenum.app',
  subject: '[ALERT] System Issue',
  html: alertTemplate,
};

// Billing email
const billingEmail = {
  from: 'billing@vrenum.app',
  to: userEmail,
  subject: 'Payment Receipt',
  html: receiptTemplate,
};
```

---

## KEY DIFFERENCES

| Feature | Cloudflare Email | Resend API |
|---------|------------------|-----------|
| Verified addresses | Required | Not required |
| Recipients | Limited | Unlimited |
| API | `env.EMAIL.send()` | HTTP fetch |
| Cost | Included | Pay-as-you-go |
| Setup | Built-in | API key needed |

---

## ENVIRONMENT VARIABLES

Add to `wrangler.toml`:

```toml
[env.production]
vars = {
  RESEND_API_KEY = "re_xxxxx",
  RESEND_FROM_EMAIL = "noreply@vrenum.app",
  RESEND_ADMIN_EMAIL = "admin@vrenum.app",
}
```

---

## NEXT STEPS

1. ✅ Get Resend API key from https://resend.com/api-keys
2. ✅ Add to `wrangler.toml` or Cloudflare Secrets
3. ✅ Update Worker code to use Resend API
4. ✅ Deploy and test
5. ✅ Proceed with Phase 3

---

**Result**: Emails sent to any recipient via Resend, not limited to verified addresses.
