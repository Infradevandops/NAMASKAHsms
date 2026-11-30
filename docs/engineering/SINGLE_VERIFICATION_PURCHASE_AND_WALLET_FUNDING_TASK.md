# Task: Correct Single Verification Purchases and Wallet Funding Recovery

**Status:** Ready for implementation  
**Priority:** P0 — purchase and wallet correctness  
**Area:** Verification purchase flow, wallet funding, payment initialization, balance ledger, frontend recovery, automated tests  
**Target branch:** `main`  
**Repository:** `Infradevandops/NAMASKAHsms`

---

## CI and production deployment gate

This feature is not complete merely because its local tests pass. Its required test files and the repository-wide green-CI / exact-SHA auto-deployment acceptance criteria are defined in [CI Green-Gate and Safe Automatic Production Deployment Task](CI_GREEN_DEPLOYMENT_GATE_TASK.md).

The purchase/funding implementation must add and pass the dedicated tests listed there, including:
- `tests/unit/test_purchase_balance_boundaries.py`
- `tests/unit/test_wallet_funding_minimums.py`
- `tests/unit/test_payment_fee_accounting.py`
- `tests/integration/test_single_purchase_wallet_funding.py`
- `tests/integration/test_wallet_funding_provider_limits.py`
- `tests/e2e/test_single_verification_purchase.py`
- `tests/frontend/unit/wallet-funding-recovery.test.js`

All existing payment, balance, wallet, provider settlement, refund, idempotency, verification pricing, integration, and frontend tests enumerated in the CI task must also pass. The change must not be released until the required CI aggregate is green for the exact commit to be deployed.

---

## 1. Objective

Ensure a user can purchase one verification phone number directly from the service-selection UI whenever their available wallet balance is greater than or equal to the actual server-calculated price of that verification.

The wallet has **no universal platform-imposed $5.00 minimum deposit**. Each funding rail must use the minimum actually supported by the selected provider, currency, channel, and merchant account. That provider minimum applies only to a deposit; it must never be treated as a minimum wallet balance, minimum purchase amount, or minimum amount required to initiate a verification.

Example: if a service costs **$0.90** and the user's wallet balance is **$0.91**, the purchase must proceed directly. The user must not be redirected to the wallet or asked to deposit $5.00.

This task covers the full journey and the related technical safeguards: pricing consistency, insufficient-balance recovery, server-side deposit validation, concurrency protection, idempotency, transaction integrity, provider failures/refunds, and regression coverage.

## 2. Repository findings motivating this task

The following paths were inspected during the initial assessment:

- `static/js/verification-flow.js` — service purchase UI and streaming event handling.
- `app/api/verification/purchase_endpoints.py` — verification purchase and streaming purchase endpoints.
- `app/services/balance_service.py` — balance retrieval, sufficiency checks, and wallet deductions.
- `app/api/billing/payment_endpoints.py` — payment methods and payment verification.
- `templates/wallet.html` — wallet deposit controls and the visible “min $5” guidance.
- `tests/unit/test_purchase_flow_fixes.py` — existing purchase-flow tests.

Current behaviour observed:

1. `BalanceService.check_sufficient_balance()` compares the current balance with the required amount. Its core comparison is correct.
2. The purchase endpoints return HTTP 402 or emit an SSE `insufficient_balance` event when the actual calculated purchase price exceeds the available balance.
3. The streaming frontend currently displays a generic insufficient-balance toast. It does not provide a contextual recovery action or a deliberate return-to-purchase flow.
4. The current Paystack methods endpoint and `PaymentInitialize` schema hardcode a $5 USD minimum, while the Paystack service converts USD to NGN and sends an NGN charge. This is not aligned to Paystack's published NGN collection minimum (NGN 50) and must be replaced by a currency/channel-aware provider minimum confirmed for the merchant account. The current crypto intent endpoint has no equivalent server-side minimum. No Flutterwave integration was found in the inspected application paths.
5. The regular-user balance check and later debit are separate operations. Concurrent requests need protection against spending the same available balance more than once.
6. Existing tests do not establish the required purchase-price/balance boundary behaviour or the complete deposit-minimum contract.

These are implementation starting points, not assumptions that every related code path has already been exhaustively audited. Trace all callers and payment paths before changing shared services.

## 3. Required business rules

### 3.1 Purchase eligibility

For paid verification purchases:

