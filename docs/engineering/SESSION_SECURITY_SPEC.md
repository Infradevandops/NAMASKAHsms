# SESSION SECURITY SPEC — Sprint M

**Created**: November 25, 2026
**Sprint**: M — Session Security Hardening
**Status**: 📋 Not started
**Tasks**: M-001 through M-010 (see `ACTIVE_SPRINT.md`)

---

## 1. Problem Summary

From the security assessment:

| Issue | Severity | Current state |
|-------|----------|---------------|
| Access token lives 24 hours | High | `jwt_expiration_hours = 24` in `config.py` |
| Refresh token returned in JSON body | High | Exposed to JS / XSS in `auth_routes.py` |
| Refresh token is a JWT (same secret) | High | One key leak = both tokens compromised |
| `session_manager.py` exists but is never called | Medium | Sessions not tracked server-side |
| `logout` in `api/core/auth.py` doesn't revoke JWT | High | Token stays valid until expiry after logout |
| Logout-all blocks ALL tokens regardless of `iat` | Medium | User permanently locked until Redis key expires |
| `session_timeout = 3600` in config is unused | Medium | No idle enforcement |
| Two duplicate login implementations | Medium | `auth_routes.py` vs `api/core/auth.py` |

---

## 2. Branch Strategy

### Why a dedicated branch

Every M-* change touches auth — the most sensitive path in the codebase. A dedicated branch means:
- `main` and `develop` are never in a broken auth state during the work
- The blocking CI job (M-010) only runs on this branch and on PRs targeting `develop`
- Each commit on the branch is reviewable in isolation
- If a fix introduces a regression, the branch is abandoned without touching production

### Branch flow

```
main (production)
 └── develop (integration)
       └── feature/session-security  ← all M-* work happens here
```

**Rules enforced via GitHub branch protection on `develop`:**
- PR required — no direct push
- `session-security` CI job must pass (status check, not `continue-on-error`)
- At least 1 approval before merge

### Commit order on `feature/session-security`

Each task is one atomic commit so the PR diff is readable:

```
M-001  config: shorten access token to 15min
M-002  auth: move refresh token to HttpOnly cookie
M-003  auth: opaque refresh token + wire session_manager
M-004  auth: add POST /api/auth/refresh endpoint
M-005  auth_service: fix logout-all iat comparison
M-006  api/core/auth: fix logout to call revoke_token
M-007  api/core/auth: remove duplicate login/register
M-008  dependencies: enforce 1h idle timeout via Redis
M-009  tests: add test_session_security.py
M-010  ci: add blocking session-security job
```

M-010 (CI job) is committed last so the gate only activates once the tests (M-009) exist.

---

## 3. CI Gate Design (M-010)

### Current problem

Every job in `ci.yml` has `continue-on-error: true`. This means CI never actually blocks a merge — it's advisory only. Sprint M introduces the first truly blocking job.

### New job: `session-security`

```yaml
session-security:
  name: Session Security Tests
  runs-on: ubuntu-22.04
  needs: [secrets-scan]
  # NO continue-on-error — this is a hard gate
  services:
    postgres:
      image: postgres:15
      env:
        POSTGRES_DB: vrenum_test
        POSTGRES_USER: postgres
        POSTGRES_PASSWORD: test_password
      ports: ["5432:5432"]
      options: >-
        --health-cmd pg_isready
        --health-interval 10s
        --health-timeout 5s
        --health-retries 5
    redis:
      image: redis:7-alpine
      ports: ["6379:6379"]
      options: >-
        --health-cmd "redis-cli ping"
        --health-interval 10s
        --health-timeout 5s
        --health-retries 5
  steps:
    - uses: actions/checkout@v4
    - uses: actions/setup-python@v5
      with:
        python-version: '3.11'
        cache: 'pip'
    - name: Install dependencies
      run: |
        pip install --upgrade pip wheel
        pip install -r requirements.txt --prefer-binary
        pip install -r requirements/requirements-test.txt --prefer-binary
    - name: Initialize test database
      env:
        DATABASE_URL: postgresql://postgres:test_password@localhost:5432/vrenum_test
        PGPASSWORD: test_password
      run: |
        until pg_isready -h localhost -p 5432 -U postgres; do sleep 2; done
        psql -h localhost -U postgres -c "DROP DATABASE IF EXISTS vrenum_test;"
        psql -h localhost -U postgres -c "CREATE DATABASE vrenum_test;"
        alembic upgrade head
    - name: Run session security tests
      env:
        DATABASE_URL: postgresql://postgres:test_password@localhost:5432/vrenum_test
        REDIS_URL: redis://localhost:6379/0
        SECRET_KEY: test-secret-key-for-ci-only-min-32-chars-long
        JWT_SECRET_KEY: test-jwt-secret-key-for-ci-only-min-32-chars-long
        ENVIRONMENT: testing
        TESTING: '1'
      run: |
        pytest tests/unit/test_session_security.py -v --tb=short
        # Exit code propagates — no || true
```

