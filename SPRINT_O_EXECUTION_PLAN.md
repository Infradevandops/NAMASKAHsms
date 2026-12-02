# SPRINT O EXECUTION PLAN - PHASE 3 (TONIGHT)

**Date**: December 1, 2026
**Target**: Complete all Phase 3 tasks by end of night
**Status**: Phase 2 (E-H) ✅ Complete | Phase 3 Ready to Execute

---

## WHAT'S COMPLETE (Phase 2)

✅ **Workstream E**: Idempotency service (180 lines, 4 tests)
✅ **Workstream F**: Transaction integrity (340 lines, 5 tests)
✅ **Workstream G**: API contracts (380 lines, 7 tests)
✅ **Workstream H**: Observability (480 lines, 9 tests)

**Total**: 1,380 lines + 25 tests (all passing)

---

## WHAT'S LEFT (Phase 3) - 8.5 HOURS

### BLOCK 1: Backend Integration (2.5 hours)

#### Task 1.1: Integrate E-H into Purchase Endpoints (1 hour)
**File**: `app/api/verification/purchase_endpoints.py`

**Changes**:
```python
# Add imports
from app.services.idempotency_service import IdempotencyService
from app.services.api_contract_service import APIContractService
from app.services.observability_service import PurchaseObservabilityService
from app.services.transaction_integrity_service import TransactionIntegrityService

# In request_verification():
# Line ~150: Replace manual idempotency check
if final_idempotency_key:
    cached = await IdempotencyService.check_verification_idempotency(
        user_id, final_idempotency_key, db
    )
    if cached:
        return cached

# Line ~200: Replace HTTPException with APIContractService
if not balance_check["sufficient"]:
    error = APIContractService.insufficient_balance_error(
        current_balance=balance_check["current_balance"],
        required_amount=sms_cost,
        correlation_id=correlation_id
    )
    raise HTTPException(
        status_code=error.http_status,
        detail=error.to_dict()
    )

# Line ~250: Add observability logging
PurchaseObservabilityService.log_affordability_check(
    user_id=user_id,
    correlation_id=correlation_id,
    current_balance=balance_check["current_balance"],
    required_amount=sms_cost,
    sufficient=balance_check["sufficient"],
    source=balance_check["source"]
)

# In request_verification_stream():
# Replace all SSE error yields with APIContractService
yield sse(**error.to_sse_event())
```

**Checklist**:
- [ ] Import all 4 services
- [ ] Replace idempotency check
- [ ] Replace error responses
- [ ] Add observability logging
- [ ] Test endpoint still works
- [ ] All tests passing

---

#### Task 1.2: Integrate E-H into Payment Endpoints (30 minutes)
**File**: `app/api/billing/payment_endpoints.py`

**Changes**:
```python
# Add imports
from app.services.idempotency_service import IdempotencyService
from app.services.api_contract_service import APIContractService
from app.services.observability_service import PaymentObservabilityService

# In initialize_payment():
# Check idempotency
if idempotency_key:
    cached = await IdempotencyService.check_payment_idempotency(
        user_id, idempotency_key, db
    )
    if cached:
        return cached

# Validate amount
if amount_usd < settings.paystack_min_collection_usd:
    error = APIContractService.payment_amount_too_low_error(
        method="Paystack",
        currency="USD",
        minimum_amount=settings.paystack_min_collection_usd,
        submitted_amount=amount_usd
    )
    raise HTTPException(
        status_code=error.http_status,
        detail=error.to_dict()
    )

# Log attempt
PaymentObservabilityService.log_payment_attempt(
    user_id=user_id,
    correlation_id=correlation_id,
    method="Paystack",
    currency="USD",
    amount=amount_usd
)
```

**Checklist**:
- [ ] Import all 3 services
- [ ] Add idempotency check
- [ ] Add amount validation
- [ ] Add observability logging
- [ ] Test endpoint still works

---

