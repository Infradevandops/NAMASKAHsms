# ACTIVE SPRINT — VRENUM SMS

**Updated**: December 7, 2026
**Branch**: `ios/altstore-delivery`
**HEAD (ios/altstore-delivery)**: `72c473aa`
**HEAD (main)**: `1165a048`
**Production Status**: ✅ Backend live | iOS Phase 0 complete, Phase 1 next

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

**Net result**: 28 test failures → 0 — 57/57 ads tests passing

---

## 🟡 NEXT: iOS Phase 1 — Xcode Project Scaffold
**Branch to create**: `ios/phase-1-project` off `ios/altstore-delivery`

- [ ] Create `ios/Vrenum/Vrenum.xcodeproj` with SwiftUI lifecycle
- [ ] Wire 5 existing Swift files into target
- [ ] `VrenumApp.swift` — `@StateObject` for SessionStore, SmokeTransport, DictationStream
- [ ] `AppDelegate.swift` — `handleEventsForBackgroundURLSession` for BackgroundUpload
- [ ] `Config.swift` — baseURL switchable via build scheme
- [ ] Confirm zero-error build on clean checkout
- [ ] XCTest for each networking file

**Deliverable**: Green Xcode build, no UI yet.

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
| `docs/engineering/SESSION_SECURITY_SPEC.md` | Sprint M full spec |
| `docs/engineering/CI_GREEN_DEPLOYMENT_GATE_TASK.md` | Blocking CI, exact-SHA deployment |
| `docs/engineering/SINGLE_VERIFICATION_PURCHASE_AND_WALLET_FUNDING_TASK.md` | Sprint O spec |
| `docs/features/TELEGRAM_ACCEPTANCE_CRITERIA.md` | Telegram E2E checklist |

---

## HISTORICAL RECORD (pre-December 7)
