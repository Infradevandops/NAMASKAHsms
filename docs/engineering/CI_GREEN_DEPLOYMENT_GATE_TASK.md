# CI Green-Gate and Safe Automatic Production Deployment Task

**Repository:** `Infradevandops/NAMASKAHsms`  
**Target branch:** `main`  
**Assessment date:** 30 November 2026  
**Status:** Implementation in progress — CI/deployment gates and funding safeguards pushed; release verification remains open  
**Related task:** [Single Verification Purchase and Wallet Funding](SINGLE_VERIFICATION_PURCHASE_AND_WALLET_FUNDING_TASK.md)

---

## Implementation status — 30 November 2026

This ledger distinguishes repository changes from checks that have actually passed. A workflow definition being committed is not proof that the workflow is green.

### Implemented in the repository

| Workstream | Implementation now present | Verification state |
|---|---|---|
| CI-2 — truthful required checks | Renamed workflow to **CI Gate**; added blocking secrets, quality, dependency audit, frontend, Python, E2E and CodeQL jobs; added aggregate `required-checks`; removed the old failure-swallowing job configuration | Awaiting a complete successful run |
| CI-3 — test environment | PostgreSQL 15 and Redis 7 services; strict Alembic upgrade/check; pytest timeout plugin pinned; complete supported Python test-directory discovery; pytest output retains exit status with `pipefail` | Awaiting run results and any fixture repairs |
| Frontend tests | Removed Jest `--passWithNoTests` from required scripts | Awaiting run results |
| CI-4 — deployment authorization | Deployment now listens only to completed **CI Gate** runs; validates workflow ID `182845832`, main branch, success conclusion and a 40-character SHA; manual dispatch removed; stale SHA is rejected; server checks out the tested SHA rather than `origin/main` | Awaiting a successful CI-to-deploy demonstration |
| Migration gate | Production `alembic upgrade head` and `alembic check` are strict; migration errors stop deployment | Not yet exercised against production |
| CI-5 — post-deploy smoke | Replaced purchase/provider-dependent checks with read-only production health and page checks; smoke failure is blocking | Awaiting successful deployment and smoke run |
| Purchase balance | Balance comparison and debit now normalize USD values to decimal cents; $0.91 against a $0.90 service leaves $0.01 | Unit/integration tests added; awaiting CI |
| Paystack funding | Removed the universal $5 schema/UI floor; actual rounded NGN minor-unit charge is checked against configurable `PAYSTACK_MIN_COLLECTION_NGN` (default reference: NGN 50) before a pending checkout record is created; methods metadata exposes the computed USD input minimum and NGN charge currency | Tests added; merchant configuration still requires confirmation |
| Crypto funding | Each BTC/ETH/SOL/LTC rail now requires its own configured `CRYPTO_MINIMUM_USD_*` and address; missing minimum disables that rail; below-minimum requests are rejected before pending intent creation | Unit tests added; production values remain intentionally unset until network/settlement policy is approved |

### New regression tests committed

- `tests/unit/test_purchase_balance_boundaries.py`
- `tests/unit/test_wallet_funding_minimums.py`
- `tests/unit/test_payment_fee_accounting.py`
- `tests/integration/test_single_purchase_wallet_funding.py`
- `tests/integration/test_wallet_funding_provider_limits.py`

Still required before the purchase/funding P1 can be closed:

- `tests/e2e/test_single_verification_purchase.py`
- `tests/frontend/unit/wallet-funding-recovery.test.js`

### P1 blockers and constraints still open

1. **CI evidence:** the new workflow has not yet completed a full green run. The known session-revocation/Redis/schema failure must be fixed if it reproduces; do not weaken the 401 assertion.
2. **Production database credentials:** the previous production deploy failed Neon authentication. The deployment secret/environment must be corrected by the repository/server operator; no credentials are stored in Git.
3. **Branch ruleset:** ruleset `26335898` is active for `main`, but its current `required_status_checks` list is empty. The available GitHub connection can read this ruleset but cannot write repository rulesets. Add `CI Gate / required-checks` as a required check in repository settings and verify it.
4. **Rollback:** automatic rollback is not enabled. Production migration compatibility has not been demonstrated; reverting application code after a potentially incompatible schema migration is unsafe. Use backward-compatible expand/contract migrations, record a known-good SHA, then implement and rehearse rollback before claiming CI-5 complete.
5. **Release proof:** no production deployment or post-deploy smoke is claimed from these commits. The exact-SHA deployment must be exercised only after CI is green and the Neon secret is corrected.

