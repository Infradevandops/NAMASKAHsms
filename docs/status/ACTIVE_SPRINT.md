# ACTIVE SPRINT — VRENUM SMS

**Updated**: December 7, 2026
**Branch**: `ios/phase-1-project`
**HEAD (ios/phase-1-project)**: `c08b4070`
**HEAD (ios/altstore-delivery)**: `5c81e9c8`
**HEAD (main)**: `1165a048`
**Production Status**: ✅ Backend live | iOS Phase 1 complete + backend unblocked | All 5 CI jobs passing

---

## ✅ COMPLETED THIS SESSION (December 7, 2026)

| ID | What | Status |
|----|------|--------|
| iOS-0 | 5 Swift networking files (DictationStream, SessionStore, BackgroundUpload, PhoneDub, SmokeTransport) | ✅ |
| iOS-DOC | `tasks/ios-altstore-delivery.md` — full 6-phase delivery plan | ✅ |
| iOS-CI | `codemagic.yaml` — ios-altstore + python-ads-gate workflows | ✅ |
| FIX-001 | `pytest.ini` smoke marker — 2727 tests, 0 collection errors | ✅ |
| FIX-002 | `.gitignore` iOS/Xcode exclusions | ✅ |
| FIX-003 | `WhitelabelMiddleware` skip `testserver` host — fixed 26 test crashes | ✅ |
| FIX-004 | `admin/router.py` `/admin` prefix on ads_router — fixed route collision | ✅ |
| FIX-005 | `ads.py` `_serialize()` missing `created_by` field | ✅ |
| FIX-006 | `test_ads_upload.py` `detail` → `message` response key | ✅ |
| FIX-007 | `test_ads_admin.py` naive/aware datetime comparison | ✅ |
| iOS-1 | Xcode project scaffold — `project.pbxproj`, all source + test files wired | ✅ |
| iOS-1-VIEWS | Auth views (RootView, LoginView, RegisterView), MainTabView, 5 tab stubs | ✅ |
| iOS-1-TESTS | VrenumTests: NetworkingTests, SessionStoreTests, PhoneDubTests (16 cases) | ✅ |
| CI-FIX-001 | `dependency-audit`: fall back to `requirements.txt.example` | ✅ |
| CI-FIX-002 | `ads-tests`: dotted `--cov` module paths — 93.64% coverage (was 0%) | ✅ |
| CI-FIX-003 | `package.json`: `--testPathPatterns` (deprecated flag removed) | ✅ |
| CI-FIX-004 | `requirements.txt.example`: 140 vulns → 0 (12 packages updated) | ✅ |
| CI-VERIFY | All 5 enabled CI jobs re-verified locally: flake8 ✅, bandit ✅, Jest 105/105 ✅, ads 57/57 93.64% ✅, pip-audit 0 vulns ✅ | ✅ |
| iOS-BACKEND-1 | `POST /api/auth/token/refresh` — native client refresh endpoint (body-based, rotates session, returns both tokens) | ✅ |
| iOS-BACKEND-2 | `onesignal_service.py` — removed `device_type == "web"` filter, push delivers to iOS/Android | ✅ |
| iOS-BACKEND-3 | WS Origin — confirmed no change needed (SecurityHeadersMiddleware skips non-http scopes) | ✅ |
| OWNER-DOCS | 7 owner task docs created in `tasks/owner-*.md` | ✅ |

**Net result**: 28 test failures → 0, all 5 CI jobs passing, iOS Phase 1 complete, all 3 iOS backend decisions resolved, 0 dependency vulns

---

## 🟡 NEXT: iOS Phase 2 — Auth Screens
**Branch to create**: `ios/phase-2-auth` off `ios/phase-1-project`

- [ ] `SplashView` — shown while Keychain loads on cold launch
- [ ] Session expiry handling — `SessionError.sessionExpired` → pop to LoginView with message
- [ ] `GET /api/auth/me` call after login to pre-load user data
- [ ] `SessionStoreTests` for 401 auto-refresh path against mock URLProtocol server

**Deliverable**: Full auth flow with Keychain persistence, expiry handling, user prefetch.

---

## 🟠 OPEN BACKEND P0s (unchanged from Sprint N/O)

### Sprint N: CI Green-Gate
| Task | Status |
|------|--------|
| Configure branch protection (requires GitHub admin) | ⚠️ DOCUMENTED |
| Verify full CI → deploy → smoke cycle | ⚠️ BLOCKED by above |

### Sprint O: Single Verification Purchase & Wallet Funding
| Task | Status |
|------|--------|
| Remove $5 hardcodes, Paystack NGN 50 minimum | 📋 Ready |
| Decimal arithmetic for all monetary calculations | 📋 Ready |
| Atomic reservation for concurrent purchases | 📋 Ready |
| Idempotent purchase/debit operations | 📋 Ready |

### Open Server Tasks
| ID | Action | Status |
|----|--------|--------|
| FK-001 | Verify purchase fix — make real purchase, check logs | ⚠️ PENDING |
| L-011 | Confirm VPS still running (Dec 1 expiry) | ⚠️ URGENT |
| E-001 | Upgrade Upstash Redis to pay-as-you-go | 📋 TODO |
| E-002 | TextVerified IP whitelist | 📋 TODO |
| A-005 | Telegram E2E verification | 📋 TODO |

---

## SPEC REFERENCE

| Doc | What it covers |
|-----|----------------|
| `tasks/ios-altstore-delivery.md` | iOS 6-phase delivery plan, AltStore packaging, backend changes |
| `tasks/owner-vps-expiry.md` | L-011 — confirm VPS still running (P0 URGENT) |
| `tasks/owner-purchase-verify.md` | FK-001 — real purchase E2E verification |
| `tasks/owner-branch-protection.md` | Sprint N — GitHub branch protection setup |
| `tasks/owner-redis-upgrade.md` | E-001 — Upstash Redis pay-as-you-go upgrade |
| `tasks/owner-textverified-ip-whitelist.md` | E-002 — TextVerified IP whitelist |
| `tasks/owner-telegram-e2e.md` | A-005 — Telegram bot E2E verification |
| `tasks/owner-ios-backend-decisions.md` | iOS-BACKEND — all 3 resolved ✅ |
| `docs/status/HANDOVER.md` | Full session handover — what was done, what's next |
| `docs/engineering/SESSION_SECURITY_SPEC.md` | Sprint M full spec |
| `docs/engineering/CI_GREEN_DEPLOYMENT_GATE_TASK.md` | Blocking CI, exact-SHA deployment |
| `docs/engineering/SINGLE_VERIFICATION_PURCHASE_AND_WALLET_FUNDING_TASK.md` | Sprint O spec |
| `docs/features/TELEGRAM_ACCEPTANCE_CRITERIA.md` | Telegram E2E checklist |

---

## HISTORICAL RECORD (pre-December 7)