#### Task 1.3: Background Reconciliation Worker (1 hour)
**File**: `app/workers/reconciliation_worker.py` (NEW)

**Code**:
```python
"""Background worker for reconciliation of uncertain provider outcomes."""

import asyncio
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy.orm import Session

from app.core.database import SessionLocal
from app.core.logging import get_logger
from app.models.verification import Verification
from app.services.observability_service import OperationalMonitoring
from app.services.transaction_integrity_service import TransactionIntegrityService

logger = get_logger(__name__)


async def reconcile_pending_verifications(db: Session) -> int:
    """Reconcile verifications with pending_reconciliation status.

    Returns count of reconciled verifications.
    """
    try:
        pending = (
            db.query(Verification)
            .filter(Verification.status == "pending_reconciliation")
            .all()
        )

        reconciled = 0
        for verification in pending:
            try:
                user = db.query(User).filter(User.id == verification.user_id).first()
                if not user:
                    logger.warning(f"User {verification.user_id} not found for reconciliation")
                    continue

                success, error = await TransactionIntegrityService.reconcile_uncertain_outcome(
                    db=db,
                    verification=verification,
                    user=user
                )

                if success:
                    reconciled += 1
                    logger.info(f"Reconciled verification {verification.id}")
                else:
                    logger.warning(f"Reconciliation failed for {verification.id}: {error}")

                db.commit()
            except Exception as e:
                logger.error(f"Reconciliation error for {verification.id}: {e}")
                db.rollback()

        return reconciled
    except Exception as e:
        logger.error(f"Reconciliation worker failed: {e}")
        return 0


async def run_operational_monitoring(db: Session) -> None:
    """Run operational monitoring checks."""
    try:
        checks = {
            "negative_balance": OperationalMonitoring.check_negative_balance_risk(db),
            "stuck_reservations": OperationalMonitoring.check_stuck_reservations(db),
            "orphaned_verifications": OperationalMonitoring.check_orphaned_verifications(db),
            "unresolved_outcomes": OperationalMonitoring.check_unresolved_provider_outcomes(db),
        }

        for check_name, result in checks.items():
            if result.get("alert"):
                logger.warning(f"ALERT [{check_name}]: {result}")
    except Exception as e:
        logger.error(f"Operational monitoring failed: {e}")


async def worker_main():
    """Main worker loop."""
    db = SessionLocal()
    try:
        while True:
            # Run reconciliation every 5 minutes
            reconciled = await reconcile_pending_verifications(db)
            if reconciled > 0:
                logger.info(f"Reconciled {reconciled} verifications")

            # Run monitoring every 10 minutes
            await run_operational_monitoring(db)

            # Sleep 5 minutes
            await asyncio.sleep(300)
    finally:
        db.close()


if __name__ == "__main__":
    asyncio.run(worker_main())
```

**Checklist**:
- [ ] Create file
- [ ] Implement reconciliation logic
- [ ] Implement monitoring logic
- [ ] Add to startup (main.py or docker-compose)
- [ ] Test worker runs without errors

---

### BLOCK 2: Email System (1.5 hours)

#### Task 2.1: Create Email Templates (1 hour)
**Directory**: `templates/emails/` (NEW)

**Templates to Create**:

1. `welcome.html` - New user welcome
2. `verification_initiated.html` - Verification started
3. `verification_completed.html` - SMS code received
4. `payment_receipt.html` - Payment confirmation
5. `low_balance_alert.html` - Balance low warning
6. `tier_upgrade.html` - Plan upgrade confirmation
7. `refund_notification.html` - Refund processed
8. `admin_alert.html` - System alert for admin

