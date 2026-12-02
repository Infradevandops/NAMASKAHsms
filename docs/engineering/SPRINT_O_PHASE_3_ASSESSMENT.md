# Sprint O Complete Assessment & Remaining Work

**Date**: December 1, 2026
**Status**: Phase 2 (E-H) Complete | Phase 3 (Integration + Wizard) Ready
**Progress**: 50% complete (4/8 workstreams) → 75% after Phase 3

---

## PHASE 3: INTEGRATION & USER ONBOARDING

### Task 1: Integrate E-H Services into Purchase Endpoints

**File**: `app/api/verification/purchase_endpoints.py`

**Changes Required**:
1. Import new services:
   - `IdempotencyService` - Check/store idempotency
   - `APIContractService` - Standardized error responses
   - `PurchaseObservabilityService` - Structured logging
   - `TransactionIntegrityService` - Refund handling

2. Update `request_verification()` endpoint:
   - Line 150: Use `IdempotencyService.check_verification_idempotency()` instead of manual Redis check
   - Line 200: Use `APIContractService.insufficient_balance_error()` instead of HTTPException
   - Line 250: Use `PurchaseObservabilityService.log_affordability_check()`
   - Line 300: Use `TransactionIntegrityService.record_provider_outcome()` on success
   - Line 350: Use `TransactionIntegrityService.process_refund()` on failure

3. Update `request_verification_stream()` endpoint:
   - Line 450: Use `APIContractService` for all SSE error events
   - Line 500: Use `PurchaseObservabilityService` for logging

**Estimated Lines**: 50-100 changes

---

### Task 2: Integrate E-H Services into Payment Endpoints

**File**: `app/api/billing/payment_endpoints.py`

**Changes Required**:
1. Import new services:
   - `IdempotencyService` - Check/store payment idempotency
   - `APIContractService` - Payment error responses
   - `PaymentObservabilityService` - Payment logging

2. Update `initialize_payment()` endpoint:
   - Use `IdempotencyService.check_payment_idempotency()`
   - Use `APIContractService.payment_amount_too_low_error()` for validation
   - Use `PaymentObservabilityService.log_payment_attempt()`

3. Update `verify_payment()` endpoint:
   - Use `PaymentObservabilityService.log_payment_success()` on success
   - Use `PaymentObservabilityService.log_payment_failure()` on failure

**Estimated Lines**: 40-60 changes

---

### Task 3: Add Background Worker for Reconciliation

**File**: `app/workers/reconciliation_worker.py` (NEW)

**Responsibilities**:
1. Poll for `pending_reconciliation` verifications
2. Call `TransactionIntegrityService.reconcile_uncertain_outcome()`
3. Process refunds if needed
4. Run operational monitoring checks
5. Log results

**Estimated Lines**: 150-200

---

### Task 4: Onboarding Wizard - Plan Selection

**File**: `templates/onboarding/plan_wizard.html` (NEW)

**Features**:
1. Step 1: Welcome screen with plan overview
2. Step 2: Plan comparison (Freemium, Pay-As-You-Go, Pro, Custom)
3. Step 3: Feature breakdown per plan
4. Step 4: Area code selection feature explanation
5. Step 5: Confirmation & redirect to dashboard

**Plan Details**:
- **Freemium**: $0/mo, $2.63/SMS, no area code selection
- **Pay-As-You-Go**: $0/mo, $2.63/SMS, area code selection available (+$0.25)
- **Pro**: $25/mo, $15 quota, area code selection included
- **Custom**: $35/mo, $25 quota, area code selection included

**Area Code Logic**:
- Check user balance
- If balance >= area code fee ($0.25): Allow selection, charge on purchase
- If balance < area code fee but >= service cost: Allow selection, charge on purchase
- If balance < service cost: Show insufficient balance, redirect to wallet

**Estimated Lines**: 300-400

---

### Task 5: Email Templates & Configuration

**Files**:
- `app/services/email_service.py` - Email service
- `templates/emails/` - Email templates (NEW)

**Email Templates Needed**:

1. **Welcome Email** (`welcome.html`)
   - Subject: "Welcome to Vrenum SMS"
   - Content: Platform overview, quick start guide, plan comparison link
   - Recipient: New users on signup

2. **Verification Initiated** (`verification_initiated.html`)
   - Subject: "Your SMS verification has started"
   - Content: Service name, phone number, expected wait time
   - Recipient: User after purchase

