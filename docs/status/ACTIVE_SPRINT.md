# ACTIVE SPRINT — VRENUM SMS

**Updated**: November 30, 2026 — CI gate implementation pass and P1 blockers recorded
**HEAD (main)**: `9e8842af` (CI Gate workflow and exact-SHA deployment gate updates; full verification pending)
**Production Status**: ✅ All Sprint M tasks LIVE on vm800zlhy
**Authority**: Single actionable task list. `MASTER_TASKS.md` is historical record.

---

## 🔴 P0 BLOCKER — FK-001

**Status**: Purchase FK fix deployed but NOT verified with real purchase
- **Action**: Make test purchase on www.vrenum.app/verify
- **Check**: Logs show "Ledger Synced" with no ForeignKeyViolation
- **Blocking**: Any further deployment

---

## SPRINT M — Session Security Hardening
**Branch**: `feature/session-security` → PR #136 → `main` ✅ MERGED
**Production**: ✅ LIVE on vm800zlhy (verified Nov 28 21:31 UTC)
**Tests**: 20/20 passing, CI job `session-security` active
**Spec**: `docs/engineering/SESSION_SECURITY_SPEC.md`
**Status**: ✅ COMPLETE — ALL TASKS LIVE IN PRODUCTION

| ID | Priority | Issue | File | Status | Live |
|----|----------|-------|------|--------|------|
| M-001 | P1 | Shorten access token from 24h → 15min | `app/core/config.py` | ✅ | ✅ LIVE |
| M-002 | P1 | Move refresh token to HttpOnly cookie (not response body) | `app/api/auth_routes.py` | ✅ | ✅ LIVE |
| M-003 | P1 | Make refresh token opaque (`secrets.token_urlsafe`) + wire `session_manager.create_session()` | `app/api/auth_routes.py`, `app/core/session_manager.py` | ✅ | ✅ LIVE |
| M-004 | P1 | Add `POST /api/auth/refresh` endpoint — reads HttpOnly cookie, issues new access token | `app/api/auth_routes.py` | ✅ | ✅ LIVE |
| M-005 | P1 | Fix logout-all: store timestamp in Redis, compare against `iat` (not block-all) | `app/services/auth_service.py` | ✅ | ✅ LIVE |
| M-006 | P1 | Fix `app/api/core/auth.py` logout — must call `revoke_token()`, not just delete cookie | `app/api/core/auth.py` | ✅ | ✅ LIVE |
| M-007 | P2 | Remove duplicate login in `app/api/core/auth.py` — consolidate to `auth_routes.py` | `app/api/core/auth.py` | 📋 | 📋 DEFERRED |
| M-008 | P2 | Enforce `session_timeout` (1h idle) via Redis — update `last_active:{user_id}` on each request | `app/core/dependencies.py` | ✅ | ✅ LIVE |
| M-009 | P1 | Write tests: `tests/unit/test_session_security.py` (token TTL, refresh cookie, logout-all fix, idle timeout) | `tests/unit/test_session_security.py` | ✅ 20/20 passing | ✅ LIVE |
| M-010 | P1 | Add `session-security` CI job (blocking, no `continue-on-error`) running M-009 | `.github/workflows/ci.yml` | ✅ | ✅ LIVE |

---

## ✅ COMPLETED THIS SESSION (Phase 1)

| ID | What | Status |
|----|------|--------|
| **L-014** | Unit test hardening — 18 test failures fixed | ✅ Commit: `870dead9` |
| **PR-001** | TV gate checks after provider selection (intl fix) | ✅ Commit: `370784a6` |
| **PR-002** | US shortcut checks adapter enabled | ✅ Commit: `370784a6` |

---

## P0 — CI GREEN-GATE AND SAFE AUTO-DEPLOY

**Status**: 🟡 Partially implemented — workflow and server-side safeguards pushed; not release-ready until CI, branch ruleset and production verification pass  
**Task**: `docs/engineering/CI_GREEN_DEPLOYMENT_GATE_TASK.md`  
**Related**: `docs/engineering/SINGLE_VERIFICATION_PURCHASE_AND_WALLET_FUNDING_TASK.md`

**Implemented**
- Replaced failure-suppressed CI with blocking secrets, quality, dependency, frontend, Python, E2E, CodeQL and aggregate `CI Gate / required-checks` jobs.
- Added PostgreSQL/Redis CI services, strict migration validation, pytest-timeout, full supported Python test discovery and reliable pytest exit-code handling.
- Removed Jest's zero-tests success fallback.
- Deployment is triggered only by the completed CI Gate workflow, validates workflow ID/branch/conclusion/SHA, rejects stale main commits and deploys the exact tested SHA.
- Removed manual deployment bypass; production migration failures are blocking.
- Post-deploy smoke is read-only and fails on failed health checks.
- Added decimal-cent purchase tests, provider-aware Paystack NGN collection minimums, and fail-closed per-asset crypto minimum configuration.

**Still blocking P1 completion**
- New CI workflow has not yet demonstrated a full green run; repair any reproduced test/fixture/security failures.
- Ruleset `26335898` is active but has no required status checks configured. Add `CI Gate / required-checks` in GitHub settings; current connector access is read-only for rulesets.
- Previous Neon PostgreSQL authentication failure must be corrected in production secrets before deployment verification.
- Add the remaining `tests/e2e/test_single_verification_purchase.py` and `tests/frontend/unit/wallet-funding-recovery.test.js`.
- Automatic rollback remains intentionally disabled until migration backward-compatibility is proven and rehearsed.
- Do not mark this P0 complete or production auto-deploy safe until exact-SHA CI → deployment → read-only smoke succeeds.