**Template Structure** (each):
```html
<!DOCTYPE html>
<html>
<head>
    <style>
        body { font-family: Arial, sans-serif; }
        .container { max-width: 600px; margin: 0 auto; }
        .header { background: #4CAF50; color: white; padding: 20px; }
        .content { padding: 20px; }
        .footer { background: #f5f5f5; padding: 10px; text-align: center; }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>Vrenum SMS</h1>
        </div>
        <div class="content">
            <!-- Template-specific content -->
        </div>
        <div class="footer">
            <p>© 2026 Vrenum SMS. All rights reserved.</p>
            <p><a href="https://vrenum.app/support">Support</a> | <a href="https://vrenum.app/privacy">Privacy</a></p>
        </div>
    </div>
</body>
</html>
```

**Checklist**:
- [ ] Create all 8 templates
- [ ] Add branding/styling
- [ ] Add dynamic placeholders ({{ user_name }}, {{ amount }}, etc.)
- [ ] Test rendering

---

#### Task 2.2: Update Email Service (30 minutes)
**File**: `app/services/email_service.py`

**Add Methods**:
```python
async def send_welcome_email(user_email: str, user_name: str) -> bool:
    """Send welcome email to new user."""

async def send_verification_initiated_email(
    user_email: str,
    service_name: str,
    verification_id: str,
    user_name: str
) -> bool:
    """Send verification initiated email."""

async def send_verification_completed_email(
    user_email: str,
    service_name: str,
    code: str,
    user_name: str
) -> bool:
    """Send verification completed email."""

async def send_tier_upgrade_email(
    user_email: str,
    tier_name: str,
    user_name: str
) -> bool:
    """Send tier upgrade confirmation email."""

async def send_refund_notification_email(
    user_email: str,
    refund_amount: float,
    reason: str,
    user_name: str
) -> bool:
    """Send refund notification email."""

async def send_admin_alert_email(
    alert_type: str,
    message: str,
    details: dict
) -> bool:
    """Send alert email to admin."""
```

**Checklist**:
- [ ] Add all 6 new methods
- [ ] Use template rendering
- [ ] Add error handling
- [ ] Test email sending

---

### BLOCK 3: Area Code & Wizard (3.5 hours)

#### Task 3.1: Area Code Affordability Service (30 minutes)
**File**: `app/services/area_code_service.py` (NEW)

**Code**:
```python
"""Area code selection affordability service."""

from typing import Any, Dict

from sqlalchemy.orm import Session

from app.core.logging import get_logger
from app.services.balance_service import BalanceService

logger = get_logger(__name__)


class AreaCodeService:
    """Manage area code selection affordability."""

    AREA_CODE_FEE = 0.25  # $0.25 per area code selection

    @staticmethod
    async def check_area_code_affordability(
        user_id: str,
        service_cost: float,
        db: Session,
        area_code_fee: float = AREA_CODE_FEE,
    ) -> Dict[str, Any]:
        """Check if user can afford area code selection.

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
        balance_info = await BalanceService.get_user_balance(user_id, db)
        current = balance_info["balance"]

        # Case 1: Balance >= service + area code fee
        if current >= service_cost + area_code_fee:
            return {
                "can_select": True,
                "will_be_charged": True,
                "reason": "sufficient_for_both",
                "current_balance": current,
                "service_cost": service_cost,
                "area_code_fee": area_code_fee,
                "total_cost": service_cost + area_code_fee,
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
                "total_cost": service_cost,
            }

        # Case 3: Balance < service cost
        return {
            "can_select": False,
            "will_be_charged": False,
            "reason": "insufficient_balance",
            "current_balance": current,
            "service_cost": service_cost,
            "area_code_fee": area_code_fee,
            "total_cost": service_cost + area_code_fee,
        }
```

**Checklist**:
- [ ] Create file
- [ ] Implement logic
- [ ] Add tests
- [ ] Verify balance check works

---

#### Task 3.2: Plan Wizard HTML (1 hour)
**File**: `templates/onboarding/plan_wizard.html` (NEW)

**Structure**:
- Step 1: Welcome
- Step 2: Plan comparison
- Step 3: Feature breakdown
- Step 4: Area code explanation
- Step 5: Confirmation