3. **Verification Completed** (`verification_completed.html`)
   - Subject: "Your SMS code has arrived"
   - Content: Service name, code (if applicable), next steps
   - Recipient: User when SMS received

4. **Payment Receipt** (`payment_receipt.html`)
   - Subject: "Payment Confirmation - Vrenum SMS"
   - Content: Amount, credits added, new balance, transaction ID
   - Recipient: User after successful payment

5. **Low Balance Alert** (`low_balance_alert.html`)
   - Subject: "Your Vrenum balance is low"
   - Content: Current balance, recommended deposit amount, deposit link
   - Recipient: User when balance < $1.00

6. **Tier Upgrade Confirmation** (`tier_upgrade.html`)
   - Subject: "Welcome to [Plan Name]"
   - Content: Plan features, area code selection info, support contact
   - Recipient: User after tier upgrade

7. **Refund Notification** (`refund_notification.html`)
   - Subject: "Refund Processed - Vrenum SMS"
   - Content: Refund amount, reason, new balance, transaction ID
   - Recipient: User after refund

8. **Admin Alert** (`admin_alert.html`)
   - Subject: "[ALERT] Vrenum System Issue"
   - Content: Issue type, affected users, action required
   - Recipient: Admin email

**Email Addresses Configuration**:
```python
# .env or config
VRENUM_SUPPORT_EMAIL = "support@vrenum.app"
VRENUM_NOREPLY_EMAIL = "noreply@vrenum.app"
VRENUM_ADMIN_EMAIL = "admin@vrenum.app"
VRENUM_BILLING_EMAIL = "billing@vrenum.app"
VRENUM_ALERTS_EMAIL = "alerts@vrenum.app"
```

**Estimated Lines**: 500-700 (templates + service updates)

---

### Task 6: Area Code Selection Logic with Balance Check

**File**: `app/services/area_code_service.py` (NEW)

**Logic**:
```python
async def check_area_code_affordability(
    user_id: str,
    service_cost: float,
    area_code_fee: float = 0.25,
    db: Session = None
) -> Dict[str, Any]:
    """
    Check if user can afford area code selection.

    Returns:
    {
        "can_select": bool,
        "will_be_charged": bool,
        "reason": str,
        "current_balance": float,
        "service_cost": float,
        "area_code_fee": float,
        "total_cost": float
    }
    """
    balance = await BalanceService.get_user_balance(user_id, db)
    current = balance["balance"]

    # Case 1: Balance >= service + area code fee
    if current >= service_cost + area_code_fee:
        return {
            "can_select": True,
            "will_be_charged": True,
            "reason": "sufficient_for_both",
            "current_balance": current,
            "service_cost": service_cost,
            "area_code_fee": area_code_fee,
            "total_cost": service_cost + area_code_fee
        }

    # Case 2: Balance >= service cost but < service + area code fee
    if current >= service_cost:
        return {
            "can_select": True,
            "will_be_charged": False,
            "reason": "sufficient_for_service_only",
            "current_balance": current,
            "service_cost": service_cost,
            "area_code_fee": area_code_fee,
            "total_cost": service_cost
        }

    # Case 3: Balance < service cost
    return {
        "can_select": False,
        "will_be_charged": False,
        "reason": "insufficient_balance",
        "current_balance": current,
        "service_cost": service_cost,
        "area_code_fee": area_code_fee,
        "total_cost": service_cost + area_code_fee
    }
```

**Estimated Lines**: 80-120

---

### Task 7: Frontend Integration - Plan Wizard

**File**: `static/js/onboarding-wizard.js` (NEW)

**Features**:
1. Multi-step form with progress bar
2. Plan comparison table
3. Area code feature explanation with balance check
4. Form validation
5. Redirect to dashboard on completion

**Estimated Lines**: 400-500

---

### Task 8: Database Migrations (if needed)

**Check**: Do we need new columns for:
- User onboarding status (wizard_completed)
- Preferred plan (for recommendations)
- Area code preference (for future)

**Estimated**: 0-50 lines (if needed)

---

## SUMMARY OF REMAINING WORK

