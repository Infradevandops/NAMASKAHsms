# Vrenum Project Status & Roadmap

**Version**: 4.9.0
**Last Updated**: December 7, 2026
**Branch**: `ios/altstore-delivery`
**Status**: Backend Production Ready ✅ | iOS Phase 0/6 Complete ✅

---

## Current State

### Backend (main branch)
- Production live at vrenum.app
- 2727 Python tests collecting cleanly (0 errors)
- 105 frontend Jest tests passing
- All pre-commit hooks passing

### iOS (ios/altstore-delivery branch)
- Phase 0 complete: 5 Swift networking files
- Task doc: `tasks/ios-altstore-delivery.md`
- CI: `codemagic.yaml` with ios-altstore + python-ads-gate workflows
- Phase 1 next: Xcode project scaffold

---

## iOS Phase Tracker

| Phase | Description | Status |
|-------|-------------|--------|
| 0 | 5 networking Swift files | ✅ Done |
| — | Repo hygiene + docs + codemagic.yaml | ✅ Done |
| 1 | Xcode project scaffold | ⏳ Next |
| 2 | Auth screens | ⏳ Pending |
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
| Pre-commit | 9/9 hooks passing |