- Allow purchase when available spendable balance is **greater than or equal to** the final server-calculated user price.
- Reject purchase only when available spendable balance is **less than** that price.
- Do not apply the wallet deposit minimum to verification eligibility.
- Do not add an artificial minimum wallet balance.
- Use the final price for the user's account tier, service, capability, country, and applicable pricing rules.
- Preserve existing admin balance-source behaviour and free-verification entitlements. Do not charge a wallet for a legitimately free verification.
- Treat a zero-cost/free entitlement as its own valid path; do not accidentally route it through a $5 check.

Examples:

| Wallet balance | Final purchase price | Expected result |
|---:|---:|---|
| $0.91 | $0.90 | Allow; $0.01 remains |
| $0.90 | $0.90 | Allow; $0.00 remains |
| $0.89 | $0.90 | Reject; $0.01 short |
| $2.00 | $1.50 | Allow; $0.50 remains |
| $0.00 | $0.90 | Reject and offer funding |
| $5.00 | $0.90 | Allow; do not require another deposit |

### 3.2 Wallet funding eligibility — provider minimums, not a universal $5 floor

- Remove the assumption that every user must deposit at least $5.00. The accepted minimum is determined by the selected funding rail, provider, currency, channel, merchant account configuration, and any applicable provider/account limits.
- Mirror the provider's **minimum collection/charge amount** for the exact payment route. Do not confuse collection minimums (a customer paying the platform) with payout/transfer minimums (the platform sending money out).
- Paystack's current published supported-currency documentation lists a transaction minimum of **NGN 50** for NGN and **USD 2.00** for USD (USD is available in Nigeria and Kenya, subject to account/market enablement). The current NAMASKAH Paystack service sends `currency: NGN` and converts the entered USD credit amount using `settings.ngn_usd_rate`; therefore the relevant published reference for the existing route is the NGN minimum, not the USD minimum. Confirm the live Paystack dashboard, enabled channels, account tier, and current provider response before setting production configuration. Do not infer that the USD route is available merely because Paystack documents it.
- Paystack payout/transfer minimums are a separate API operation and must not be used as the customer collection minimum unless the product is actually initiating a payout.
- Flutterwave is **not currently integrated in the inspected repository**. If it is added later, use its own country/currency/channel collection minimum and account-specific limits. Its published Nigeria bank-transfer collection minimum and payout minimum are different concepts; never copy a payout minimum into a wallet top-up rule.
- The crypto intent path (BTC/ETH/SOL/LTC) is a separate manually reviewed settlement flow. It currently accepts any positive `amount_usd` at the endpoint and has no authoritative provider minimum in code. Define a configurable minimum per asset/network and operational settlement policy only after validating the configured address, network fee/dust rules, confirmation policy, and minimum credit value. Do not blindly inherit a card or bank-transfer minimum.
- Enforce each resolved minimum server-side before creating a Paystack checkout or crypto pending intent. Frontend placeholders, presets, and methods metadata are display only and must match the server rule.
- Return structured validation metadata including method, currency, minimum amount, and amount submitted. Do not leak provider secrets or internal account configuration.
- Validate finite positive amounts, currency precision/minor units, supported currency, upper bounds, and conversion rounding. Reject NaN, infinity, zero, negative, malformed, and unsupported-precision values.
- Credit only the verified wallet-credit amount associated with the settled intent. Provider fees must not be added as a NAMASKAH surcharge or deducted again from the wallet credit. Paystack/Flutterwave own the calculation and collection/settlement of their fees according to the merchant configuration; if the provider exposes a fee/settlement amount, record it for reconciliation rather than inventing a client-side fee.
- Do not silently change provider currency conversion, fee-bearer configuration, or settlement semantics. Keep the amount requested, amount charged, provider fee, settlement amount, and wallet credit as distinct auditable values where the provider exposes them.

#### Provider reference snapshot (verify before production rollout)

| Route | Published provider minimum | Applicability to this repository |
|---|---:|---|
| Paystack collection, NGN | NGN 50 | Relevant published reference: current code initializes NGN charges |
| Paystack collection, USD | USD 2.00 | Only if USD charging is enabled for this merchant/account; not the current service payload |
| Flutterwave collection, Nigeria bank transfer | NGN 0.10 | Reference only; Flutterwave is not integrated |
| Flutterwave payout, Nigeria | NGN 100 | Not a wallet collection minimum; payout only |
| Crypto | No single universal value | Must be configured per asset/network and confirmed operationally |