| Task | Type | Lines | Time | Status |
|------|------|-------|------|--------|
| 1. Integrate E-H into purchase endpoints | Code | 50-100 | 1h | 📋 TODO |
| 2. Integrate E-H into payment endpoints | Code | 40-60 | 30m | 📋 TODO |
| 3. Background reconciliation worker | Code | 150-200 | 1h | 📋 TODO |
| 4. Plan wizard frontend | HTML/JS | 700-900 | 2h | 📋 TODO |
| 5. Email templates & config | HTML/Config | 500-700 | 1.5h | 📋 TODO |
| 6. Area code affordability service | Code | 80-120 | 30m | 📋 TODO |
| 7. Frontend wizard integration | JS | 400-500 | 1.5h | 📋 TODO |
| 8. Database migrations | SQL | 0-50 | 15m | 📋 TODO |
| **TOTAL** | | **1,920-2,630** | **8.5h** | |

---

## EXECUTION PLAN FOR TONIGHT

### Phase 3A: Backend Integration (2.5 hours)
1. ✅ Integrate E-H into purchase endpoints (1h)
2. ✅ Integrate E-H into payment endpoints (30m)
3. ✅ Add background reconciliation worker (1h)

### Phase 3B: Email System (1.5 hours)
1. ✅ Create email templates (8 templates) (1h)
2. ✅ Update email service configuration (30m)

### Phase 3C: Area Code & Wizard (3.5 hours)
1. ✅ Area code affordability service (30m)
2. ✅ Plan wizard HTML (1h)
3. ✅ Wizard JavaScript (1.5h)
4. ✅ Database migrations (15m)

### Phase 3D: Testing & Validation (1 hour)
1. ✅ Run full test suite
2. ✅ Verify CI passes
3. ✅ Manual smoke tests

---

## NEXT STEPS (UPDATED)

### Immediate (Tonight)
1. ✅ Integrate services into purchase/payment endpoints
2. ✅ Add background worker for reconciliation
3. ✅ Create email templates (8 types)
4. ✅ Build plan wizard with area code logic
5. ✅ Run full CI pipeline validation
6. ✅ Commit and push to feature branch

### Follow-up (Tomorrow)
1. Create PR #143 for Phase 3
2. Code review
3. Merge to main
4. Deploy to staging
5. E2E testing on staging
6. Production deployment

---

## EMAIL CONFIGURATION

### Required Environment Variables
```
VRENUM_SUPPORT_EMAIL=support@solouintei.resend.app
VRENUM_NOREPLY_EMAIL=noreply@solouintei.resend.app
VRENUM_ADMIN_EMAIL=admin@solouintei.resend.app
VRENUM_BILLING_EMAIL=billing@solouintei.resend.app
VRENUM_ALERTS_EMAIL=alerts@solouintei.resend.app
RESEND_API_KEY=<key>
RESEND_FROM_EMAIL=noreply@solouintei.resend.app
```

### Email Service Methods
```python
# Existing
email_service.send_payment_receipt()
email_service.send_low_balance_alert_email()

# New (to add)
email_service.send_welcome_email()
email_service.send_verification_initiated_email()
email_service.send_verification_completed_email()
email_service.send_tier_upgrade_email()
email_service.send_refund_notification_email()
email_service.send_admin_alert_email()
```

---

## AREA CODE BALANCE LOGIC SUMMARY

**User Balance Check for Area Code Selection**:

1. **Sufficient for both** (balance >= service + $0.25):
   - ✅ Allow area code selection
   - ✅ Charge both on purchase
   - Message: "Area code selection available"

2. **Sufficient for service only** (balance >= service but < service + $0.25):
   - ✅ Allow area code selection
   - ❌ Don't charge area code fee
   - Message: "Area code selection available (fee waived due to low balance)"

3. **Insufficient** (balance < service):
   - ❌ Don't allow area code selection
   - Show: "Add funds to use area code selection"
   - Redirect: Wallet funding page

---

## TESTING CHECKLIST

- [ ] Unit tests for area code affordability service
- [ ] Integration tests for purchase endpoint with E-H services
- [ ] Integration tests for payment endpoint with E-H services
- [ ] E2E test: Plan wizard flow
- [ ] E2E test: Area code selection with balance check
- [ ] E2E test: Email delivery (welcome, receipt, etc.)
- [ ] Background worker reconciliation test
- [ ] All existing tests still passing
- [ ] CI pipeline green

---

## DEPLOYMENT CHECKLIST

- [ ] All tests passing
- [ ] Code review approved
- [ ] No security issues (gitleaks)
- [ ] No performance regressions
- [ ] Email service configured
- [ ] Admin emails configured
- [ ] Database migrations applied
- [ ] Feature flags enabled (if needed)
- [ ] Monitoring alerts configured
- [ ] Rollback plan documented
