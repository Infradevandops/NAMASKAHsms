# SPRINT O PHASE 3 - QUICK REFERENCE CHECKLIST

## BLOCK 1: BACKEND INTEGRATION (2.5 hours)

### Task 1.1: Purchase Endpoints (1 hour)
File: `app/api/verification/purchase_endpoints.py`

- [ ] Import IdempotencyService
- [ ] Import APIContractService
- [ ] Import PurchaseObservabilityService
- [ ] Import TransactionIntegrityService
- [ ] Replace manual idempotency check (line ~150)
- [ ] Replace HTTPException with APIContractService (line ~200)
- [ ] Add observability logging (line ~250)
- [ ] Update SSE error responses
- [ ] Test endpoint works
- [ ] All tests passing

### Task 1.2: Payment Endpoints (30 minutes)
File: `app/api/billing/payment_endpoints.py`

- [ ] Import IdempotencyService
- [ ] Import APIContractService
- [ ] Import PaymentObservabilityService
- [ ] Add idempotency check
- [ ] Add amount validation
- [ ] Add observability logging
- [ ] Test endpoint works
- [ ] All tests passing

### Task 1.3: Reconciliation Worker (1 hour)
File: `app/workers/reconciliation_worker.py` (NEW)

- [ ] Create file
- [ ] Implement reconcile_pending_verifications()
- [ ] Implement run_operational_monitoring()
- [ ] Implement worker_main()
- [ ] Add to startup
- [ ] Test worker runs
- [ ] All tests passing

---

## BLOCK 2: EMAIL SYSTEM (1.5 hours)

### Task 2.1: Email Templates (1 hour)
Directory: `templates/emails/` (NEW)

- [ ] Create welcome.html
- [ ] Create verification_initiated.html
- [ ] Create verification_completed.html
- [ ] Create payment_receipt.html
- [ ] Create low_balance_alert.html
- [ ] Create tier_upgrade.html
- [ ] Create refund_notification.html
- [ ] Create admin_alert.html
- [ ] Add branding (colors, logo, styling)
- [ ] Add dynamic placeholders
- [ ] Test rendering

### Task 2.2: Email Service (30 minutes)
File: `app/services/email_service.py`

- [ ] Add send_welcome_email()
- [ ] Add send_verification_initiated_email()
- [ ] Add send_verification_completed_email()
- [ ] Add send_tier_upgrade_email()
- [ ] Add send_refund_notification_email()
- [ ] Add send_admin_alert_email()
- [ ] Add error handling
- [ ] Test email sending
- [ ] All tests passing

---

## BLOCK 3: AREA CODE & WIZARD (3.5 hours)

### Task 3.1: Area Code Service (30 minutes)
File: `app/services/area_code_service.py` (NEW)

- [ ] Create file
- [ ] Implement check_area_code_affordability()
- [ ] Handle Case 1: sufficient for both
- [ ] Handle Case 2: sufficient for service only
- [ ] Handle Case 3: insufficient
- [ ] Add tests
- [ ] Verify balance check works

### Task 3.2: Plan Wizard HTML (1 hour)
File: `templates/onboarding/plan_wizard.html` (NEW)

- [ ] Create HTML structure
- [ ] Add Step 1: Welcome
- [ ] Add Step 2: Plan comparison table
- [ ] Add Step 3: Feature breakdown
- [ ] Add Step 4: Area code explanation
- [ ] Add Step 5: Confirmation
- [ ] Add CSS styling
- [ ] Add form validation
- [ ] Test rendering

### Task 3.3: Wizard JavaScript (1.5 hours)
File: `static/js/onboarding-wizard.js` (NEW)

- [ ] Create file
- [ ] Implement step navigation
- [ ] Implement progress bar
- [ ] Add plan selection logic
- [ ] Add area code balance check API call
- [ ] Add form validation
- [ ] Add form submission
- [ ] Add redirect to dashboard
- [ ] Test wizard flow

### Task 3.4: Database Migrations (15 minutes)
File: `alembic/versions/` (NEW)

