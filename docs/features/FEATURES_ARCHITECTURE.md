# VRENUM SMS — Feature Architecture Map

**Last Updated**: November 29, 2026
**Public**: Yes — Share with stakeholders, marketing, and product teams

---

## 🎯 Platform Architecture — Visual Overview

This document provides a visual map of all 32 features organized by capability layer and integration points.

---

## Complete Feature Ecosystem

```mermaid
graph TB
    subgraph "🔐 Core Authentication Layer"
        JWT["JWT Session Management<br/>15min tokens, HttpOnly refresh"]
        OAuth["OAuth 2.0 Integration<br/>Google, GitHub, Multi-provider"]
        MFA["2FA/OTP<br/>SMS-based OTP, Backup codes"]
        RESET["Password Reset<br/>Email verification, 24h links"]
        SESSION["Session Management<br/>Device tracking, Remote logout"]
    end

    subgraph "📱 SMS Verification Engine"
        ROUTING["Multi-Provider Routing<br/>TextVerified primary + fallback"]
        VOICE["Voice Call Verification<br/>Dual SMS+voice delivery"]
        AREACODE["Area Code Selection<br/>NANPA lookup with surcharge"]
        STOCK["Stock Availability<br/>Price-based, 97% faster"]
        TRACKING["Verification Tracking<br/>SSE real-time status"]
        POLLING["SMS Code Polling<br/>Exponential backoff + reactivation"]
        WEBHOOK["Webhook Integration<br/>Provider callbacks, dedup"]
        RETRY["Retry & Reactivation<br/>Auto extend window at no cost"]
    end

    subgraph "💳 Billing & Payment Layer"
        PAYSTACK["Paystack Integration<br/>Card payments, 3D Secure"]
        TIERS["Tiered Subscriptions<br/>Basic, Pro, Enterprise"]
        BILLING["Billing History<br/>Invoices, CSV export"]
        REFUND["Auto-Refund System<br/>Failure handling, 24h window"]
        QUOTAS["Usage Quotas<br/>Per-tier limits, hard enforcement"]
        REVENUE["Revenue Reporting<br/>Admin dashboard analytics"]
    end

    subgraph "📊 Analytics & Insights"
        CUSTOM["Custom Report Builder<br/>Metrics, grouping, filters"]
        USAGE["Usage Analytics<br/>Cost breakdown by country"]
        EXPORT["Metrics Export<br/>CSV, JSON for BI tools"]
        ACTLOG["Activity Logs<br/>Audit trail, searchable"]
    end

    subgraph "👥 User Management & Compliance"
        ADMIN["Admin User Panel<br/>Search, suspend, terminate"]
        TIMELINE["User Activity Timeline<br/>Login, payment, tier history"]
        RBAC["RBAC System<br/>Admin, Moderator, Analyst roles"]
        GDPR["GDPR Tools<br/>Export, deletion, consent"]
        KYC["KYC Verification<br/>Document upload, zoom viewer"]
        DISPUTES["Disputes System<br/>Comments, attachments, tracking"]
        CONTACT["Contact & Tickets<br/>Support form, durability"]
    end

    subgraph "📧 Notifications & Communication"
        EMAIL["Email System<br/>20 templates, preference mgmt"]
        WEBSOCKET["WebSocket Push<br/>Real-time SMS status"]
        CATEGORIES["Notification Prefs<br/>Per-category, per-method"]
        TELEGRAM["Telegram Bot<br/>Forward SMS to Telegram"]
        OUTBOX["Email Outbox Worker<br/>Reliable delivery, exactly-once"]
    end

    subgraph "🏢 Admin & Operations"
        DASHBOARD["Admin Dashboard<br/>KPIs, alerts, quick actions"]
        MONITORING["System Monitoring<br/>Health, performance, logs"]
        STOCKMON["Stock Monitor Job<br/>90s refresh, 2351→82 services"]
    end

    subgraph "🔌 External Integrations"
        TV["TextVerified API<br/>SMS, Voice, Verification"]
        PAYSTACK_EXT["Paystack<br/>Payments, webhooks"]
        RESEND["Resend Email<br/>Delivery, bounce handling"]
        TELEGRAM_API["Telegram Bot API<br/>SMS forwarding"]
        SENTRY["Sentry<br/>Error tracking, logs"]
    end

    subgraph "💾 Data & Infrastructure"
        DB["PostgreSQL<br/>User, Verification, Billing"]
        REDIS["Redis Cache<br/>Sessions, Stock, Locks"]
    end

    %% Authentication to SMS flows
    JWT --> TRACKING
    OAuth --> ADMIN
    MFA --> RESET
    SESSION --> ADMIN

    %% SMS flows
    ROUTING --> STOCK
    ROUTING --> TRACKING
    VOICE --> POLLING
    AREACODE --> STOCK
    STOCK --> PAYSTACK
    TRACKING --> WEBHOOK
    WEBHOOK --> POLLING
    POLLING --> RETRY

    %% SMS to external
    ROUTING --> TV
    VOICE --> TV
    WEBHOOK --> TV

    %% Billing flows
    PAYSTACK --> TIERS
    TIERS --> QUOTAS
    QUOTAS --> BILLING
    BILLING --> REVENUE
    REFUND --> PAYSTACK
    REFUND --> EMAIL

    %% Analytics flows
    TRACKING --> CUSTOM
    TRACKING --> USAGE
    USAGE --> EXPORT
    TRACKING --> ACTLOG

    %% User management flows
    ADMIN --> TIMELINE
    ADMIN --> GDPR
    ADMIN --> KYC
    ADMIN --> DISPUTES
    TIMELINE --> ACTLOG
    DISPUTES --> CONTACT

    %% Notification flows
    EMAIL --> OUTBOX
    CATEGORIES --> EMAIL
    TRACKING --> WEBSOCKET
    POLLING --> WEBSOCKET
    TELEGRAM --> TELEGRAM_API
    REFUND --> WEBSOCKET

    %% Admin operations
    REVENUE --> DASHBOARD
    MONITORING --> DASHBOARD
    STOCK --> STOCKMON
    STOCKMON --> STOCK

    %% Data flows
    TRACKING --> DB
    ADMIN --> DB
    PAYSTACK --> DB
    GDPR --> DB
    BILLING --> DB
    EMAIL --> OUTBOX
    OUTBOX --> RESEND
    EMAIL --> PAYSTACK_EXT

    %% Cache flows
    SESSION --> REDIS
    STOCK --> REDIS
    POLLING --> REDIS
    RETRY --> REDIS

    %% Error tracking
    DASHBOARD --> SENTRY
    MONITORING --> SENTRY

    %% Styling
    classDef auth fill:#4CAF50,stroke:#2E7D32,color:#fff
    classDef sms fill:#2196F3,stroke:#1565C0,color:#fff
    classDef billing fill:#FF9800,stroke:#E65100,color:#fff
    classDef analytics fill:#9C27B0,stroke:#6A1B9A,color:#fff
    classDef user fill:#F44336,stroke:#C62828,color:#fff
    classDef notif fill:#00BCD4,stroke:#0097A7,color:#fff
    classDef admin fill:#FFC107,stroke:#FFA000,color:#000
    classDef external fill:#607D8B,stroke:#455A64,color:#fff
    classDef data fill:#BDBDBD,stroke:#616161,color:#000

    class JWT,OAuth,MFA,RESET,SESSION auth
    class ROUTING,VOICE,AREACODE,STOCK,TRACKING,POLLING,WEBHOOK,RETRY sms
    class PAYSTACK,TIERS,BILLING,REFUND,QUOTAS,REVENUE billing
    class CUSTOM,USAGE,EXPORT,ACTLOG analytics
    class ADMIN,TIMELINE,RBAC,GDPR,KYC,DISPUTES,CONTACT user
    class EMAIL,WEBSOCKET,CATEGORIES,TELEGRAM,OUTBOX notif
    class DASHBOARD,MONITORING,STOCKMON admin
    class TV,PAYSTACK_EXT,RESEND,TELEGRAM_API,SENTRY external
    class DB,REDIS data
```

