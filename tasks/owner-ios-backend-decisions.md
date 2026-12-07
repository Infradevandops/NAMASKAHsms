# OWNER TASK: iOS Backend Decisions (Required Before Phase 2 / Phase 5)

**ID**: iOS-BACKEND
**Owner**: You (code review + decision)
**Priority**: P1 — blocks iOS Phase 2 and Phase 5
**Status**: ✅ All 3 resolved
**Created**: December 7, 2026
**Resolved**: December 7, 2026

---

## Decision 1 — WebSocket Origin header ✅ Already solved

`SecurityHeadersMiddleware.__call__` gates on `scope["type"] != "http"` and passes WebSocket scopes straight through — no origin check, no change needed.

---

## Decision 2 — `POST /api/auth/token/refresh` ✅ Implemented

Added `POST /api/auth/token/refresh` to `app/api/auth_routes.py`.
- Reads `refresh_token` from JSON body (not cookie)
- Rotates the session: creates new token via `create_session`, invalidates old via `invalidate_session`
- Returns `{ access_token, refresh_token, token_type }`
- Existing `POST /api/auth/refresh` (cookie-based) untouched — web app unaffected

`SessionStore.swift` should call `POST /api/auth/token/refresh` with body `{"refresh_token": "..."}` and store both returned tokens.

---

## Decision 3 — Push notifications ✅ OneSignal SDK, one backend fix applied

- `onesignal_service.py` `send_to_user()` had `device_type == "web"` filter — removed. Now delivers to all active tokens (web, ios, android).
- iOS app: add OneSignal iOS SDK, call `OneSignal.login(userId)` after login. No new backend endpoint needed.
- `register_device()` already accepts `device_type="ios"` — no changes needed there.

**File to check**: `app/middleware/security.py` — `SecurityHeadersMiddleware`

**Issue**: Native iOS apps do not send an `Origin` header on WebSocket upgrade requests. If `SecurityHeadersMiddleware` validates `Origin` on all requests, `DictationStream.swift` connections will be rejected with 403.

**Action**:
1. Open `app/middleware/security.py`
2. Find where `Origin` is validated
3. Add this guard:
   ```python
   is_ws_upgrade = (
       scope.get("type") == "websocket" or
       headers.get("upgrade", "").lower() == "websocket"
   )
   if is_ws_upgrade:
       # skip origin check — native clients don't send Origin
       pass
   ```
4. Add a test: `test_ws_upgrade_without_origin_passes_middleware`

**Done when**: A WebSocket connect with no `Origin` header reaches the handler without 403.

---

## Decision 2 — `POST /api/auth/refresh` response shape (blocks Phase 2)

**File to check**: whichever file handles `POST /api/auth/refresh` — likely `app/api/core/auth_enhanced.py` or `app/api/auth_routes.py`

**Issue**: `SessionStore.swift` decodes:
```swift
struct TokenBody: Decodable {
    let accessToken: String
    let refreshToken: String?
}
```
If the endpoint only returns `access_token` and omits `refresh_token`, the Swift code reuses the stored refresh token (safe). But if it returns a **new** refresh token that is not passed back, the stored token becomes stale and the next refresh will fail with 401.

**Action**:
1. Find the refresh endpoint handler
2. Check what it returns — does it include `refresh_token` in the response body?
3. **If yes**: no change needed. Confirm field name matches `refresh_token` (snake_case — Swift's `JSONDecoder` with `.convertFromSnakeCase` handles this).
4. **If no**: either add `refresh_token` to the response, or confirm the backend issues single-use refresh tokens (rotation) — if so, the Swift code **must** receive and store the new one.

**Done when**: Confirmed response shape documented here:
- [ ] Returns `refresh_token`: YES / NO
- [ ] Token rotation enabled: YES / NO

---

## Decision 3 — Push notifications: OneSignal SDK vs direct APNS (blocks Phase 5)

**File to check**: `app/services/onesignal_service.py`

**Issue**: Phase 5 requires push notifications on iOS. Two options:

| Option | Pros | Cons |
|--------|------|------|
| **OneSignal SDK** (in iOS app) | Dashboard, segmentation, analytics, free tier | SDK adds ~5MB, requires OneSignal account |
| **Direct APNS** via `POST /api/push/register` | No third party, full control | Must build token registration endpoint + APNS cert management |

**Current state**: `onesignal_service.py` exists — OneSignal is already integrated on the backend for web push. Extending to iOS via OneSignal SDK is the path of least resistance.

**Action**:
1. Check if `onesignal_service.py` already handles mobile push (it likely does — OneSignal is cross-platform)
2. If yes: iOS app uses OneSignal SDK, calls `OneSignal.setExternalUserId(userId)` after login — no new backend endpoint needed
3. If no: create `POST /api/push/register` that stores APNS device token against user ID

**Decision to make**: OneSignal SDK or direct APNS?

**Done when**: Decision recorded here and Phase 5 task doc updated with the chosen approach.