- [ ] Check if migration needed
- [ ] Create migration if needed
- [ ] Add wizard_completed column
- [ ] Add preferred_plan column
- [ ] Run migration
- [ ] Verify schema

---

## BLOCK 4: TESTING & VALIDATION (1 hour)

### Task 4.1: Test Suite (30 minutes)
```bash
pytest tests/ -v --cov=app --tb=short
```

- [ ] All existing tests passing
- [ ] New tests passing
- [ ] Coverage >= 81%
- [ ] No regressions
- [ ] No warnings

### Task 4.2: CI Pipeline (15 minutes)
```bash
git push origin feature/sprint-o-wallet-funding
```

- [ ] All CI checks passing
- [ ] No security issues (gitleaks)
- [ ] No linting errors (black, flake8, isort)
- [ ] Build successful
- [ ] No warnings

### Task 4.3: Smoke Tests (15 minutes)
Manual testing:

- [ ] Create new user account
- [ ] Complete plan wizard
- [ ] Select area code
- [ ] Make test purchase
- [ ] Verify email received
- [ ] Check balance deducted
- [ ] Verify refund works
- [ ] Check admin alert email

---

## COMMIT MESSAGES

```
1. "feat: Integrate E-H services into purchase endpoints"
2. "feat: Integrate E-H services into payment endpoints"
3. "feat: Add background reconciliation worker"
4. "feat: Add 8 branded email templates"
5. "feat: Update email service with new methods"
6. "feat: Add area code affordability service"
7. "feat: Add plan wizard HTML"
8. "feat: Add plan wizard JavaScript"
9. "feat: Add database migrations for onboarding"
10. "test: Add tests for Phase 3 features"
11. "docs: Update ACTIVE_SPRINT - Phase 3 complete"
```

---

## TIMELINE

| Time | Task | Duration | Status |
|------|------|----------|--------|
| 8:00 PM | Start | - | ⏳ |
| 8:00-9:00 PM | Task 1.1 | 1h | ⏳ |
| 9:00-9:30 PM | Task 1.2 | 30m | ⏳ |
| 9:30-10:30 PM | Task 1.3 | 1h | ⏳ |
| 10:30-11:30 PM | Task 2.1 | 1h | ⏳ |
| 11:30 PM-12:00 AM | Task 2.2 | 30m | ⏳ |
| 12:00-12:30 AM | Task 3.1 | 30m | ⏳ |
| 12:30-1:30 AM | Task 3.2 | 1h | ⏳ |
| 1:30-3:00 AM | Task 3.3 | 1.5h | ⏳ |
| 3:00-3:15 AM | Task 3.4 | 15m | ⏳ |
| 3:15-3:45 AM | Task 4.1 | 30m | ⏳ |
| 3:45-4:00 AM | Task 4.2 | 15m | ⏳ |
| 4:00-4:15 AM | Task 4.3 | 15m | ⏳ |
| 4:15 AM | Commit & Push | - | ⏳ |

**Total**: 8.5 hours

---

## KEY POINTS

✅ **Email Branding**:
- Primary: #4CAF50 (Green)
- Secondary: #2196F3 (Blue)
- Accent: #FF9800 (Orange)
- Logo: "Vrenum SMS - Secure SMS Verification Platform"

✅ **Area Code Logic**:
- Balance >= service + $0.25: Charge both
- Balance >= service but < service + $0.25: Charge service only
- Balance < service: Don't allow area code selection

✅ **Plan Wizard**:
- 5 steps with progress bar
- Plan comparison table
- Area code explanation with balance check
- Redirect to dashboard on completion

✅ **Email Templates** (8):
1. Welcome
2. Verification Initiated
3. Verification Completed
4. Payment Receipt
5. Low Balance Alert
6. Tier Upgrade
7. Refund Notification
8. Admin Alert

---

## SUCCESS CRITERIA

✅ All Phase 3 tasks complete
✅ All tests passing (100+ tests)
✅ CI pipeline green
✅ No security issues
✅ Email system working
✅ Plan wizard functional
✅ Area code logic correct
✅ Ready for production deployment

---

**LET'S GO! 🚀**