---

## Wallet Funding and Settlement Rules

- **Paystack is the currently integrated card/Checkout provider.** The inspected service sends NGN charges and converts the requested USD wallet-credit amount using the configured NGN/USD rate. Do not document USD-card collection as active until the backend actually sends a USD transaction and the merchant account has that capability enabled.
- **There is no global $5 deposit floor.** The intended rule is a server-enforced minimum resolved from provider + market + currency + collection channel + merchant-account settings. Paystack's published reference minimums are NGN 50 for NGN collection and USD 2 for USD collection where available; the active request currency determines which applies.
- **Crypto deposits (BTC/ETH/SOL/LTC) use a separate pending-intent and admin-review settlement flow.** Their minimum must be configured per asset/network and operational settlement policy, not copied from Paystack.
- **Flutterwave is not integrated.** It must not appear as an available payment route until its own initialization, webhook verification, settlement, reconciliation, and tests are implemented.
- **No NAMASKAH-added transfer/processing fee.** Provider-calculated fees are handled by the provider's configured fee-bearer/settlement arrangement and recorded separately where available. They must not be subtracted a second time from the user's wallet credit.
- **Purchase balance is independent of funding minimums.** If spendable wallet balance covers the final verification price (for example, $0.91 balance for a $0.90 service), purchase proceeds directly.