## 1. Objective

Make GitHub Actions the authoritative quality and release gate for production.

**Production must deploy only the exact commit for which every required CI check has completed successfully.** A previous green commit, a manually dispatched workflow, a skipped job, a swallowed test failure, or a green workflow containing failed-but-ignored jobs must never authorize a deployment.

The target lifecycle is:

1. Pull request: run all required validation against the PR merge candidate.
2. Merge/push to `main`: run the same required checks against the resulting main commit.
3. CI: publish one stable aggregate required status, `CI Gate / required-checks`.
4. Deployment: start only after that exact main-branch CI run concludes `success`.
5. Deployment: fetch and deploy the exact tested SHA, not whichever commit happens to be at `origin/main` later.
6. Post-deploy verification: run production-safe health and critical-feature smoke tests.
7. If deployment health or critical smoke verification fails: mark deployment failed, preserve diagnostic evidence, and automatically roll back to the last known-good release where rollback is safe.

A green status must mean tests actually ran and passed. It must not mean a failing command was ignored.

---

## 2. Current CI/CD assessment

Workflows currently present:

- `.github/workflows/ci.yml`
- `.github/workflows/deploy.yml`
- `.github/workflows/feature-smoke.yml`
- `.github/workflows/codeql.yml`

### 2.1 Blocking problems found in `ci.yml`

| Area | Current configuration | Required correction |
|---|---|---|
| Secrets scan | `continue-on-error: true`; Gitleaks commands use `--exit-code 0` and `|| true` | Fail the job on a real secret finding; allow only reviewed, narrow false-positive exceptions |
| Code quality | `continue-on-error: true`; Flake8, Black and isort failures are swallowed with `|| true` | Syntax, lint and formatting failures must fail CI |
| Frontend unit tests | `continue-on-error: true`; Jest uses `--passWithNoTests` | Required and blocking; remove the no-tests success escape and assert tests were discovered |
| Python startup smoke | `continue-on-error: true`; pytest command ends in `|| true` | Required and blocking |
| Python unit tests | `continue-on-error: true`; pytest output is piped to `tee` without reliable `pipefail`, then `|| true` | Run the full intended suite; preserve exit code with `set -o pipefail`; no failure suppression |
| Unit test selection | CI uses a manually maintained subset of test paths, so many tests in `tests/unit/` never run | Run the complete supported unit suite; explicitly include newly added payment tests |
| Migrations | `alembic upgrade head` ends in `|| true` in test database setup | Migration failure must block |
| Integration tests | `continue-on-error: true`; failure is explicitly caught and converted to a warning | Required and blocking |
| E2E tests | `continue-on-error: true`; pytest failure ends in `|| true` | Critical journeys must be required; failures must not be swallowed |
| Coverage | Overall coverage floor is 30% | Preserve current baseline while fixing suite; raise target to at least 60% overall and 90% branch coverage for changed wallet/payment-critical modules |
| Test discovery | The CI job does not run all supported test directories | Explicitly run unit, API, security, integration, smoke, and release-critical E2E suites |

### 2.2 Deployment workflow problems found

Current `.github/workflows/deploy.yml`:

- Has a `workflow_run` trigger for CI completion, which is a good starting point.
- Also has `workflow_dispatch`, and its condition permits manual deployment without proving CI passed.
- The SSH script fetches `origin main` and resets to `origin/main`. That can deploy a newer SHA than the one tested by the triggering CI run.
- It runs `alembic check` in a conditional expression and continues when the check fails, reporting only a warning.
- It rebuilds/recreates the production services and checks `/health`, but does not implement a verified automatic rollback to the previous known-good SHA.

### 2.3 Post-deploy smoke problems found

Current `.github/workflows/feature-smoke.yml`:

