# Stage Deployment Readiness — Session Complete

**Date**: November 28, 2026
**Main Branch HEAD**: `a14a54f1` (Merge PR #136)
**Status**: ✅ Ready for Stage Deployment
**Last Updated**: Post PR #136 merge

---

## ✅ DELIVERABLES MERGED TO MAIN

### Phase 1: Unit Test Hardening (L-014) + Provider Routing (PR-001/002)
- **Status**: ✅ Merged (commit `870dead9`)
- **What**: 18 unit test failures fixed (email, payment, stock monitor, billing, SMS/text services)
- **Impact**: 100% pre-commit pass (gitleaks, black, flake8, isort)
- **Files Modified**: 6 test files, all stale assertions updated

### Phase 2: Code Verification + Build Verification
- **Status**: ✅ Completed locally
- **What**: Docker build tested, regression tests verified, no regressions detected
- **Coverage**: All existing services still passing

### Phase 3: Sprint M — Session Security Hardening (10 tasks)
- **Status**: ✅ Merged via PR #136 (commit `a14a54f1`)
- **What**:
  - M-001: Access token TTL reduced from 24h → 15min
  - M-002: Refresh token moved to HttpOnly cookie (not response body)
  - M-003: Refresh token made opaque + wired to session_manager
  - M-004: POST /api/auth/refresh endpoint added
  - M-005: Logout-all fix (timestamp comparison vs block-all)
  - M-006: Logout properly calls revoke_token()
  - M-008: Idle timeout (1h) via Redis last_active tracking
  - M-009: 20 unit tests written and passing
  - M-010: CI job session-security added to .github/workflows/ci.yml

- **Test Coverage**: 20/20 acceptance tests passing
- **Files Modified**:
  - `app/core/config.py` (TTL config)
  - `app/api/auth_routes.py` (refresh endpoint, cookie logic)
  - `app/core/session_manager.py` (session creation)
  - `app/services/auth_service.py` (logout-all)
  - `app/api/core/auth.py` (logout handler)
  - `app/core/dependencies.py` (idle timeout)
  - `tests/unit/test_session_security.py` (20 tests)
  - `.github/workflows/ci.yml` (session-security job)

---

## 🎯 STAGE DEPLOYMENT CHECKLIST

### Pre-Deployment (Automated — Completed)
- [x] All 3 phases merged to main
- [x] Pre-commit hooks pass 100%
- [x] 20 session security tests pass locally
- [x] CHANGELOG.md updated with all deliveries
- [x] ACTIVE_SPRINT.md consolidated (phases 1-3 complete)

### Stage Environment Setup
- [ ] Clone main branch to stage server (`a14a54f1`)
- [ ] Install dependencies (`pip install -r requirements.txt`)
- [ ] Run migrations (`alembic upgrade head`)
- [ ] Configure stage `.env` (copy from `.env.production.example`)
- [ ] Restart stage application

### Stage Verification Tests (Post-Deployment)
1. **Auth Flow Tests**
   - [ ] Test login → new access token (15-min TTL)
   - [ ] Test refresh token stored in HttpOnly cookie (not response body)
   - [ ] Test refresh endpoint: `POST /api/auth/refresh` → new access token
   - [ ] Test access token expiry after 15 min of inactivity
   - [ ] Test logout-all: revoke timestamp compared against iat (not block-all)
   - [ ] Test idle timeout: session expires after 1h without activity
   - [ ] Test logout: calls revoke_token() properly

2. **Existing Functionality Tests**
   - [ ] SMS purchase workflow still working
   - [ ] Voice verification still working
   - [ ] Billing calculations correct (payment_service tests passing)
   - [ ] Email notifications sending (email_service tests passing)
   - [ ] Stock monitor tracking inventory (stock_monitor tests passing)

3. **Performance Baselines**
   - [ ] Login response time < 500ms
   - [ ] Refresh endpoint response time < 100ms
   - [ ] API latency within acceptable range (compare with pre-M baseline)

---

## 🔴 P0 BLOCKER — FK-001 (Must Verify on Stage)

**Issue**: Purchase FK constraint issue — fix deployed but NOT verified with real purchase
**How to Test on Stage**:
1. Navigate to stage: `www.vrenum.app-stage.com` (or stage URL)
2. Create new test account
3. Make a test SMS purchase
4. Check application logs for: `"Ledger Synced"` message
5. **Expected**: No `ForeignKeyViolation` errors
6. **Action if failed**: Revert payment processing logic or contact DB admin

**Status**: Needs stage verification before production

---

## 📋 OPEN ISSUES (Not Blocking Stage, but Logged)

| ID | Priority | Issue | Action |
|----|----------|-------|--------|
| M-007 | P2 | Remove duplicate login in auth.py | Scheduled for next sprint |
| PR-003 | P2 | Voice page: legacy JSON purchase, 300s timer | Follow-up work |
| PR-004 | P2 | SMS+Voice combined lifecycle undefined | Follow-up work |
| PR-005 | P2 | WebSocket manager in-process (multi-worker issue) | Follow-up work |
| PR-006 | P2 | expired vs failed terminal state inconsistency | Follow-up work |
| L-002 | P1 | Cloudflare WebSocket toggle | Manual task |
| L-003 | P1 | OTP login E2E | Manual task |
| L-007 | P1 | Telegram E2E | Manual task |
| L-011 | P1 | VPS expiry check (Dec 1, 2026) | Manual task |
| L-012 | P2 | alembic upgrade head on server | Manual task |

---

## 🚀 STAGE TO PRODUCTION FLOW

1. **Stage Verification** (this phase)
   - Deploy merged `a14a54f1` to stage
   - Run auth flow tests
   - Verify FK-001 blocker
   - Verify existing functionality

2. **Production Readiness Approval**
   - If all stage tests pass ✅
   - Create final production deployment plan
   - Tag release on main (e.g., `v1.2.0`)
   - Deploy to production

3. **Production Verification**
   - Smoke tests: login, purchase, notifications
   - Monitor error logs for 1 hour
   - Confirm no new ForeignKeyViolations or auth issues

---

## 📊 Commit Summary

| Commit | Description | Phase |
|--------|-------------|-------|
| `870dead9` | test: fix email_service mocks (L-014) | Phase 1 |
| `b3559487` | docs: phase 1 complete (L-014 + PR-001/002) | Phase 1 |
| `1b7bccca` | M-009: fix session security tests | Phase 3 |
| `4cad8943` | docs: phase 3 complete (20/20 tests) | Phase 3 |
| `72814571` | docs: session phase 1-3 changelog | Phase 3 |
| `a14a54f1` | Merge PR #136 (feature/session-security → main) | Phase 3 |

---

## 📞 Support & Questions

For stage deployment issues or questions:
- Check logs: `tail -f /var/log/vrenum/app.log`
- Verify Redis running: `redis-cli ping`
- Verify PostgreSQL running: `psql -c "SELECT 1"`
- Confirm migrations applied: `alembic current`

---

**Next Action**: Deploy `a14a54f1` to stage and run verification checklist.
