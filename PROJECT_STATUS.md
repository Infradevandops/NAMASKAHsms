# Vrenum Project Status & Roadmap

**Version**: 4.9.0
**Last Updated**: December 7, 2026
**Branch**: `ios/phase-1-project`
**HEAD**: `c08b4070`
**Status**: Backend Production Ready ✅ | iOS Phase 1/6 Complete ✅ | All 5 CI Jobs Passing ✅ | 0 Dependency Vulns ✅ | iOS Backend Unblocked ✅

---

## Current State

### Backend (main branch)
- Production live at vrenum.app
- 2727 Python tests collecting cleanly (0 errors)
- 105 frontend Jest tests passing
- All pre-commit hooks passing

### iOS (ios/phase-1-project branch)
- Phase 1 complete: Xcode project, 17 source files, 16 XCTest cases, all CI jobs fixed
- Task doc: `tasks/ios-altstore-delivery.md`
- CI: `codemagic.yaml` with ios-altstore + python-ads-gate workflows
- Phase 2 next: Auth screens (SplashView, session expiry, /me prefetch) — **unblocked**, create `ios/phase-2-auth`
- Backend decisions resolved: WS origin ✅, token refresh endpoint ✅, push notifications ✅

---

## iOS Phase Tracker

| Phase | Description | Status |
|-------|-------------|--------|
| 0 | 5 networking Swift files | ✅ Done |
| — | Repo hygiene + docs + codemagic.yaml | ✅ Done |
| 1 | Xcode project scaffold | ✅ Done |
| 2 | Auth screens (SplashView, session expiry, /me prefetch) | ⏳ Next |
| 3 | Core tabs (Dashboard, Verify, Wallet, Notifications, Settings) | ⏳ Pending |
| 4 | Support / disputes / KYC uploads | ⏳ Pending |
| 5 | Advanced (OAuth, MFA, bulk verify, push notifications) | ⏳ Pending |
| 6 | AltStore packaging + device testing | ⏳ Pending |
| — | Merge to main | 🔒 Blocked until Phase 6 |

---

## Open Backend P0s

| ID | Task | Status |
|----|------|--------|
| Sprint N | Configure branch protection (GitHub admin required) | ⚠️ Documented |
| Sprint O | Single verification purchase / remove $5 hardcodes | 📋 Ready |
| FK-001 | Verify purchase fix with real purchase on production | ⚠️ Pending |
| L-011 | Confirm VPS still running (Dec 1 expiry) | ⚠️ Urgent |
| E-002 | TextVerified IP whitelist | 📋 TODO |
| A-005 | Telegram E2E verification | 📋 TODO |

---

## Test Baseline

| Suite | Result |
|-------|--------|
| Python collection | 2727 tests, 0 errors |
| Ads tests | 57/57 passing |
| Frontend Jest | 105/105 passing |
| Pre-commit | 13/13 hooks passing |
| Dependency audit | 0 vulns (requirements.txt.example + requirements-test.txt) |