Provider minimums and fees can change or vary by account/channel. Treat provider documentation and the live merchant dashboard/API response as the source of truth, not this table as a permanent hardcoded configuration.

Official references checked for this documentation update (30 November 2026):
- Paystack supported currencies and collection minimums: https://paystack.com/docs/v2/api/supported-currencies
- Paystack Nigeria transaction fees: https://support.paystack.com/en/articles/2130306
- Paystack transfer/payout minimums and limits (a separate operation from collection): https://support.paystack.com/en/articles/2132866
- Flutterwave Nigeria collection/payout limits: https://www.flutterwave.com/ng/support/payments/flutterwave-limits
- Flutterwave Nigeria pricing: https://www.flutterwave.com/ng/pricing

The provider pages above describe provider-wide published references. They do not prove which payment channels, currency routes, or fee-bearer options are enabled on NAMASKAH's merchant account. Confirm those in the live dashboard and with test transactions before setting production values.

## 4. Implementation work

### Workstream A — Trace and normalize purchase pricing

1. Trace the complete service-list-to-purchase journey, including both standard and streaming endpoints.
2. Identify the authoritative server-side price calculation for SMS and voice, including account tier, capability, provider price, markups, surcharges, free verification rules, and any area/carrier adjustments.
3. Ensure the amount checked for affordability is the same amount used for the final debit and transaction records, subject only to explicitly supported provider price changes/refunds.
4. Use decimal-safe monetary arithmetic or integer minor units for comparisons and ledger calculations. Avoid introducing new binary floating-point equality errors. Review existing database column precision and migration requirements before changing types.
5. Keep the frontend's displayed estimate clearly distinguishable from the final confirmed server price.
6. Preserve the existing maximum-price guard. If the final price exceeds the user's accepted maximum, stop before charging and return a structured price-change response requiring the user to review and confirm again.
7. Ensure the UI does not advertise a stale, hardcoded fallback price as a valid purchasable price.

**Acceptance:** A $0.90 final server price and $0.91 spendable balance passes the affordability check and proceeds to provider purchase without invoking wallet funding.

### Workstream B — Correct insufficient-balance recovery in the verification UI

1. Replace the generic insufficient-balance-only toast in `static/js/verification-flow.js` with a clear recovery experience consistent with the existing UI design system.
2. Show:
   - Selected service.
   - Selected country and capability where relevant.
   - Final server-calculated purchase price.
   - Available wallet balance.
   - Exact shortfall.
   - The selected funding method's actual provider minimum, currency, and amount needed to cover the shortfall (if known).
3. Provide a clear action to open the wallet funding flow/page.
4. Preserve the user's purchase context safely across navigation or payment-provider return:
   - Service identifier and display label.
   - Country.
   - SMS/voice capability.
   - Relevant area-code/carrier selections.
   - Expected price and maximum-price acceptance, if applicable.
   - A safe return destination or opaque server-side purchase context identifier.
5. Do not trust client-stored price, balance, user ID, or payment status as authoritative. Re-fetch/revalidate these values on return.
6. After funding is confirmed, return the user to the same selected service and refresh its availability and price.
7. Do not silently purchase a number after the funding redirect. Present the refreshed price and require an explicit final purchase action, unless a separately reviewed, idempotent confirmation design is implemented.
8. If the refreshed price exceeds the previously accepted maximum or changes materially, ask the user to review and confirm.
9. Clear expired, consumed, invalid, or abandoned purchase context. Avoid exposing sensitive payment data in local storage, URLs, logs, or analytics.
10. Ensure the insufficient-balance path resets loading states, buttons, stream state, and stale active-verification references correctly.

**Acceptance:** A user with $0.89 attempting a $0.90 purchase receives a useful shortfall/funding experience and can return to the same service after funding without rebuilding the selection journey.

### Workstream C — Enforce provider-specific minimums at every funding entry point