[Implementation source: Single Verification Purchase and Wallet Funding Task](SINGLE_VERIFICATION_PURCHASE_AND_WALLET_FUNDING_TASK.md)

## 🔄 Data Flow: User Verification Journey

```mermaid
sequenceDiagram
    participant User as User Browser
    participant API as VRENUM API
    participant Auth as Auth Service
    participant SMS as SMS Engine
    participant TV as TextVerified
    participant Redis as Redis Cache
    participant DB as PostgreSQL
    participant Email as Email Service
    participant Telegram as Telegram Bot

    User->>API: 1. Login (OAuth/JWT)
    API->>Auth: Verify credentials
    Auth->>Redis: Store session
    Auth-->>User: Return tokens

    User->>API: 2. Request Verification
    API->>Redis: Check quotas & stock
    API->>SMS: Initiate verification
    SMS->>TV: Create verification
    TV-->>SMS: Rental ID, pricing
    SMS->>DB: Create Verification record
    SMS-->>User: SSE stream start

    User->>API: 3. Poll/Wait for SMS
    SMS->>TV: Poll for SMS code
    TV-->>SMS: Code received
    SMS->>DB: Update verification status
    SMS->>Telegram: Send code (if connected)
    SMS->>Email: Send confirmation
    SMS-->>User: WebSocket push (complete)

    User->>API: 4. Verify Code
    API->>DB: Mark complete
    API->>Paystack: Charge user
    Paystack-->>API: Payment confirmed
    DB->>DB: Update balance
    DB-->>User: Verification complete

    Email->>User: Confirmation email
    Telegram-->>User: Code via Telegram
```

---

## 🎯 Feature Access by Subscription Tier

```mermaid
graph LR
    subgraph BASIC["BASIC Tier ($5/month)"]
        B1["✅ SMS Verification"]
        B2["✅ 50 verifications/month"]
        B3["✅ Email support"]
        B4["❌ Webhooks"]
        B5["❌ Custom analytics"]
    end

    subgraph PRO["PRO Tier ($25/month)"]
        P1["✅ SMS + Voice Verification"]
        P2["✅ 500 verifications/month"]
        P3["✅ Webhooks API"]
        P4["✅ Usage analytics"]
        P5["✅ Priority support"]
        P6["❌ Custom integrations"]
    end

    subgraph ENTERPRISE["ENTERPRISE Tier (Custom)"]
        E1["✅ Unlimited verifications"]
        E2["✅ All APIs & webhooks"]
        E3["✅ Advanced analytics"]
        E4["✅ Dedicated support"]
        E5["✅ Custom integrations"]
        E6["✅ SLA guarantee"]
    end

    style BASIC fill:#E8F5E9
    style PRO fill:#E3F2FD
    style ENTERPRISE fill:#F3E5F5
```

---

## 🔐 Security & Compliance Layers