- The actual smoke command has `continue-on-error: true`.
- The following reporting step always completes successfully, so a failed smoke can leave the overall workflow green.
- The smoke test requires dedicated credentials but missing credentials do not block the deployment workflow.
- It checks service stock/third-party provider reachability; transient external provider outages can be confused with an application deployment regression.
- Production smoke must remain read-only: no SMS purchase, wallet debit, real card charge, crypto deposit, refund, or other irreversible action.

### 2.4 Security workflow

Current `codeql.yml` uses `continue-on-error: true`. Security analysis should be a required release check. Configure the repository's code-scanning/security policy so actionable high/critical findings block release, with documented, expiring exceptions rather than a blanket non-blocking job.

### 2.5 Observed run evidence

- CI run for commit `8f6a33d5` failed on 29 November 2026 in `Session Security Tests`: `tests/unit/test_session_security.py::TestLogoutRevokesJWT::test_logout_blacklists_access_token` expected HTTP 401 after logout but received HTTP 200.
- The same failure log shows Redis connection refusals during the test, plus SQLite missing-table errors for `whitelabel_custom_domains`. The test environment/fixtures must provide the dependencies and schema required by the behaviour being tested; the test must not be weakened to accept HTTP 200.
- The same run reports `PytestConfigWarning: Unknown config option: timeout`, while `pytest.ini` configures `timeout = 30` and `requirements/requirements-test.txt` does not currently install `pytest-timeout`. Install and pin the intended plugin or remove the unsupported option; required CI must not leave test configuration warnings unresolved.
- CI run for commit `23f1f367` completed successfully on 29 November 2026.
- The 29 November production deployment run for `23f1f367` failed after the application never became healthy. Its logs show Alembic startup failing to authenticate to the configured Neon PostgreSQL database (`password authentication failed for user 'neondb_owner'`). This is a deployment/environment/configuration failure, not a reason to bypass health checks.
- CodeQL runs have completed successfully in the inspected recent history, but the workflow is configured as non-blocking.
- The repository API did not provide verifiable required-check branch-protection settings in this assessment. Required status checks must be explicitly configured and verified in GitHub repository settings/rulesets.