## OPEN — CODE (Follow-up)
| PR-003 | P2 | Voice page: legacy JSON purchase, fixed 300s timer, HTTP polling — not on SSE/WS lifecycle | `voice_verify_modern.html`, `purchase_endpoints.py` |
| PR-004 | P2 | `sms_and_voice` accepted and priced but combined lifecycle undefined | `purchase_endpoints.py`, `sms_polling_service.py` |
| PR-005 | P2 | WebSocket manager in-process memory — multi-worker deployments lose pushes | `app/websocket/manager.py` |
| PR-006 | P2 | `expired` vs `failed` terminal state inconsistency across poller, refund, notifications, UI | multiple |

---

## OPEN — SERVER / MANUAL

| ID | Priority | Action |
|----|----------|--------|
| FK-001 | P0 | Verify purchase fix — make real purchase, check logs |
| L-002 | P1 | Cloudflare WebSocket toggle — Dashboard → Network → WebSockets → Enable |
| L-003 | P1 | OTP login E2E — trigger on live server, confirm email + JWT |
| L-007 / A-005 | P1 | Telegram E2E — connect @vrenum_sms_bot, trigger verification, confirm forwarded |
| L-011 | P1 | Confirm VPS still running — doc says Dec 1 expiry, verify or plan migration |
| L-012 | P2 | Run `alembic upgrade head` on server — 5 pending migrations (fixes BW-001, BW-004) |
| L-013 | P2 | Create S3 bucket `vrenum-backups` or update `DEPLOYMENT_BEST_PRACTICES.md` |
| E-001 | P2 | Upgrade Upstash Redis to pay-as-you-go |
| E-002 | P2 | TextVerified IP whitelist — submit server IP (from `.env.production`) |
| C-001 | P2 | Create Paystack annual plan codes (`PLAN_PRO_ANNUAL`, `PLAN_CUSTOM_ANNUAL`) |
| C-010 | P2 | Create Paystack add-on plan (`PLAN_PAYG_API_ADDON`) |

---

## OPEN — BACKGROUND WORKER ERRORS

| ID | Error | Fix | Priority |
|----|-------|-----|----------|
| BW-001 | `column number_rentals.expiry_warned_at does not exist` | Run L-012 migrations | P2 |
| BW-002 | `cannot import name 'AsyncSessionLocal'` in back_order_monitor | Already fixed in code — needs deploy | P2 |
| BW-003 | `invalid username-password pair` — orphan reconciliation Redis | Check Upstash creds in `.env.production` | P2 |
| BW-004 | `User has no attribute 'annual_renewal_at'` | Run L-012 migrations | P3 |

---

## COMPLETED THIS SESSION ✅

| ID | What | Commit |
|----|------|--------|
| L-001 | Cloudflare cache purge — `chooseMethod` fixed | manual |
| L-004 | `margin_reconciliation` timedelta | stale — file doesn't exist |
| L-005 | Credentials scrubbed from 13 archive/deployment docs | `8a6b7234` |
| L-006 | Pre-commit gitleaks hook | stale — already in `.pre-commit-config.yaml` |
| L-008 | Voice `transcribing` SSE step | `1f210d86` |
| L-009 | Reuse banner | stale — already implemented |
| L-010 | `smsAndVoiceCombo` | stale — `sms_and_voice` already in schema |
| K-001–K-008 | Verification flow fixes | `dbce48c4` |
| I-001–I-010 | Notification/WS hardening | verified correct in code |
| J-001–J-010 | Verification flow UX | `64954e79` |
| IP scrub | Server IP removed from all docs | `1f210d86` |
| HANDOVER_NOV2026.md | Deleted — all items resolved | `1f210d86` |

---

## OVERALL PROGRESS

| Sprint | Scope | Done | Open |
|--------|-------|------|------|
| A–I | All previous sprints | 93/93 | 0 |
| J | Verification flow UX | 7/7 | ✅ |
| K | Verification fixes | 8/8 | ✅ |
| I | Notification/WS hardening | 10/10 | ✅ |
| L | Doc scan findings | 13/14 | 1 (L-014) |
| M | Session security hardening | 0/10 | 10 |
| Provider gaps | Routing/lifecycle | 0/6 | 6 |
| Background workers | Non-critical errors | 2/4 | 2 (need server) |

---

## SPEC REFERENCE

| Doc | What it covers |
|-----|----------------|
| `docs/engineering/SESSION_SECURITY_SPEC.md` | Sprint M full spec + branch strategy |
| `docs/engineering/CI_GREEN_DEPLOYMENT_GATE_TASK.md` | Blocking CI, exact-SHA production deployment, smoke and rollback requirements |
| `docs/engineering/VRENUM_API_CONTRACT.md` | Public API contract |
| `docs/engineering/development/VERIFICATION_TASKS.md` | Verification system ground truth |
| `docs/features/TELEGRAM_ACCEPTANCE_CRITERIA.md` | Telegram E2E checklist (A-005) |
| `docs/status/MASTER_TASKS.md` | Historical record of all completed work |