### Branch protection settings (GitHub UI)

On `develop`:
- ✅ Require status checks to pass before merging
- ✅ Add `Session Security Tests` as a required check
- ✅ Require branches to be up to date before merging
- ✅ Require pull request reviews (1 approval)

This means: a PR from `feature/session-security` → `develop` cannot be merged until the `session-security` job is green.

---

## 4. What Each Test Covers (M-009)

`tests/unit/test_session_security.py` must cover:

| Test | Asserts |
|------|---------|
| `test_access_token_ttl` | JWT `exp` is ≤ 15 minutes from `iat` |
| `test_refresh_token_is_opaque` | Refresh token cannot be decoded as JWT |
| `test_refresh_token_not_in_response_body` | Login response JSON has no `refresh_token` key |
| `test_refresh_token_in_httponly_cookie` | Login response sets `refresh_token` cookie with `httponly=True`, `secure=True` |
| `test_refresh_endpoint_issues_new_access_token` | `POST /api/auth/refresh` with valid cookie returns new access token |
| `test_refresh_endpoint_rejects_missing_cookie` | `POST /api/auth/refresh` with no cookie returns 401 |
| `test_logout_revokes_token` | After logout, the same access token returns 401 on `/api/auth/me` |
| `test_logout_all_respects_iat` | Token issued AFTER logout-all is accepted; token issued BEFORE is rejected |
| `test_idle_timeout_enforced` | Request with `last_active` > 1h ago returns 401 |
| `test_session_created_on_login` | `user_sessions` table has a row after login |

---

## 5. Implementation Notes Per Task

### M-001 — Shorten access token to 15min
```python
# config.py — replace jwt_expiration_hours
jwt_expiration_minutes: int = 15

@property
def jwt_expiry_seconds(self) -> int:
    return self.jwt_expiration_minutes * 60
```
Update all callers that reference `jwt_expiration_hours` to use `jwt_expiration_minutes`.

### M-002 + M-003 — Opaque refresh token in HttpOnly cookie
```python
# auth_routes.py login — after creating access_token
refresh_token = secrets.token_urlsafe(32)
create_session(db, str(user.id), ip_address, user_agent, refresh_token, expires_days=30)

response = JSONResponse(content={"access_token": access_token, "token_type": "bearer", "user": {...}})
response.set_cookie(
    "refresh_token", refresh_token,
    httponly=True, secure=True, samesite="lax", max_age=30 * 86400
)
return response
```

### M-004 — Refresh endpoint
```python
@router.post("/refresh")
async def refresh_token(request: Request, db: Session = Depends(get_db)):
    token = request.cookies.get("refresh_token")
    if not token:
        raise HTTPException(status_code=401, detail="No refresh token")
    session = get_session(db, token)  # checks is_active + expires_at
    if not session:
        raise HTTPException(status_code=401, detail="Invalid or expired session")
    user = db.query(User).filter(User.id == session.user_id).first()
    access_token = AuthService(db).create_user_token(user)
    return {"access_token": access_token, "token_type": "bearer"}
```

### M-005 — Fix logout-all iat comparison
```python
# auth_service.verify_token — replace the broken block
logout_at = redis.get(f"logout_all:{user_id_check}")
if logout_at:
    iat = payload.get("iat", 0)
    if iat <= float(logout_at):
        return None
```
Store on logout-all: `redis.setex(f"logout_all:{user_id}", 86400 * 30, str(datetime.now(timezone.utc).timestamp()))`

### M-008 — Idle timeout
```python
# dependencies.py get_current_user_id — after successful token verification
import time
idle_key = f"last_active:{user_id}"
last = redis.get(idle_key)
if last and (time.time() - float(last)) > settings.session_timeout:
    raise HTTPException(status_code=401, detail="Session expired due to inactivity")
redis.setex(idle_key, settings.session_timeout + 60, str(time.time()))
```

---

## 6. Merge Checklist

Before opening PR `feature/session-security` → `develop`:

- [ ] All 10 tests in `test_session_security.py` pass locally
- [ ] `session-security` CI job green on the branch
- [ ] No `continue-on-error` on the new job
- [ ] `alembic upgrade head` runs cleanly (no new migrations needed — `user_sessions` table already exists)
- [ ] Existing `test_auth_service.py` still passes (no regressions)
- [ ] Cookie attributes verified: `httponly=True`, `secure=True`, `samesite="lax"`
- [ ] `app/api/core/auth.py` duplicate login removed or stubbed to redirect

Before merging `develop` → `main`:
- [ ] Full CI green (all jobs)
- [ ] Manual smoke: login → check cookie → call `/api/auth/refresh` → logout → confirm 401