1. Trace every wallet funding route and supported method: Paystack card/Checkout channels, crypto intents, and any compatibility/legacy endpoints.
2. Record the actual provider request currency and amount units. The inspected Paystack service currently sends NGN minor units after USD→NGN conversion; do not validate that request against a USD minimum.
3. Establish a provider-specific minimum configuration keyed by provider + market + currency + collection channel (and asset/network for crypto). Seed values from current official provider documentation, then verify merchant-dashboard/account enablement and actual provider validation responses.
4. Do not add Flutterwave as an available method in documentation or UI until a real integration, credentials/configuration, server-side initialization, webhook verification, settlement reconciliation, and tests exist.
5. Enforce the resolved minimum server-side before creating checkout/payment/crypto intent records. Ensure all aliases and legacy endpoints call the same validation service.
6. Keep `GET /api/.../methods` metadata and wallet UI minimum labels/presets synchronized with the server-resolved rule. If the minimum cannot be resolved safely, fail closed with a clear method-unavailable/configuration response rather than inventing a value.
7. Ensure custom amount inputs and direct HTTP requests cannot bypass validation. The user must not pay an additional NAMASKAH-created transfer or processing surcharge.
8. Treat provider fees as provider-owned. Do not subtract them a second time from the wallet credit or add them to the requested deposit unless the provider's configured fee-bearer model explicitly charges the customer and the provider returns that amount. Persist provider-reported charged/fee/net-settlement fields separately when available.
9. Validate decimal precision in the target currency's minor units, supported currency, finite positive amounts, conversion rounding, and upper bounds.
10. Return structured errors containing method, currency, minimum, and submitted amount.

**Acceptance:** The server rejects an amount below the selected provider/currency/channel minimum and accepts the exact minimum. The current Paystack NGN path uses the verified NGN collection minimum for its NGN request; crypto uses its configured asset/network policy; no universal $5 rule remains. Flutterwave is documented as not integrated until implemented. A $0.90 verification purchase is unaffected.

### Workstream D — Protect balances against concurrent purchases

1. Audit the current ordering of:
   - Balance retrieval/check.
   - External provider number purchase.
   - Verification record creation.
   - Wallet debit and ledger writes.
2. Prevent two concurrent purchase requests from both relying on the same spendable balance.
3. Design a safe reservation/debit strategy that accounts for the external provider call. Do not hold a database transaction/row lock open across a slow network call unless the existing architecture and operational limits explicitly justify it.
4. Prefer a short atomic reservation or conditional debit with a durable reservation/hold record and a clear lifecycle:
   - Reserved/held.
   - Provider purchase succeeded and debit finalized.
   - Provider purchase failed and reservation released/refunded.
   - Provider outcome unknown/timed out and reservation remains reconcilable until the outcome is known.
5. Ensure the reservation cannot make the user's spendable balance negative and that every release/finalization is idempotent.
6. If a simpler row-lock/conditional-update design is selected, document why it remains safe across provider timeouts, process crashes, and retries.
7. Apply the same financial invariant to all purchase entry points, not only the streaming route.
8. Preserve admin/TextVerified balance semantics and free-verification handling.

**Acceptance:** Concurrent requests whose combined cost exceeds the available balance cannot both complete as paid purchases. No race may create a negative wallet balance or duplicate debit.

### Workstream E — Idempotency and duplicate-request protection

1. Add or verify an idempotency mechanism for purchase initiation, tied to the authenticated user and a unique client/request key.
2. Repeated submissions, network retries, browser refreshes, SSE reconnects, and provider callback retries must not create duplicate provider purchases or wallet debits.
3. Store and validate the request identity and outcome durably for the required retention period.
4. Reject reuse of an idempotency key with materially different purchase parameters.
5. Make payment initialization and settlement verification idempotent as well.
6. Ensure a client aborting an SSE connection does not imply that the provider operation was cancelled or that a committed purchase can be safely repeated.

**Acceptance:** Replaying the same purchase request returns or reconciles the original outcome; it does not create a second number or debit.

### Workstream F — Transaction integrity, refunds, and provider uncertainty

1. Review the complete purchase lifecycle and all transaction/ledger writes, including legacy transaction parity and verification foreign keys.
2. Ensure wallet balance mutation, debit/reservation ledger entry, and verification linkage are committed consistently.
3. Ensure failures roll back uncommitted changes and do not leave orphaned debit records, verification records, or misleading success states.
4. Review the existing refund service and refund eligibility rules for provider failures, price overages, cancellations, and duplicate callbacks.
5. Make refunds and reservation releases idempotent and auditable.
6. Treat provider timeout/unknown outcomes distinctly from definite provider failure:
   - Do not tell the user the purchase failed if the provider may have completed it.
   - Do not release reserved funds until the provider outcome is safely resolved.
   - Reconcile uncertain outcomes through the existing recovery worker or a documented durable mechanism.