```mermaid
graph TB
    subgraph INPUT["Input Security"]
        HTML["HTML Escaping<br/>All user inputs"]
        VALIDATE["Input Validation<br/>Type, length, format"]
        SANITIZE["URL Sanitization<br/>Trusted host whitelist"]
    end

    subgraph AUTH["Authentication"]
        JWT_TOK["JWT Tokens<br/>15min access, HttpOnly refresh"]
        SESSIONS["Session Mgmt<br/>Idle timeout 1h"]
        RBAC_SEC["RBAC<br/>Role-based permissions"]
    end

    subgraph DATA["Data Protection"]
        ENCRYPT["At-Rest Encryption<br/>Sensitive fields"]
        TLS["TLS in Transit<br/>HTTPS only"]
        BACKUP["Backups<br/>Daily encrypted dumps"]
    end

    subgraph COMPLIANCE["Compliance"]
        GDPR_COMP["GDPR<br/>Data export, deletion, consent"]
        KYC_CHECK["KYC<br/>Identity verification"]
        AUDIT["Audit Trail<br/>All actions logged"]
    end

    subgraph MONITORING["Monitoring & Alerts"]
        LOGS["Logging<br/>Sentry, structured logs"]
        ALERT["Alerting<br/>Slack on anomalies"]
        HEALTH["Health Checks<br/>DB, Redis, services"]
    end

    INPUT --> AUTH
    AUTH --> DATA
    DATA --> COMPLIANCE
    COMPLIANCE --> MONITORING

    style INPUT fill:#FFECB3
    style AUTH fill:#C8E6C9
    style DATA fill:#BBDEFB
    style COMPLIANCE fill:#F8BBD0
    style MONITORING fill:#D1C4E9
```

---

## 📡 Public API Endpoint Summary

```
Authentication:
  POST /api/auth/login, /register, /refresh, /logout
  GET  /api/auth/sessions

SMS Verification:
  POST /api/verification/request
  GET  /api/verification/{id}/stream (SSE)
  GET  /api/services/stock, /services/list
  GET  /api/area-codes

Billing:
  GET  /api/tiers, /billing/summary, /billing/history
  POST /api/tiers/{tier_id}/upgrade
  GET  /api/quotas/current, /quotas/history

Notifications:
  GET  /api/notifications/email/preferences
  PUT  /api/notifications/email/preferences
  WS   /ws/notifications (WebSocket)

Admin (Protected):
  GET  /api/admin/dashboard, /admin/users
  GET  /api/admin/activity-logs
  POST /api/admin/kyc/{id}/decision

Webhooks:
  POST /api/webhook/textverified (SMS provider)
  POST /api/webhook/paystack (Payment provider)
  POST /api/webhook/resend (Email delivery)
```

---

## 📊 Feature Summary by Status

| Category | Features | Status | Since | Last Update |
|----------|----------|--------|-------|------------|
| Auth & Security | 5 | ✅ Stable | v4.0 | Nov 28, 2026 |
| SMS Verification | 8 | ✅ Stable | v4.0 | Nov 3, 2026 |
| Billing & Payments | 6 | ✅ Stable | v4.2 | Nov 2026 |
| Analytics & Reporting | 4 | ✅ Stable | v4.5 | Nov 2026 |
| User Management | 8 | ✅ Stable | v4.1 | Nov 28, 2026 |
| Email & Notifications | 5 | ✅ Stable | v4.3 | Nov 2026 |
| Admin & Operations | 3 | ✅ Stable | v4.0 | Nov 3, 2026 |
| **TOTAL** | **32** | **✅ All Stable** | - | **Nov 29, 2026** |

---

## 🚀 Platform Reliability

- **Uptime**: 99.9% SLA (production servers)
- **Latency**: p95 < 200ms (API responses)
- **Throughput**: 10K+ verifications/day capacity
- **Data Retention**: Transaction logs (unlimited), Activity logs (90 days)
- **Backups**: Daily automated, encrypted, geographically distributed

---

## 📝 For Public Sharing

This architecture diagram is **designed for public consumption**:

✅ **Share with**:
- Potential customers (feature overview)
- Partners (integration capabilities)
- Investors (platform maturity)
- Marketing (product positioning)
- Developers (architecture reference)

✅ **What's included**:
- Complete feature list (32 features)
- System architecture
- Data flows
- Security/compliance layers
- API endpoints

✅ **What's excluded**:
- Internal credentials or secrets
- Production server details
- Pricing/billing rates (see [PRICING_REFERENCE.md](../business/PRICING_REFERENCE.md))
- Deployment procedures
- Performance benchmarks (internal only)

---

**Last Updated**: November 29, 2026
**Maintained By**: Engineering Team
**Public**: Yes — Can be shared externally
