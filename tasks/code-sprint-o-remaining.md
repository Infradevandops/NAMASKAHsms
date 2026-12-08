# CODE TASK: Sprint O — Remaining Workstreams

**Branch**: `main` (or feature branch off main)
**Priority**: P1 — purchase correctness
**Status**: 📋 Ready to start
**Scope**: 3 workstreams (B, E, F)

---

## Workstream B — Insufficient Balance Recovery UI

**File**: `static/js/verification-flow.js` (modify)

### Current State
- Generic insufficient-balance toast shown
- No recovery action offered
- User stuck on verification screen

### Required Changes

1. **Replace Toast with Modal**
   - Show service name, country, capability
   - Display final server-calculated price
   - Show available balance
   - Calculate and display exact shortfall
   - Show selected funding method's minimum

2. **Add Funding Action**
   - "Add Credits" button → opens wallet funding flow
   - Preserve service selection context (service ID, country, capability, area code)
   - Store in sessionStorage with 30-min TTL

3. **Return & Refresh**
   - After funding completes, return to verification screen
   - Re-fetch service price (may have changed)
   - If price changed > 5%, ask user to confirm
   - Clear expired context after 30 min

4. **UI State Reset**
   - Clear loading spinner
   - Reset button states
   - Close any open modals
   - Cancel active SSE stream

### Test Coverage
- `test_insufficient_balance_recovery.py` (already created)
- Add frontend test: `tests/frontend/unit/insufficient-balance-recovery.test.js`

---

## Workstream E — Idempotency & Duplicate Protection

**File**: `app/api/verification/purchase_endpoints.py` (already has idempotency_key logic)

### Current State
- Idempotency key accepted in request body + header
- Cached in Redis (24h TTL)
- Checked in DB for duplicates
- Test: `test_idempotency_purchase.py` (already created)

### Required Changes

1. **Verify Idempotency Key Validation**
   - Reject reuse with different service/country/capability
   - Return 409 Conflict if parameters differ
   - Test: `testIdempotencyKeyWithDifferentParamsRejected`

2. **Add Payment Initialization Idempotency**
   - `POST /api/wallet/paystack/initialize` should accept idempotency key
   - Prevent duplicate Paystack charge requests
   - Test: `testPaymentInitIdempotencyPreventsDoubleCharge`

3. **Add Webhook Idempotency**
   - `POST /api/wallet/paystack/webhook` should handle duplicate callbacks
   - Idempotency key: Paystack `reference` field
   - Prevent duplicate credit on retry
   - Test: `testWebhookIdempotencyPreventsDoubleCreditOnRetry`

### Test Coverage
- `test_idempotency_purchase.py` (already created, 1 test passing)
- Add: `testPaymentInitIdempotencyPreventsDoubleCharge`
- Add: `testWebhookIdempotencyPreventsDoubleCreditOnRetry`

---

## Workstream F — Transaction Integrity & Refunds

**File**: `app/services/refund_service.py` (already exists)

### Current State
- Refund service handles provider failures
- Refunds are idempotent
- Ledger writes are atomic

### Required Changes

1. **Verify Refund Idempotency**
   - Same refund request twice → only one credit
   - Test: `testRefundIdempotencyPreventsDoubleCredit`

2. **Verify Ledger Consistency**
   - Verification record + debit transaction + balance update all commit together
   - No orphaned records
   - Test: `testVerificationLedgerConsistency`

3. **Verify Provider Timeout Handling**
   - Provider timeout (12s) → write Redis pending key
   - Orphan reconciliation worker picks it up
   - No duplicate charge or missing refund
   - Test: `testProviderTimeoutReconciliation`

4. **Verify Definite Failure Handling**
   - Provider returns error → reservation released
   - User balance unchanged
   - Verification marked failed
   - Test: `testProviderFailureReleasesReservation`

### Test Coverage
- Add: `tests/integration/test_transaction_integrity.py` (4 tests)

---

## Summary of Tests to Add

| Test File | Tests | Status |
|-----------|-------|--------|
| `test_insufficient_balance_recovery.py` | 1 | ✅ Created |
| `test_idempotency_purchase.py` | 1 | ✅ Created |
| `insufficient-balance-recovery.test.js` | 3 | 📋 TODO |
| `test_transaction_integrity.py` | 4 | 📋 TODO |

---

## Done When

- [ ] Insufficient balance modal implemented in JS
- [ ] Funding context preserved across navigation
- [ ] All idempotency tests passing (3 new tests)
- [ ] All transaction integrity tests passing (4 new tests)
- [ ] No flake8/bandit errors
- [ ] All 5 CI jobs still passing
- [ ] Commit pushed to `main` (or feature branch)