7. Ensure a successful provider purchase cannot be displayed as successful before the financial operation is safely committed.
8. Ensure a definite provider failure does not leave the user's funds permanently deducted.
9. Record clear reason codes and correlation IDs for support and reconciliation without logging secrets or payment credentials.

**Acceptance:** Every purchase reaches one auditable final financial outcome: debit finalized, reservation released/refunded, or explicitly pending reconciliation. No duplicate charge/refund is possible.

### Workstream G — API contracts and frontend error handling

1. Standardize structured purchase failure responses for insufficient balance, price changed, no inventory, provider failure, timeout/unknown outcome, and validation failure.
2. Include only the information required by the client: reason code, safe message, current available balance, required amount, shortfall, and relevant correlation/context ID.
3. Keep HTTP and SSE failure semantics consistent.
4. Ensure the frontend handles both streaming and non-streaming purchase paths.
5. Do not infer insufficient balance from HTTP status alone where a more specific error code is available.
6. Preserve the current no-inventory and provider-error handling.
7. Ensure stream termination, cancellation, page navigation, and retry paths clean up timers, readers, controllers, and loading indicators.

### Workstream H — Observability and operational safety

1. Add structured logs/metrics for purchase attempts, affordability outcomes, reservations, debits, releases, provider outcomes, funding redirects, and payment validation failures.
2. Correlate events using a purchase/request ID without exposing sensitive user or payment information.
3. Add monitoring for negative-balance prevention, stuck reservations, duplicate idempotency conflicts, orphaned verification records, and unresolved provider outcomes.
4. Ensure alerts are actionable and do not create noisy per-request notifications.
5. Update operational/reconciliation guidance as part of the later documentation update; this task file is the implementation source of truth for now.

## 5. Required automated tests

Add focused unit, integration, and API/frontend tests. Reuse the repository's existing test conventions and fixtures.

### Purchase affordability boundaries

- Balance $0.91, price $0.90: purchase proceeds; no wallet redirect/funding prompt.
- Balance $0.90, price $0.90: purchase proceeds.
- Balance $0.89, price $0.90: purchase is rejected with an insufficient-balance reason and exact $0.01 shortfall.
- Balance $2.00, price $1.50: purchase proceeds.
- Balance $0.00, paid service: insufficient balance.
- Free verification entitlement: follows existing free path without a $5 wallet requirement or unintended debit.
- Admin/TextVerified balance path: existing semantics remain intact.
- Price changes above accepted maximum: purchase stops for explicit confirmation.

### Deposit minimum

- $4.99: rejected server-side for every applicable funding method.
- $5.00: accepted.
- Invalid, zero, negative, non-finite, malformed, and unsupported-precision values: rejected.
- Client bypass/direct API request: still rejected below minimum.
- Payment method minimum metadata matches enforced rules.
- Currency conversion and currency-specific validation are correct.

### Concurrency and idempotency

- Two simultaneous purchases whose combined costs exceed the balance: at most the affordable purchase set succeeds.
- Concurrent requests cannot create a negative balance.
- Duplicate request with same idempotency key: no duplicate provider purchase/debit.
- Same key with different parameters: rejected safely.
- Retry after a timeout/unknown provider result: reconciles original operation.
- Duplicate provider callback/refund: no duplicate credit.

### Failure and recovery

- Definite provider failure releases reservation or refunds exactly once.
- Provider timeout/unknown result remains safely reconcilable.
- Database failure does not leave inconsistent ledger/verification state.
- Insufficient-balance UI displays price, balance, and exact shortfall; if it presents a funding option, it shows the currently resolved minimum for that selected provider/currency/channel rather than a hardcoded $5.
- Wallet return restores the selected service context, refreshes price/availability, and requires explicit purchase confirmation.
- Expired/invalid purchase context is safely discarded.
- UI resets loading state and permits a valid retry after each definite failure.

## 6. Manual acceptance walkthrough

Use a test account and a controlled provider/test environment. Do not use real paid provider inventory for boundary tests unless explicitly approved.

