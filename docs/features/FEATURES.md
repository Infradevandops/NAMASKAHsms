# VRENUM SMS — Platform Features

**Last Updated**: November 29, 2026
**Version**: 4.9.9+
**Status**: 36 Features Shipped & Stable

---

## 🎯 Platform Features at a Glance

VRENUM SMS provides a complete SMS verification platform with multi-provider routing, secure payment processing, tiered subscriptions, compliance tools, and comprehensive admin capabilities.

---

## 📋 Complete Feature Inventory

### 🔐 Authentication & Security (5 Features)

#### JWT Session Management — ✅ Stable
- **Version**: 4.8.0+ (Enhanced Nov 28, 2026)
- **Status**: Stable
- **Description**: Secure token-based authentication with automatic refresh rotation
- **Key Capabilities**:
  - 15-minute access token TTL (configurable)
  - HttpOnly refresh token rotation (never in response body)
  - Opaque server-side token storage in Redis
  - Idle timeout enforcement (1 hour)
  - Logout revokes tokens immediately
  - Logout-all with token invalidation
- **Security Details**: [Session Security Hardening](../status/ACTIVE_SPRINT.md#session-security-hardening-m-001–m-010)
- **API Endpoints**:
  - `POST /api/auth/login`
  - `POST /api/auth/refresh`
  - `POST /api/auth/logout`

#### OAuth Integration — ✅ Stable
- **Version**: 4.1.0+
- **Status**: Stable
- **Description**: Multi-provider OAuth login (Google, GitHub, etc.)
- **Key Capabilities**:
  - OAuth 2.0 flow implementation
  - Multiple provider support
  - Automatic account linking
  - Fallback email verification
- **API Endpoints**:
  - `GET /api/auth/oauth/{provider}/authorize`
  - `GET /api/auth/oauth/{provider}/callback`

#### Two-Factor Authentication (2FA) — ✅ Stable
- **Version**: 4.3.0+
- **Status**: Stable
- **Description**: OTP-based two-factor authentication
- **Key Capabilities**:
  - SMS OTP delivery
  - Backup codes
  - Device trust/remembering
- **API Endpoints**:
  - `POST /api/auth/2fa/setup`
  - `POST /api/auth/2fa/verify`

#### Password Reset & Recovery — ✅ Stable
- **Version**: 4.0.0+
- **Status**: Stable
- **Description**: Secure password management with email verification
- **Key Capabilities**:
  - Email-based password reset
  - Reset link expiry (24 hours)
  - Security audit trail
- **API Endpoints**:
  - `POST /api/auth/forgot-password`
  - `POST /api/auth/reset-password/{token}`

#### Session Management — ✅ Stable
- **Version**: 4.8.0+
- **Status**: Stable
- **Description**: Active session tracking and management
- **Key Capabilities**:
  - View all active sessions
  - Remote logout from any device
  - IP/device tracking
  - Suspicious activity detection
- **API Endpoints**:
  - `GET /api/auth/sessions`
  - `DELETE /api/auth/sessions/{session_id}`

---

### 📱 SMS Verification (8 Features)

#### Multi-Provider SMS Routing — ✅ Stable
- **Version**: 4.9.5+ (Fixed Nov 1, 2026)
- **Status**: Stable
- **Description**: Intelligent SMS provider selection with fallback
- **Key Capabilities**:
  - TextVerified as primary provider
  - Automatic fallback on unavailability
  - Load balancing across providers
  - Real-time availability checks
  - Provider health monitoring
- **Supported Countries**: 190+
- **Technical**: [TV API Correctness](../engineering/STABILITY_PASS_NOV1.md)
- **API Endpoints**:
  - `POST /api/verification/request`
  - `GET /api/services/stock` (availability check)

#### Voice Call Verification — ✅ Stable
- **Version**: 4.9.0+ (Fixed Nov 1, 2026)
- **Status**: Stable
- **Description**: Automated voice call with SMS code delivery + transcription
- **Key Capabilities**:
  - Voice + SMS dual delivery
  - Automatic code reading
  - Transcription parsing
  - Fallback to SMS if voice fails
  - Proper `NumberType` handling for voice
- **Technical**: [TV SDK Correctness Fixes](../engineering/STABILITY_PASS_NOV1.md)
- **API Endpoints**:
  - `POST /api/verification/request?method=voice`

#### Area Code Selection (NANPA) — ✅ Stable
- **Version**: 4.9.0+ (Enhanced Nov 1, 2026)
- **Status**: Stable
- **Description**: Choose specific area code with NANPA city lookup
- **Key Capabilities**:
  - 400+ area codes supported (US)
  - City/state enrichment
  - Surcharge-inclusive pricing
  - 23h cache refresh
  - Graceful fallback if unavailable
- **Cache**: `tv:area_codes_list` (24h TTL, pre-warmed at startup)
- **API Endpoints**:
  - `GET /api/area-codes`
  - `GET /api/area-codes/check`

#### Real-Time Stock Availability — ✅ Stable
- **Version**: 4.9.9+ (Fixed Nov 3, 2026)
- **Status**: Stable
- **Description**: Live SMS service availability across all countries
- **Key Capabilities**:
  - Price-based availability (price > 0 = available)
  - Popular services prioritized (30 services, 97% fewer Redis calls)
  - Background pricing thread (non-blocking)
  - Cache warming at startup
  - 90s refresh interval (always warm)
- **Performance**: 2351 services → 82 Redis calls (97% reduction)
- **Technical**: [Purchase Flow Overhaul](../status/ACTIVE_SPRINT.md#purchase-flow-overhaul-499---november-3-2026)
- **API Endpoints**:
  - `GET /api/services/stock`
  - `GET /api/services/list`

#### Verification Status Tracking — ✅ Stable
- **Version**: 4.0.0+
- **Status**: Stable
- **Description**: Real-time SSE stream of verification progress
- **Key Capabilities**:
  - WebSocket/SSE push updates
  - Step-by-step status (validating → purchasing → receiving → complete)
  - Error state handling
  - Orphan recovery on page reload
  - Idle timeout detection
  - Non-blocking stream abort on cancel
- **Technical**: [Purchase Flow Fixes](../status/ACTIVE_SPRINT.md#purchase-flow-overhaul-499---november-3-2026)
- **API Endpoints**:
  - `GET /api/verification/{id}/stream` (SSE)
  - `GET /api/verification/{id}/status`

#### SMS Code Polling — ✅ Stable
- **Version**: 4.0.0+
- **Status**: Stable
- **Description**: Background polling for incoming SMS codes
- **Key Capabilities**:
  - Exponential backoff (1s → 30s)
  - Automatic reactivation on timeout (free retry via TV SDK)
  - Guard against failed purchases (marks failed immediately)
  - Redis-based distributed lock (prevents duplicate notifications)
  - Orphan recovery on restart
- **Technical**: [Stability Pass — Polling Guards](../status/ACTIVE_SPRINT.md#fixed)
- **Worker**: `app/services/sms_polling_service.py`

#### Verification Webhooks — ✅ Stable
- **Version**: 4.9.6+ (Tested Nov 1, 2026)
- **Status**: Stable
- **Description**: Inbound webhooks from SMS providers (TextVerified, Resend)
- **Key Capabilities**:
  - Deduplication (idempotency keys)
  - Shared completion handler (`_complete_verification()`)
  - Receipt flags + notification dispatch
  - Telegram/OneSignal forwarding
  - WebSocket broadcast
- **Coverage**: 18 unit tests, 100% passing
- **API Endpoints**:
  - `POST /api/webhook/textverified`
  - `POST /api/webhook/resend`

#### Reactivation & Retry Logic — ✅ Stable
- **Version**: 4.9.7+ (Added Nov 1, 2026)
- **Status**: Stable
- **Description**: Automatic reactivation on timeout (TV SDK method)
- **Key Capabilities**:
  - `reactivate_verification()` extends window at no cost
  - Called automatically in timeout handler
  - Fallback to report if reactivation fails
  - Prevents wasted report calls
- **Technical**: [TV SDK Correctness](../engineering/STABILITY_PASS_NOV1.md)
- **Cost**: Free (no repurchase)

---

### 💳 Billing & Payments (6 Features)

#### Paystack Payment Integration — ✅ Stable
- **Version**: 4.2.0+
- **Status**: Stable
- **Description**: Card payment processing with Paystack
- **Key Capabilities**:
  - Credit card acceptance (Visa, Mastercard, etc.)
  - Secure tokenization
  - 3D Secure support
  - Automatic billing on tier upgrade
  - Webhook handling for payment confirmations
- **Current integration**: Paystack Checkout/card collection; the inspected payment service currently submits NGN charges after converting the wallet's USD-denominated deposit amount using `settings.ngn_usd_rate`
- **Provider fees**: Paystack calculates and applies its own transaction fees under the merchant account's fee-bearer/settlement configuration. NAMASKAH must not add a separate transfer/processing surcharge or deduct the same provider fee again from wallet credit.
- **Minimum funding**: No universal $5 platform minimum is intended. The server must mirror the actual Paystack collection minimum for the request currency/channel and the merchant account. The current hardcoded $5 schema/UI rule is tracked for correction in [the wallet funding and single-purchase task](../engineering/SINGLE_VERIFICATION_PURCHASE_AND_WALLET_FUNDING_TASK.md).
- **API currency note**: The current service sends NGN minor units; a USD card route is not established merely by Paystack supporting USD in selected markets. Confirm account enablement before exposing it.
- **Other providers**: Flutterwave is not currently integrated in this repository.
- **API Endpoints**:
  - `POST /api/payments/initialize`
  - `POST /api/payments/verify/{reference}`
  - `POST /api/webhook/paystack`

#### Cryptocurrency Wallet Deposits — ⚠️ Implemented, settlement reviewed manually
- **Assets**: BTC, ETH, SOL, LTC (only when the corresponding deposit address is configured)
- **Flow**: Create a pending crypto intent, submit transaction details, then admin reviews and approves/cancels settlement
- **Important limitation**: The current crypto intent endpoint validates a positive amount but does not enforce a configured per-asset/network minimum. The wallet UI's existing $5 hint is not a substitute for server-side validation.
- **Funding minimum**: Must be defined per asset/network and operational settlement policy; do not inherit Paystack's card/NGN minimum.
- **Flutterwave**: Not integrated in this repository and must not be presented as an available payment option.

#### Tiered Subscription System — ✅ Stable
- **Version**: 4.0.0+
- **Status**: Stable
- **Description**: 3-tier subscription model with feature gating
- **Key Capabilities**:
  - **Basic**: Limited verifications, no webhooks
  - **Pro**: 500/month verifications, webhooks, analytics
  - **Enterprise**: Unlimited, priority support, custom billing
  - Automatic downgrade on refund/insufficient balance
  - Upgrade mid-cycle with prorated billing
  - Annual billing option (discount applied)
- **Data Model**: `app/models/subscription_tier.py`
- **API Endpoints**:
  - `GET /api/tiers`
  - `POST /api/tiers/{tier_id}/upgrade`
  - `POST /api/tiers/{tier_id}/downgrade`

#### Billing History & Invoices — ✅ Stable
- **Version**: 4.8.0+
- **Status**: Stable
- **Description**: Transaction history with PDF invoice generation
- **Key Capabilities**:
  - Transaction listing (deposit, verification, refund, subscription)
  - Status tracking (completed, pending, failed)
  - Advanced filtering (type, date range, status)
  - PDF invoice download
  - CSV export
  - Invoice numbers (INV-XXXXXXXX)
- **Summary Stats**: Total spent, monthly, avg transaction
- **Pagination**: 20 items/page
- **Technical**: [Billing History Feature](BILLING_HISTORY.md)
- **API Endpoints**:
  - `GET /api/billing/summary`
  - `GET /api/billing/history`
  - `GET /api/billing/invoices/{id}`

#### Auto-Refund System — ✅ Stable
- **Version**: 4.5.0+
- **Status**: Stable
- **Description**: Automatic refund processing on failure
- **Key Capabilities**:
  - Refund on timeout (10+ min no SMS)
  - Refund on carrier rejection
  - Refund on user request
  - 24h refund processing window
  - Refund audit trail
  - Prevents double-refunds (idempotency)
- **Status**: Can check `is_refundable` on verification object
- **Technical**: [Refund Logic Verified](../knowledge/REFUND_LOGIC_VERIFIED.md)
- **Worker**: `app/services/auto_refund_service.py`

#### Usage Quotas — ✅ Stable
- **Version**: 4.8.0+
- **Status**: Stable
- **Description**: Per-tier usage limits with hard enforcement
- **Key Capabilities**:
  - SMS verification quota (monthly, tier-based)
  - API request quota (daily)
  - Webhooks quota (count)
  - Voice verification quota (monthly)
  - Number rentals quota (count)
  - API keys quota (count)
  - Hard limit enforcement (request rejected if quota exceeded)
  - Quota reset on calendar month boundary (UTC)
  - 30-day historical usage chart
  - Usage alerts (75%, 90% thresholds)
- **Dashboard**: Real-time refresh every 60s
- **Technical**: [Usage Quotas Feature](USAGE_QUOTAS.md)
- **API Endpoints**:
  - `GET /api/quotas/current`
  - `GET /api/quotas/history`

#### Revenue Reporting — ✅ Stable
- **Version**: 4.6.0+
- **Status**: Stable
- **Description**: Platform revenue tracking and admin reporting
- **Key Capabilities**:
  - Daily/weekly/monthly revenue summaries
  - Per-user revenue breakdown
  - Churn rate calculation
  - ARPU (average revenue per user)
  - Refund rate tracking
  - Export to CSV
- **Data Model**: Computed from transaction ledger
- **Admin Only**: Dashboard in admin panel
- **API Endpoints**:
  - `GET /api/admin/revenue/summary`
  - `GET /api/admin/revenue/breakdown`

---

### 📊 Analytics & Reporting (4 Features)

#### Custom Report Builder — ✅ Stable
- **Version**: 4.6.0+
- **Status**: Stable
- **Description**: Flexible report builder for admins (metrics, grouping, filters)
- **Key Capabilities**:
  - **Metrics**: Verifications, Revenue, Refunds, Users
  - **Group By**: Day, Week, Month, Service, Country, Tier
  - **Filters**: Service, Country, User Tier
  - **Export**: CSV, PDF, JSON
  - **Saved Reports**: Create and re-run reports
  - **Date Range**: Flexible start/end date
- **UI**: Report builder modal + preview modal
- **Technical**: [Advanced Analytics Feature](ADVANCED_ANALYTICS_CUSTOM_REPORTS.md)
- **API Endpoints**:
  - `POST /api/reports/custom`
  - `GET /api/reports/saved`
  - `GET /api/reports/{id}/execute`

#### Usage Analytics Dashboard — ✅ Stable
- **Version**: 4.5.0+
- **Status**: Stable
- **Description**: User dashboard showing personal SMS/API usage
- **Key Capabilities**:
  - SMS sent count
  - Success rate (%)
  - Cost breakdown by country
  - Peak usage times (chart)
  - Service popularity breakdown
  - 30-day history with daily granularity
- **Real-Time**: Updates every 60 seconds
- **UI**: Dashboard card with charts
- **API Endpoints**:
  - `GET /api/analytics/dashboard`
  - `GET /api/analytics/usage-history`

#### Advanced Metrics Export — ✅ Stable
- **Version**: 4.7.0+
- **Status**: Stable
- **Description**: Export detailed metrics for external analysis
- **Key Capabilities**:
  - CSV export with all fields
  - JSON API for BI tools
  - Scheduled exports (email delivery)
  - Custom field selection
  - Date range filtering
- **API Endpoints**:
  - `GET /api/analytics/export`
  - `POST /api/analytics/schedules`

#### Real-Time Activity Logs — ✅ Stable
- **Version**: 4.3.0+
- **Status**: Stable
- **Description**: Audit trail of all platform activity
- **Key Capabilities**:
  - All API calls logged (input/output/status)
  - User actions logged
  - Admin actions logged separately
  - Searchable by user/action/date
  - Retention: 90 days
  - Admin dashboard viewer
- **API Endpoints**:
  - `GET /api/admin/activity-logs`
  - `GET /api/admin/activity-logs/search`

---

### 👥 User Management & Compliance (8 Features)

#### User Management Admin Panel — ✅ Stable
- **Version**: 4.1.0+
- **Status**: Stable
- **Description**: Admin controls for user accounts
- **Key Capabilities**:
  - User list with search/filter
  - User detail view (account info, tier, balance, activity)
  - Suspend/unsuspend user
  - Terminate account permanently
  - Force password reset
  - View user activity timeline
  - Bulk actions
- **UI**: Tabbed modal with info/activity/actions
- **Technical**: [User Management Feature](USER_MANAGEMENT_ACTIVITY_TIMELINE.md)
- **API Endpoints**:
  - `GET /api/admin/users`
  - `GET /api/admin/users/{id}`
  - `POST /api/admin/users/{id}/suspend`
  - `DELETE /api/admin/users/{id}`

#### User Activity Timeline — ✅ Stable
- **Version**: 4.8.5+
- **Status**: Stable
- **Description**: Detailed activity log per user (logins, verifications, payments, tier changes)
- **Key Capabilities**:
  - Filter by action type (login, verification, payment, tier_change, admin_action)
  - Filter by date range
  - Export to CSV
  - Relative timestamps ("2h ago", "3d ago")
  - Color-coded timeline markers
  - Full activity history (never purged)
- **Data Sources**: Audit logs, verifications, transactions
- **UI**: Tab in user detail modal
- **Technical**: [User Activity Timeline Feature](USER_MANAGEMENT_ACTIVITY_TIMELINE.md)
- **API Endpoints**:
  - `GET /api/admin/users/{id}/activity`
  - `GET /api/admin/users/{id}/activity/export`

#### Role-Based Access Control (RBAC) — ✅ Stable
- **Version**: 4.1.0+
- **Status**: Stable
- **Description**: Fine-grained permission system
- **Key Capabilities**:
  - **Admin**: Full platform access
  - **Moderator**: User support, dispute resolution
  - **Analyst**: Read-only analytics
  - **Support**: Ticket management, user assist
  - Custom permissions per role
  - Invite team members
- **Data Model**: `app/models/role.py`
- **API Endpoints**:
  - `GET /api/admin/roles`
  - `POST /api/admin/users/{id}/roles`

#### GDPR Compliance Tools — ✅ Stable
- **Version**: 4.7.0+
- **Status**: Stable
- **Description**: Data export, deletion, and consent management
- **Key Capabilities**:
  - **Data Export**: User can download all personal data (JSON/CSV)
  - **Right to Deletion**: 30-day grace period before purge
  - **Consent Management**: Track marketing, analytics, data processing consent
  - **Admin Dashboard**: View all GDPR requests, process manually
  - **Audit Trail**: All deletion/export logged
  - **Encryption**: Sensitive data encrypted at rest
- **Admin Dashboard**: Tabs for exports, deletions, consent, audit logs
- **Technical**: [GDPR Compliance Feature](COMPLIANCE_GDPR_CHECKER.md)
- **API Endpoints**:
  - `POST /api/privacy/export`
  - `POST /api/privacy/delete`
  - `GET /api/privacy/consent`

#### KYC Verification — ✅ Stable
- **Version**: 4.4.0+
- **Status**: Stable
- **Description**: Know-Your-Customer identity verification
- **Key Capabilities**:
  - Document upload (ID, proof of address)
  - Multi-document support
  - Admin document viewer (zoom, download)
  - Manual verification workflow
  - Decision tracking (approved/rejected/pending)
  - Rejection reason templates
  - 15-day re-submit window after rejection
- **Admin UI**: Tabs for profile info, documents, decision
- **Document Viewer**: Full-screen modal with zoom/download
- **Technical**: [KYC Document Viewer Feature](KYC_DOCUMENT_VIEWER.md)
- **API Endpoints**:
  - `POST /api/kyc/submit`
  - `GET /api/kyc/status`
  - `GET /api/admin/kyc/{id}/documents`
  - `POST /api/admin/kyc/{id}/decision`

#### Disputes & Chargeback Management — ✅ Stable
- **Version**: 4.7.0+
- **Status**: Stable
- **Description**: User dispute filing with comments and attachments
- **Key Capabilities**:
  - User can file dispute on any transaction
  - Admin comments (private, only admin visible)
  - User comments visible to both
  - Attachment upload (images, PDF, 5MB limit)
  - Status tracking (open, investigating, resolved, closed)
  - Admin dashboard with filters
  - Escalation to payment provider if needed
- **UI**: Tabbed modal (details, comments, attachments)
- **Technical**: [Disputes Feature](DISPUTES_COMMENTS_ATTACHMENTS.md)
- **API Endpoints**:
  - `POST /api/disputes`
  - `GET /api/disputes`
  - `POST /api/disputes/{id}/comments`
  - `POST /api/disputes/{id}/attachments`

#### Contact & Support Tickets — ✅ Stable
- **Version**: 4.1.0+
- **Status**: Stable
- **Description**: User support contact form + ticket tracking
- **Key Capabilities**:
  - Contact form with subject/message
  - File attachments (5MB limit)
  - Auto-email to support
  - Persistence to contact_submissions table
  - Admin dashboard for ticket tracking
  - Email forwarding configuration
  - Delivery status tracking (pending/sent/failed)
  - HTML escaping on user input
- **Email**: Support receives HTML-safe email
- **Technical**: [Email System Hardening](../engineering/email-system-hardening/README.md)
- **API Endpoints**:
  - `POST /api/contact`
  - `GET /api/admin/contact-submissions`

---

### 📧 Email & Notifications (5 Features)

#### Email System with Preference Management — ✅ Stable
- **Version**: 4.9.0+ (Hardened Nov 2026)
- **Status**: Stable
- **Description**: 20 email templates with preference-based suppression
- **Key Capabilities**:
  - **Templates**: Password reset, verification, refund, payment receipt, billing alerts, security alerts, announcements (20 total)
  - **Classification**: 6 email classes (security, billing, marketing, verification, transactional, outbound)
  - **Preferences**: Users can opt-out of marketing/analytics emails (security/transactional never suppressible)
  - **Preference Policy**: `can_send()` checks real data before dispatch
  - **Outbox Durability**: All emails in queue with idempotency keys (no duplicates)
  - **Retry Logic**: Exponential backoff, 3 attempts, dead-letter on failure
  - **Provider Fallback**: Resend primary, SMTP fallback
- **Admin Dashboard**: Email stats, delivery status, resend failures
- **Technical**: [Email System Hardening](../engineering/email-system-hardening/README.md) | 30 unit tests
- **API Endpoints**:
  - `GET /api/notifications/email/preferences`
  - `PUT /api/notifications/email/preferences`

#### WebSocket Real-Time Notifications — ✅ Stable
- **Version**: 4.3.0+
- **Status**: Stable
- **Description**: Browser push notifications for verification status
- **Key Capabilities**:
  - WebSocket connection per user
  - Event types: `purchase_started`, `purchase_complete`, `purchase_healed`, `purchase_failed`, `verification_timeout`, `still_waiting`, `refund_processed`
  - Automatic reconnect on disconnect
  - Message queuing (no loss on disconnect)
  - Compression support (reduce bandwidth)
  - Per-verification tracking
- **UI**: Toast notifications in browser
- **Technical**: [K-003: Purchase Healed Resume](../status/ACTIVE_SPRINT.md#k-003-purchase-healed-websocket)
- **WebSocket Endpoint**: `/ws/notifications`

#### Notification Categories & Preferences — ✅ Stable
- **Version**: 4.8.0+
- **Status**: Stable
- **Description**: User can customize notification preferences by category
- **Key Capabilities**:
  - **Categories**: Marketing, Billing, Security, Notifications
  - **Delivery Methods**: Email, In-App, SMS
  - **Enable/Disable**: Toggle per category per method
  - **Preferences Stored**: User settings table
  - **Default**: Transactional always on, marketing opt-in
  - **Admin Override**: Can force categories for critical alerts
- **UI**: Settings page with toggle grid
- **API Endpoints**:
  - `GET /api/notifications/categories`
  - `PUT /api/notifications/categories/{category}`

#### Telegram Bot Integration — ✅ Stable (E2E Pending)
- **Version**: 4.9.5+ (Added Nov 2026)
- **Status**: Code Complete (E2E verification pending)
- **Description**: Forward SMS verification codes to Telegram
- **Key Capabilities**:
  - **Bot**: @vrenum_sms_bot on Telegram
  - **Connection**: One-time token linking (`/start <token>`)
  - **Token Expiry**: 10 minutes (auto-delete after use)
  - **Forwarding**: SMS codes delivered to Telegram chat in real-time
  - **Status Check**: `/status` command shows connection status
  - **Disconnect**: `/disconnect` removes link
  - **Settings Page**: `https://vrenum.app/telegram` shows connection status
- **Dark Theme**: Settings page fully styled for dark mode
- **Technical**: [Telegram Acceptance Criteria](TELEGRAM_ACCEPTANCE_CRITERIA.md)
- **API Endpoints**:
  - `POST /api/telegram/webhook` (Telegram → vrenum)
  - `POST /api/auth/telegram/token` (Generate link token)

#### Email Outbox Worker — ✅ Stable
- **Version**: 4.9.0+
- **Status**: Stable
- **Description**: Background worker for reliable email delivery
- **Key Capabilities**:
  - **Polling**: Supervisory queue polling with `skip_locked=True`
  - **Idempotency**: Duplicate prevention via idempotency keys
  - **Backoff**: Exponential retry strategy (3 attempts)
  - **Lease**: Distributed lock prevents parallel processing
  - **Recovery**: Automatic recovery of expired leases
  - **Dead-Letter**: Failed emails marked `failed_permanent` (investigated manually)
  - **Uptime**: Integrated into lifespan.py startup
- **Guarantees**: Exactly-once delivery semantics
- **Technical**: [Email System Hardening](../engineering/email-system-hardening/README.md)
- **Worker**: `app/services/email_outbox_worker.py`

---

### 🎨 Whitelabel & Customization (4 Features)

#### Custom Domain Hosting — ✅ Stable
- **Version**: 4.5.0+
- **Status**: Stable
- **Description**: Host SMS verification service on custom branded domains
- **Key Capabilities**:
  - Custom domain registration (unlimited)
  - DNS verification (TXT record, meta tag, file upload)
  - Automatic SSL certificate provisioning
  - Domain health monitoring
  - Multiple domains per account
- **Configuration**: Domain validation, SSL status tracking, active/inactive toggle
- **API Endpoints**:
  - `POST /api/whitelabel/setup` — Register custom domain
  - `GET /api/whitelabel/config` — Get configuration
  - `GET /api/whitelabel/verify-instructions` — Get DNS verification steps
  - `GET /api/whitelabel/domains` — List all domains
  - `DELETE /api/whitelabel/domains/{id}` — Remove domain

#### Custom Branding & Styling — ✅ Stable
- **Version**: 4.5.0+
- **Status**: Stable
- **Description**: Customize platform appearance with logo, colors, fonts
- **Key Capabilities**:
  - Logo & favicon upload
  - Primary, secondary, accent color customization
  - Font family selection
  - Company name & support contact info
  - Support URL configuration
  - Per-user branding (multi-tenant)
- **UI**: Injected via WhitelabelMiddleware
- **API Endpoints**:
  - `PUT /api/whitelabel/branding` — Update branding
  - `GET /api/whitelabel/branding` — Get current branding

#### Custom Email Templates — ✅ Stable
- **Version**: 4.5.0+
- **Status**: Stable
- **Description**: Override default email templates with custom content
- **Key Capabilities**:
  - Custom HTML/text email templates
  - Per-template-type customization (welcome, verification, payment, etc.)
  - Version history (rollback capability)
  - Template testing (send test emails)
  - Analytics per template (sent, opened, clicked, bounced counts)
  - Active/inactive toggle per template
- **Templates Supported**: Welcome, verification, payment, refund, billing alerts, security alerts
- **API Endpoints**:
  - `GET /api/whitelabel/email-templates` — List templates
  - `POST /api/whitelabel/email-templates` — Create/update template
  - `GET /api/whitelabel/email-templates/{id}/versions` — Template history
  - `POST /api/whitelabel/email-templates/{id}/revert` — Rollback version
  - `POST /api/whitelabel/email-templates/{id}/test` — Send test email
  - `GET /api/whitelabel/email-templates/{id}/analytics` — Template performance

#### Tenant Domain Resolution — ✅ Stable
- **Version**: 4.5.0+
- **Status**: Stable
- **Description**: Automatic tenant identification via custom domain routing
- **Key Capabilities**:
  - Domain-based tenant resolution (WhitelabelMiddleware)
  - Request state injection with branding context
  - Response CSS injection for custom styling
  - Fallback to platform domain if not custom domain
  - Multi-tenant support (unlimited customers)
  - Zero latency impact (cached branding lookups)
- **Technical**: Middleware-based tenant identification, automatic branding application
- **Performance**: <1ms per request (cached)

---

### 📈 Admin Dashboard & Operations (3 Features)

#### Admin Dashboard Overview — ✅ Stable
- **Version**: 4.3.0+
- **Status**: Stable
- **Description**: Platform health & metrics at a glance
- **Key Capabilities**:
  - **KPIs**: Active users, revenue (today/month), SMS sent, success rate
  - **Charts**: Daily revenue trend, SMS success rate, top services
  - **Alerts**: System health, failed jobs, quota issues
  - **Quick Actions**: User search, dispute view, ticket list
  - **Cache Status**: Redis health, DB connections
- **Refresh**: Auto-refresh every 2 minutes
- **API Endpoints**:
  - `GET /api/admin/dashboard`
  - `GET /api/admin/health`

#### System Monitoring — ✅ Stable
- **Version**: 4.0.0+
- **Status**: Stable
- **Description**: Infrastructure and service health monitoring
- **Key Capabilities**:
  - **Database**: Connection pool health, query performance
  - **Redis**: Key count, memory usage, hit rate
  - **API**: Response times (p50, p95, p99), error rates
  - **Background Jobs**: Stock monitor, polling, email outbox
  - **External Services**: TextVerified, Paystack, Resend status
  - **Logs**: Centralized logging with Sentry integration
- **Alerting**: Slack notifications on critical failures
- **API Endpoints**:
  - `GET /api/admin/monitoring`
  - `GET /api/admin/services/health`

#### Stock Monitor Background Job — ✅ Stable
- **Version**: 4.9.9+ (Optimized Nov 3, 2026)
- **Status**: Stable
- **Description**: Automatic SMS service availability refresh
- **Key Capabilities**:
  - **Interval**: 90-second refresh (always warm before 120s TTL)
  - **Optimization**: 97% fewer Redis calls (2351 → 82)
  - **Popular Services**: Prioritized (30 services priced first)
  - **Non-Blocking**: Prices fetched in background (doesn't block requests)
  - **Price-Based Availability**: price > 0 = available, price = 0 = unavailable, price = null = unknown
  - **Startup Warmup**: Pre-warms cache on lifespan startup
- **Performance**: <100ms per refresh cycle
- **Technical**: [Purchase Flow Overhaul](../status/ACTIVE_SPRINT.md#purchase-flow-overhaul-499---november-3-2026)
- **Worker**: `app/services/stock_monitor.py`

---

## 🏆 Feature Maturity Status

### ✅ Production Ready (Stable)
All 32 features listed above are **production-ready** with:
- ✅ Full test coverage (unit + integration)
- ✅ Security hardening completed
- ✅ Performance optimized
- ✅ Documentation available
- ✅ 90+ days in production

### 🟡 Beta/In Progress
- **Telegram Integration**: Code complete, E2E acceptance testing pending (see [Telegram Acceptance Criteria](TELEGRAM_ACCEPTANCE_CRITERIA.md))

### 🔴 Planned (Future)
- Advanced machine learning fraud detection
- API webhook redesign (v2)
- GraphQL API layer
- Mobile app (iOS/Android)

---

## 📊 Feature Distribution by Category

```
Authentication & Security       5 features
SMS Verification                8 features
Billing & Payments              6 features
Analytics & Reporting           4 features
User Management & Compliance    8 features
Email & Notifications           5 features
Whitelabel & Customization      4 features
Admin & Operations              3 features
─────────────────────────────
TOTAL                          36 features (Stable)
```

---

## 🔗 Related Documentation

### For Developers
- [README.md](../../README.md) — Architecture & quick start
- [docs/engineering/TESTING_STRATEGY.md](../engineering/TESTING_STRATEGY.md) — Test coverage requirements
- [docs/knowledge/SMS_LOGIC.md](../knowledge/SMS_LOGIC.md) — SMS verification flow
- [VRENUM_API_CONTRACT.md](../engineering/VRENUM_API_CONTRACT.md) — API specifications

### For Operations
- [docs/deployment/DEPLOYMENT_BEST_PRACTICES.md](../deployment/DEPLOYMENT_BEST_PRACTICES.md) — Deployment guide
- [docs/operations/MONITORING.md](../operations/MONITORING.md) — Monitoring setup
- [docs/status/PLATFORM_STATUS.md](../status/PLATFORM_STATUS.md) — Current status

### For Business/Marketing
- [docs/business/PRICING_REFERENCE.md](../business/PRICING_REFERENCE.md) — Pricing details
- [docs/business/PROJECT_VISION.md](../business/PROJECT_VISION.md) — Product roadmap
- [FEATURES_ARCHITECTURE.md](./FEATURES_ARCHITECTURE.md) — Visual feature map (Mermaid)

### Changelog
- [CHANGELOG.md](../../CHANGELOG.md) — Release history and changes by version

---

## 📝 Maintenance

**Last Updated**: November 29, 2026
**Next Review**: December 29, 2026
**Maintained By**: Engineering Team

When shipping a new feature:
1. Add entry to FEATURES.md with version, status, capabilities
2. Update FEATURES_ARCHITECTURE.md (Mermaid) if adding a new category
3. Add release notes to CHANGELOG.md
4. Update FEATURES.md version bump date

---

**Public**: This document is shared publicly as the authoritative feature list.