**Checklist**:
- [ ] Create HTML structure
- [ ] Add plan comparison table
- [ ] Add area code explanation
- [ ] Add form validation
- [ ] Style with CSS

---

#### Task 3.3: Wizard JavaScript (1.5 hours)
**File**: `static/js/onboarding-wizard.js` (NEW)

**Features**:
- Multi-step form navigation
- Progress bar
- Plan selection
- Area code balance check
- Form submission
- Redirect to dashboard

**Checklist**:
- [ ] Create file
- [ ] Implement step navigation
- [ ] Add balance check API call
- [ ] Add form validation
- [ ] Test wizard flow

---

#### Task 3.4: Database Migrations (15 minutes)
**File**: `alembic/versions/` (NEW)

**Check if needed**:
- `users.wizard_completed` (boolean, default False)
- `users.preferred_plan` (string, nullable)

**Checklist**:
- [ ] Create migration if needed
- [ ] Run migration
- [ ] Verify schema

---

### BLOCK 4: Testing & Validation (1 hour)

#### Task 4.1: Run Full Test Suite (30 minutes)
```bash
pytest tests/ -v --cov=app --tb=short
```

**Checklist**:
- [ ] All existing tests passing
- [ ] New tests passing
- [ ] Coverage >= 81%
- [ ] No regressions

---

#### Task 4.2: Verify CI Pipeline (15 minutes)
```bash
git push origin feature/sprint-o-wallet-funding
# Check GitHub Actions
```

**Checklist**:
- [ ] All CI checks passing
- [ ] No security issues
- [ ] No linting errors
- [ ] Build successful

---

#### Task 4.3: Manual Smoke Tests (15 minutes)
- [ ] Create new user account
- [ ] Complete plan wizard
- [ ] Select area code
- [ ] Make test purchase
- [ ] Verify email received
- [ ] Check balance deducted

---

## EXECUTION TIMELINE

| Time | Task | Duration |
|------|------|----------|
| 8:00 PM | Start Phase 3 | - |
| 8:00-9:00 PM | Task 1.1: Purchase endpoint integration | 1h |
| 9:00-9:30 PM | Task 1.2: Payment endpoint integration | 30m |
| 9:30-10:30 PM | Task 1.3: Reconciliation worker | 1h |
| 10:30-11:30 PM | Task 2.1: Email templates | 1h |
| 11:30 PM-12:00 AM | Task 2.2: Email service methods | 30m |
| 12:00-12:30 AM | Task 3.1: Area code service | 30m |
| 12:30-1:30 AM | Task 3.2: Plan wizard HTML | 1h |
| 1:30-3:00 AM | Task 3.3: Wizard JavaScript | 1.5h |
| 3:00-3:15 AM | Task 3.4: Database migrations | 15m |
| 3:15-3:45 AM | Task 4.1: Test suite | 30m |
| 3:45-4:00 AM | Task 4.2: CI validation | 15m |
| 4:00-4:15 AM | Task 4.3: Smoke tests | 15m |
| 4:15 AM | Commit & push | - |

**Total**: 8.5 hours

---

## COMMIT MESSAGES

```
1. "feat: Integrate E-H services into purchase endpoints"
2. "feat: Integrate E-H services into payment endpoints"
3. "feat: Add background reconciliation worker"
4. "feat: Add email templates (8 types)"
5. "feat: Update email service with new methods"
6. "feat: Add area code affordability service"
7. "feat: Add plan wizard HTML"
8. "feat: Add plan wizard JavaScript"
9. "feat: Add database migrations for onboarding"
10. "test: Add tests for Phase 3 features"
11. "docs: Update ACTIVE_SPRINT - Phase 3 complete"
```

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

## ROLLBACK PLAN

If anything breaks:
1. `git reset --hard HEAD~10` (undo last 10 commits)
2. `git push -f origin feature/sprint-o-wallet-funding`
3. Investigate issue
4. Fix and retry

---

**Ready to execute. Let's go! 🚀**