1. Set wallet balance to $0.91 and choose a service whose final user price is $0.90. Click the purchase action. Confirm the provider purchase path begins and no wallet funding page/modal is shown.
2. Verify the resulting debit is exactly $0.90 and the remaining balance is $0.01.
3. Repeat with balance exactly $0.90. Confirm success and a zero remaining balance.
4. Repeat with balance $0.89. Confirm no provider purchase is initiated, and the user receives the contextual insufficient-balance recovery.
5. Follow the funding action. Confirm a deposit below the selected provider/currency/channel minimum is rejected and the exact configured minimum is accepted. For the current Paystack NGN route, verify the NGN amount sent to Paystack rather than comparing a USD input to an NGN threshold. Confirm crypto uses its own configured policy.
6. Complete a test funding flow. Return to the same selected service. Confirm the price and stock are refreshed and the user explicitly confirms the purchase.
7. Change the service price during the recovery interval. Confirm the user is asked to review/accept the new price.
8. Trigger concurrent purchase attempts and duplicate retries. Confirm no overspending, duplicate number acquisition, or duplicate debit.
9. Simulate provider definite failure, timeout/unknown outcome, and database failure. Confirm each path reconciles safely and presents an accurate status.

## 7. Scope boundaries and implementation discipline

- Implement the smallest coherent change that secures the full financial lifecycle; avoid unrelated UI redesign or broad billing refactors.
- Trace existing services, models, migrations, API routes, and background recovery mechanisms before adding new abstractions.
- Reuse established ledger, refund, payment, and verification patterns where they are sound.
- Do not invent, globally hardcode, or silently override provider minimums.
- Do not apply any deposit minimum to verification purchases.
- Do not bypass price-change protections, provider availability checks, fraud/rate limits, or existing entitlement rules.
- Do not mark a test as passed unless it was actually run and its result recorded.
- If CI/runtime limits block tests, record the exact blocked checks as **Not tested / blocked**, continue with feasible static checks, and do not claim full verification.
- Review migration compatibility and deployment order if schema changes are needed.
- Keep secrets, provider credentials, and payment data out of commits, logs, screenshots, and test fixtures.

## 8. Definition of done

- [ ] $0.91 balance can buy a $0.90 service directly from the service-list verification journey.
- [ ] Exact-balance purchases are allowed.
- [ ] Insufficient-balance purchases are rejected before an unreserved provider purchase can create an unfunded obligation.
- [ ] Insufficient-balance recovery clearly explains the shortfall and offers wallet funding.
- [ ] The selected service context survives funding navigation safely and is revalidated on return.
- [ ] The user explicitly confirms the refreshed purchase after funding.
- [ ] Provider-specific minimums are enforced server-side for each supported funding rail, currency, and channel.
- [ ] No universal $5 deposit rule is applied; provider minimums are never used as purchase eligibility rules.
- [ ] No Flutterwave capability is claimed until an actual integration is present and verified.
- [ ] No NAMASKAH-added payment/transfer fee is charged; provider-reported fees and net settlement are handled as separate reconciliation values.
- [ ] Concurrent purchase attempts cannot overspend the wallet.
- [ ] Purchase and payment initiation are idempotent.
- [ ] Provider failures, timeouts, refunds, and reservation releases reconcile safely.
- [ ] Ledger, verification, and wallet records remain consistent.
- [ ] Automated boundary, deposit, concurrency, idempotency, and recovery tests are added.
- [ ] Relevant tests/static checks are run and accurately reported.
- [ ] No unrelated documentation overhaul is included in this implementation commit. Update the task/status/index/changelog documentation in the subsequent documentation pass, after implementation review.

## 9. Suggested implementation sequence

1. Map every purchase and funding entry point; document the existing financial lifecycle in code comments or implementation notes where needed.
2. Add/confirm monetary validation and boundary tests before changing behaviour.
3. Implement atomic wallet reservation/debit and idempotency design.
4. Align provider purchase, verification persistence, ledger, and refund/reconciliation behaviour.
5. Enforce the provider/currency/channel-specific minimum on all server-side funding initialization paths.
6. Implement structured insufficient-balance recovery and safe purchase-context restoration.
7. Add integration/frontend tests and run the relevant test suite.
8. Perform the manual acceptance walkthrough in a controlled environment.
9. Review the diff for compatibility, migration/deployment needs, and unintended changes.
10. In a separate follow-up documentation pass, update the active task/sprint/status index and changelog based on what was actually implemented and verified.

---

**Core invariant:** A verification purchase is affordable when the user's available spendable balance covers the actual final purchase price. Deposit minimums are provider-, currency-, channel-, and account-specific; none may be applied to purchase eligibility, and NAMASKAH does not add a separate payment/transfer fee.