Run references:
- [Failed CI — Session Security Tests](https://github.com/Infradevandops/NAMASKAHsms/actions/runs/46313296299)
- [Failed production deployment — database authentication / health check](https://github.com/Infradevandops/NAMASKAHsms/actions/runs/46316908951)
- [Successful CI run](https://github.com/Infradevandops/NAMASKAHsms/actions/runs/46315375196)

---

## 3. Required target workflow design

### 3.1 Pull request validation

Run all required checks for PRs targeting `main`. Do not deploy from a PR.

Required checks:

1. Secrets scan.
2. Python syntax and code-quality checks.
3. Dependency/security audit.
4. Frontend unit tests.
5. Python unit/API/security tests.
6. PostgreSQL/Redis integration tests.
7. Database migration validation.
8. Startup and health smoke tests.
9. Release-critical browser/E2E tests.
10. CodeQL/security analysis.
11. Aggregate `CI Gate / required-checks` job.

The aggregate job must use `needs` for every required job and fail if any required job is failed, cancelled, skipped unexpectedly, or unavailable. Optional reports may be non-blocking only if explicitly labelled optional and never included in release authorization.

### 3.2 Main branch validation

After merge, run the same required test set against the actual resulting `main` SHA. Do not assume that a PR's earlier green run is sufficient for a merge commit that may have a different SHA.

Use concurrency controls to avoid overlapping stale runs and stale deployments. A newer main commit must not be silently replaced by a delayed deployment of an older SHA.

### 3.3 Deployment authorization

- Remove the unconditional manual-dispatch bypass.
- If manual dispatch is retained for operational recovery, require an explicit SHA input and verify through GitHub Actions API that the exact SHA has a successful run of the designated CI workflow on `main`. It must not bypass CI.
- For `workflow_run`, validate the triggering workflow identity/ID, event, branch, conclusion, and exact `head_sha`.
- Deploy only the validated SHA. Pass the immutable SHA from the successful CI event into the SSH deployment script.
- On the server, fetch that exact commit and reset/deploy that exact SHA. Never deploy `origin/main` as a moving target.
- Record the deployed SHA in deployment output and a health/version endpoint or release metadata.
- Serialize production deployment with a concurrency group. Prevent stale runs from deploying after a newer main commit has become the selected release.
- Require environment protection/approval for sensitive production credentials where appropriate.

### 3.4 Migration and health gates

- Run `alembic upgrade head` against a clean CI PostgreSQL database without `|| true`.
- Run `alembic check` after migration and fail on schema drift.
- Validate migration upgrade from the supported prior schema where practical, not only from an empty database.
- Production deploy must stop if migrations fail. Do not continue with an incompatible application/schema combination.
- Add a bounded readiness loop that verifies application, database, and required Redis dependencies.
- On failure, collect logs and deployed SHA; do not report success.
- Implement rollback to the previous known-good release if the new release fails health or post-deploy critical smoke. Migration rollback must be considered separately; use backward-compatible expand/contract migrations and do not blindly downgrade destructive migrations.

### 3.5 Post-deploy verification

- Run only after a successful deployment.
- Fail the post-deploy workflow if any mandatory smoke check fails.
- Require configured smoke credentials before authorizing a release, or use a safe non-interactive service-account mechanism.
- Smoke account must be dedicated, least-privileged, monitored, and isolated from real user funds.
- Smoke must not perform a real verification purchase, initiate a payment, create a charge, submit a crypto deposit, request a refund, or consume paid provider resources.
- Separate application health from third-party provider availability. Provider outage should be reported as dependency degradation, not misreported as proof that the application deployment itself is broken; define which dependencies are release-critical.
- Verify login, authenticated read-only API access, wallet balance read, payment methods metadata, service catalogue response, and core page loading without mutating production state.
- On failure, alert the configured operator/admin channel and invoke the defined rollback policy.

---

## 4. Exact test files for the single-verification and wallet-funding change

The following existing tests must be included in the blocking CI suite and reviewed/expanded as needed:

### Existing unit tests

- `tests/unit/test_purchase_flow_fixes.py`
- `tests/unit/test_balance_service.py`
- `tests/unit/test_payment_service.py`
- `tests/unit/test_wallet_endpoints.py`
- `tests/unit/test_payment_idempotency.py`
- `tests/unit/test_payment_idempotency_schema.py`
- `tests/unit/test_payment_model_integrity.py`
- `tests/unit/test_crypto_payments.py`
- `tests/unit/test_provider_settlement_service.py`
- `tests/unit/test_refund_service.py`
- `tests/unit/test_pricing_enforcement.py`
- `tests/unit/test_pricing_fixes.py`
- `tests/unit/test_verification_cost_sync.py`
- `tests/unit/test_verification_pricing_service.py`
- `tests/unit/test_verification_flow.py`
- `tests/unit/test_tier_402_standardization.py`
- `tests/unit/test_transaction_service.py`
- `tests/unit/test_purchase_balance_boundaries.py`
- `tests/unit/test_wallet_funding_minimums.py`
- `tests/unit/test_payment_fee_accounting.py`

### Existing integration tests

- `tests/integration/test_payment_api_hardening.py`
- `tests/integration/test_payment_distributed_lock.py`
- `tests/integration/test_wallet_api.py`
- `tests/integration/test_wallet_functionality.py`
- `tests/integration/test_verification_api.py`
- `tests/integration/test_webhook_security.py`
- `tests/integration/test_core_flows.py`
- `tests/integration/test_user_journey.py`
- `tests/integration/test_database_operations.py`
- `tests/integration/test_redis_operations.py`
- `tests/integration/test_single_purchase_wallet_funding.py`
- `tests/integration/test_wallet_funding_provider_limits.py`

### Existing browser/frontend tests

- `tests/frontend/unit/verification-flow.test.js`
- `tests/frontend/unit/api-client.test.js`
- `tests/frontend/unit/api-retry.test.js`
- `tests/frontend/unit/error-messages.test.js`
- `tests/frontend/unit/response-validator.test.js`

### New tests required by this task

Create these test files; do not treat them as optional or replace them with manual-only verification:

- `tests/unit/test_purchase_balance_boundaries.py`
- `tests/unit/test_wallet_funding_minimums.py`
- `tests/unit/test_payment_fee_accounting.py`
- `tests/integration/test_single_purchase_wallet_funding.py`
- `tests/integration/test_wallet_funding_provider_limits.py`
- `tests/e2e/test_single_verification_purchase.py`
- `tests/frontend/unit/wallet-funding-recovery.test.js`

### Mandatory assertions in those tests

**Purchase balance boundaries**

- $0.91 balance / $0.90 final price: succeeds directly; remaining balance $0.01.
- $0.90 / $0.90: succeeds.
- $0.89 / $0.90: rejects with exact $0.01 shortfall.
- $0.00 / $0.90: rejects and returns a structured insufficient-balance response.
- A deposit minimum must never be consulted during purchase affordability.
- The same authoritative final price must be used for affordability, reservation/debit, ledger and confirmation.
- Price changes above the user's accepted maximum must require fresh explicit confirmation.
- Currency/decimal rounding must not introduce a hidden one-cent overcharge.

**Provider-specific funding minimums**

- Paystack NGN route validates the NGN amount actually sent to Paystack against the configured NGN collection minimum.
- Paystack USD route is not exposed unless the merchant account and request payload genuinely support USD collection; if enabled, use the USD collection minimum.
- Provider collection minimum and provider payout/transfer minimum are distinct settings and tests.
- Crypto funding validates a configurable minimum per asset/network; unsupported or unconfigured rails fail safely.
- Flutterwave must not be exposed as available until a real integration and its own provider-specific tests exist.
- Below-minimum amounts reject before creating a checkout or pending settlement record; exact-minimum amounts are accepted.
- NaN, infinity, zero, negative, malformed, unsupported precision, unsupported currency, and out-of-range amounts reject.
- A minimum from one provider, currency, country, or channel cannot leak into another route.

**Provider fee and wallet accounting**

- No NAMASKAH-created transfer/payment-processing surcharge is added.
- Provider-reported fees are recorded separately from the requested amount, charged amount, net settlement, and wallet credit where available.
- The provider fee is not deducted a second time from wallet credit.
- Wallet credit is based on the verified intended deposit amount and authoritative settlement data.
- Duplicate webhook/callback delivery cannot double-credit.
- A failed, cancelled, expired, or uncertain provider transaction follows the documented release/reconciliation lifecycle; uncertain outcomes must not be blindly refunded or credited twice.

**Concurrency, idempotency and failure handling**

- Concurrent purchases cannot spend the same balance twice.
- Reservation/debit is atomic and idempotent.
- Provider timeout after possible success enters a reconcilable pending/uncertain state.
- Definite provider failure releases the reservation safely.
- Duplicate purchase request, payment initialization, webhook, callback, refund, and settlement approval cannot duplicate financial effects.
- Admin/TextVerified balance semantics and free-verification entitlements remain unchanged.

**Frontend recovery**

- Sufficient balance never redirects to funding.
- Insufficient balance shows price, balance, shortfall and the selected rail's current minimum without hardcoded $5.
- Funding return restores the selected service context but re-fetches price, stock and eligibility.
- The user must explicitly confirm a new purchase after returning from funding; never auto-purchase.
- Provider errors and insufficient-balance responses use structured reason codes, not brittle message matching.

---

## 5. Required project-wide test suite

The current CI uses an incomplete manually curated list of Python tests. Replace that list with complete supported-suite discovery. The intended required commands should cover:

1. Python unit suite: `pytest tests/unit/`
2. API tests: `pytest tests/api/`
3. Security tests: `pytest tests/security/`
4. Integration suite: `pytest tests/integration/`
5. Startup and smoke suite: `pytest tests/smoke/`
6. Release-critical browser suite: `pytest tests/e2e/ -m "not slow"`
7. Frontend unit suite: `npm ci && npm run test:ci`

Do not automatically include load tests, manual test scripts, or destructive performance tests in every pull-request run. Keep them as separately scheduled/release-readiness workflows with explicit environments and thresholds.

Test infrastructure requirements:

- Python 3.11 as currently configured, with the same dependency lock/constraints in CI and deployment image.
- Node 20 (or the supported project runtime) and a committed lockfile; use `npm ci`.
- PostgreSQL 15 and Redis 7 services with health checks.
- Explicit test-only environment variables and fake provider credentials.
- No production database, production payment keys, or live provider charges in CI.
- Deterministic fixtures that create the schema required by middleware/security tests.
- Redis-backed tests must start Redis and verify it is reachable; do not silently fall back to a permissive mode when testing token revocation.
- Run migrations strictly before database-backed tests.
- Preserve pytest exit codes when uploading logs/artifacts. Use `set -o pipefail` when piping to `tee`.
- Upload test reports, coverage, and failure logs with `if: always()`; artifact upload must not mask the test result.

---

## 6. Code quality, dependency and security requirements

Required checks:

- Python syntax/import validation.
- Flake8 critical errors and agreed lint rules.
- Black formatting check.
- isort import ordering check.
- Frontend Jest suite must discover at least one test; no `--passWithNoTests` success fallback in required CI.
- Gitleaks secret detection; no blanket `continue-on-error`, `--exit-code 0`, or `|| true`.
- Dependency vulnerability audit for runtime and test dependencies; high/critical findings block unless an approved, scoped, expiring exception exists.
- CodeQL/security analysis as a required release check.
- Bandit or the agreed static security tool for high-confidence Python security findings.
- No hardcoded real credentials, tokens, private keys, production URLs with embedded credentials, or live payment secrets.
- Pin third-party GitHub Actions to reviewed immutable commit SHAs as a security-hardening follow-up; use Dependabot/Renovate to keep pins updated.
- Use least-privilege workflow permissions. PR workflows must not expose production deployment secrets, especially for forked PRs.

Do not lower test quality to obtain a green badge. Fix the code, fixtures, test setup, or genuine false-positive allowlist entry.

---

## 7. Branch protection and required checks

Configure GitHub branch protection/rulesets for `main`:

- Require pull requests before merge.
- Require `CI Gate / required-checks` to pass.
- Require the check to be up to date with the target branch before merge.
- Require review approval appropriate to the repository's governance.
- Do not allow administrators/bots to silently bypass the release gate except through a documented emergency process.
- Require conversation resolution if review comments are used.
- Prevent force-pushes and branch deletion.
- Verify the settings after configuration and record a screenshot or API/ruleset evidence in the handoff.

The current assessment could not verify that required status checks are configured. Treat this as an open release-readiness item until proven.

---

## 8. Implementation workstreams

### CI-1 — Establish the real baseline

- Run each current workflow and capture exact commit SHA, run URL, job conclusions and failure logs.
- Fix the Session Security Redis/revocation test failure without weakening the assertion.
- Resolve the production Neon credential/startup issue through deployment secret/environment correction; do not put credentials in repository files or logs.
- Record current full-suite test count, pass/fail/skip counts and coverage baseline.

### CI-2 — Make required CI truthful

- Remove all failure-suppressing `|| true` from required test, migration, lint, and security steps.
- Remove `continue-on-error: true` from required jobs.
- Fix shell pipelines to preserve command exit codes.
- Run all supported unit/API/security/integration/smoke tests rather than a stale allowlist.
- Add the new purchase/funding test files in Section 4.
- Make the aggregate required job fail on any missing or non-success required job.

### CI-3 — Repair test infrastructure

- Ensure PostgreSQL migrations and schema creation are strict.
- Ensure Redis is available to session revocation and cache-dependent tests.
- Fix fixtures/middleware so tests create all required tables (including whitelabel tables when that middleware is active).
- Separate unit tests that need mocks from integration tests that require real local service containers.
- Ensure all provider calls in CI are mocked or routed to provider sandbox environments with no real charges.

### CI-4 — Secure deployment authorization

- Remove manual deployment bypass.
- Validate CI workflow identity, branch, success conclusion and exact SHA.
- Deploy the tested immutable SHA.
- Add serialized deployments and stale-SHA protection.
- Record deployed SHA and previous known-good SHA.
- Make migration validation blocking.

### CI-5 — Post-deploy health, smoke and rollback

- Make post-deploy smoke failures fail the workflow.
- Replace ad hoc inline smoke generation with version-controlled tests where practical.
- Require safe dedicated smoke credentials.
- Keep smoke operations read-only and no-charge.
- Separate application health from optional external-provider availability.
- Implement and rehearse rollback to previous known-good SHA; document migration compatibility limitations.

### CI-6 — Enforce repository governance

- Configure required branch checks and PR protection.
- Make CodeQL and secret scanning meaningful release gates.
- Add dependency audit and narrow exception process.
- Add CI run links, deployed SHA and smoke result to release/handoff records.

---

## 9. Acceptance criteria — all required

### CI correctness

- [x] Required CI, CodeQL and post-deploy smoke jobs no longer use `continue-on-error: true`.
- [ ] No required command suppresses failure with `|| true`, `--exit-code 0`, `|| echo`, or a success fallback.
- [ ] Any required test failure makes the aggregate CI check fail.
- [ ] Any required job that is skipped unexpectedly prevents the aggregate gate from passing.
- [ ] All listed existing and new payment/purchase test files run in CI.
- [ ] Full supported Python unit/API/security/integration/smoke suites run and pass.
- [ ] Release-critical E2E and frontend unit suites run and pass; Jest cannot pass with zero discovered tests.
- [x] Pytest timeout configuration is backed by an installed, pinned `pytest-timeout` plugin; absence of runtime warning still requires run evidence.
- [ ] Migrations run and schema checks pass without ignored errors.
- [ ] Secret scan, code quality, dependency audit and CodeQL/security gates pass.
- [ ] Test and coverage reports are uploaded without hiding the originating exit code.

### Deployment correctness

- [ ] A failed, cancelled, skipped, pending, or missing CI run cannot deploy.
- [x] Manual deployment trigger removed; the only deployment trigger is the designated completed CI workflow.
- [ ] Deployment validates the CI workflow ID, main branch, successful conclusion and tested SHA.
- [x] Deployment script checks out the exact tested SHA, never a moving `origin/main` pointer.
- [ ] Stale deployment runs cannot overwrite a newer approved release.
- [x] Production migration upgrade/check failures stop deployment.
- [ ] Application readiness must pass before deployment is marked successful.
- [ ] Post-deploy smoke failure makes the release fail and triggers the defined rollback/incident path.
- [x] Post-deploy smoke is read-only and does not charge, debit, purchase, refund or mutate production financial data.
- [ ] Deployed SHA, health result, smoke result and workflow URLs are recorded.

### Business behaviour and regression safety

- [ ] $0.91 balance buys a $0.90 service directly.
- [ ] Deposit minimums remain provider/currency/channel-specific and do not affect purchase eligibility.
- [ ] No platform-added transfer/processing surcharge is introduced.
- [ ] Provider fee accounting cannot double-deduct fees or double-credit deposits.
- [ ] Idempotency, concurrency, refunds and uncertain settlement tests pass.

### Repository governance

- [ ] `main` requires the aggregate CI status check.
- [ ] PRs cannot merge while a required check is failing or pending.
- [ ] Branch protection/ruleset evidence is captured.
- [ ] A clean end-to-end demonstration shows: PR green → merge → main SHA green → exact SHA deployed → post-deploy smoke green.

**Definition of done:** Production auto-deploy is authorized only by a fully green, complete, exact-SHA CI run; every required check is truthful and blocking; the deployed SHA is traceable; and failed health/smoke verification cannot be reported as a successful release.

---

## 10. Implementation boundaries

- Do not weaken security tests or change expected behaviour just to obtain green CI.
- Do not use live payment credentials or real provider charges in automated tests.
- Do not allow a manual deployment button to bypass CI.
- Do not deploy `origin/main` after validating a different SHA.
- Do not classify a test as passed if it was skipped, swallowed, or never discovered.
- Do not turn every optional load/manual test into a PR blocker; keep required checks fast, deterministic and relevant.
- Do not mark this task complete until branch protection, exact-SHA deployment and post-deploy failure behaviour are verified with actual GitHub Actions runs.
