# Vrenum iOS — AltStore Delivery

**Branch**: `ios/altstore-delivery`
**Merge policy**: NOT merged to `main` until all phases pass and device testing is signed off
**Target**: iPhone (iOS 16+), distributed via AltStore / AltServer sideload
**Backend**: `https://vrenum.app` (existing FastAPI, minor additions noted in Backend Changes section)
**Last repo baseline**: 2708 tests collected, 1 collection error fixed (`smoke` marker added to `pytest.ini`)

---

## What this delivers

A fully native iPhone app for Vrenum SMS — login, wallet, SMS verification, real-time notifications, support tickets, disputes, and settings — distributed outside the App Store via AltStore so users sideload it with AltServer on their Mac/PC.

---

## Branch strategy

```
main
 └── ios/altstore-delivery          ← all iOS work lives here
      ├── ios/Vrenum/               ← Xcode project root
      │   ├── DictationStream.swift ← WS keepalive + ticket refresh ✅
      │   ├── SessionStore.swift    ← Keychain auth + 401 re-exchange ✅
      │   ├── BackgroundUpload.swift← durable receipts ✅
      │   ├── PhoneDub.swift        ← segment checkpoints ✅
      │   └── SmokeTransport.swift  ← health-gated transport ✅
      └── tasks/ios-altstore-delivery.md  ← this file
```

**Rules:**
- Every PR targets `ios/altstore-delivery`, never `main`
- Each phase gets its own sub-branch: `ios/phase-1-project`, `ios/phase-2-auth`, etc.
- `main` PR is opened only after Phase 6 (device sign-off) is complete

---

## AltStore distribution — how it works

AltStore re-signs the `.ipa` with the user's personal Apple developer certificate (free tier, 7-day expiry) or a paid certificate (1-year). Users install AltServer on their Mac/PC, connect iPhone via USB or Wi-Fi, and AltStore refreshes the app automatically.

**What we ship:**
1. A signed `.ipa` file
2. An `AltStore source JSON` (`altstore-source.json`) hosted at a stable URL (e.g. `https://vrenum.app/ios/altstore-source.json`)
3. A one-page install guide linked from `vrenum.app/ios`

**Certificate options for users:**

| Option | Cost | Expiry | Re-sign needed |
|--------|------|--------|----------------|
| Free Apple ID | $0 | 7 days | Auto via AltStore |
| Apple Developer ($99/yr) | $99/yr | 1 year | Manual or CI |
| ESign / Scarlet (3rd party) | varies | varies | Per provider |

---

## Xcode project setup

**File:** `ios/Vrenum/Vrenum.xcodeproj`

| Setting | Value |
|---------|-------|
| Bundle ID | `app.vrenum.ios` |
| Deployment target | iOS 16.0 |
| Swift version | 5.9 |
| Xcode minimum | 15.0 |
| Architectures | arm64 (device only — no simulator slice in release IPA) |
| Signing | Manual — no automatic provisioning |
| Entitlements | Keychain sharing OFF (single app), Background modes: fetch + remote notifications + background processing |
| Capabilities | Push Notifications, Background App Refresh, Keychain |

**Info.plist additions required:**
```xml
<key>NSAppTransportSecurity</key>
<dict>
    <key>NSAllowsArbitraryLoads</key><false/>
</dict>
<key>UIBackgroundModes</key>
<array>
    <string>fetch</string>
    <string>remote-notification</string>
    <string>processing</string>
</array>
<key>BGTaskSchedulerPermittedIdentifiers</key>
<array>
    <string>app.vrenum.ios.upload-recovery</string>
</array>
```

---

## Phase plan

### Phase 1 — Xcode project scaffold
**Branch:** `ios/phase-1-project` ✅

- [x] Create `ios/Vrenum/Vrenum.xcodeproj` with SwiftUI lifecycle (`VrenumApp.swift`)
- [x] `.gitignore` already updated — `*.xcuserstate`, `DerivedData/`, `ios/build/`, `*.ipa` excluded ✅
- [x] Wire the 5 existing Swift files into the project target (moved to `Networking/` group)
- [x] Create `VrenumApp.swift` — `@StateObject` for SessionStore, SmokeTransport, DictationStream
- [x] Create `AppDelegate.swift` — handles `application(_:handleEventsForBackgroundURLSession:)` for BackgroundUpload
- [x] Add `Config.swift` — `baseURL` points to `https://vrenum.app`, DEBUG scheme hits `localhost:8000`
- [x] Stub views for all 5 tabs (Phase 3 fills them in)
- [x] `Info.plist` — background modes, ATS, BGTaskSchedulerPermittedIdentifiers
- [x] `Vrenum.entitlements` — associated domains, push environment
- [x] `ios/ExportOptions.plist` — ad-hoc export for AltStore IPA
- [x] 3 XCTest files: `NetworkingTests`, `SessionStoreTests`, `PhoneDubTests`
- [x] `project.pbxproj` validated clean (`plutil -lint`: OK)

**Deliverable:** ✅ Complete — project opens in Xcode, all files wired, 3 test files ready.

---

### Phase 2 — Auth screens
**Branch:** `ios/phase-2-auth`

**Backend endpoints used:**
- `POST /api/auth/login` → `SessionStore.store(accessToken:refreshToken:)`
- `POST /api/auth/register`
- `POST /api/auth/refresh` → called automatically by `SessionStore` on 401
- `POST /api/auth/logout` → `SessionStore.clear()`
- `GET /api/auth/me`

**Screens to build:**
- [ ] `LoginView` — email + password, calls `/api/auth/login`, stores tokens via `SessionStore`
- [ ] `RegisterView` — email + password, calls `/api/auth/register`
- [ ] `RootView` — switches between `LoginView` and `MainTabView` based on `SessionStore.isAuthenticated`
- [ ] `SplashView` — shown while `SessionStore` reads Keychain on cold launch

**Notes:**
- Google OAuth (`POST /api/auth/google`) — defer to Phase 5
- MFA (`/api/mfa/*`) — defer to Phase 5
- Password reset — defer to Phase 5
- On `SessionError.sessionExpired` thrown by `SessionStore`, pop to `LoginView` and show "Session expired, please log in again"

**Deliverable:** Can log in, tokens persist across app kill, 401 auto-refreshes.

---

### Phase 3 — Core tabs
**Branch:** `ios/phase-3-core-tabs`

Tab bar: **Dashboard · Verify · Wallet · Notifications · Settings**

#### Dashboard tab
**Endpoints:** `GET /api/auth/me`, `GET /api/wallet/balance`, `GET /api/verify/history`
- [ ] Balance card (credits remaining)
- [ ] Recent verifications list (last 5)
- [ ] Tier badge

#### Verify tab
**Endpoints:** `POST /api/verify/create`, `GET /api/verify/status/{id}`, `GET /api/verify/{id}/messages`
- [ ] Service + country picker (feeds from `GET /api/countries`, `GET /api/services`)
- [ ] "Get Number" button → calls `/api/verify/create`
- [ ] Number display screen with copy button
- [ ] SMS code display — driven by `DictationStream` `sms_received` event first, falls back to polling `GET /api/verify/status/{id}` every 5 s
- [ ] Cancel button → `POST /api/verify/cancel/{id}`

#### Wallet tab
**Endpoints:** `GET /api/wallet/balance`, `GET /api/wallet/transactions`, `POST /api/wallet/paystack/initialize`
- [ ] Balance display
- [ ] "Add Credits" → opens Paystack URL in `SFSafariViewController`
- [ ] Transaction history list

#### Notifications tab
**Endpoints:** `GET /api/notifications`, `POST /api/notifications/{id}/read`, `POST /api/notifications/mark-all-read`
- [ ] Notification list, unread badge on tab icon
- [ ] Real-time delivery via `DictationStream.messages`
- [ ] On reconnect: `fetchMissedNotifications()` already handles this — UI just subscribes to `messages`

#### Settings tab
**Endpoints:** `GET /api/auth/me`, `GET /api/tiers/current`, `POST /api/auth/logout`
- [ ] Profile info display
- [ ] Current tier display
- [ ] Logout button → `SessionStore.clear()` + navigate to `LoginView`

**Deliverable:** All 5 tabs functional against production backend.

---

### Phase 4 — Support, disputes, KYC uploads
**Branch:** `ios/phase-4-support`

**Endpoints:**
- `GET /api/support/tickets`, `POST /api/support/tickets` — support tickets
- `GET /api/disputes`, `POST /api/disputes` — disputes
- `POST /api/kyc/upload` — document upload

- [ ] Support tickets list + create new ticket
- [ ] Ticket detail with reply thread
- [ ] Disputes list + create dispute with evidence
- [ ] KYC document upload — uses `BackgroundUpload.upload(data:to:token:)` so upload survives app backgrounding
- [ ] On app launch: `BackgroundUpload.shared.recoverPending(token:)` called from `AppDelegate` after `SessionStore` loads token

**Deliverable:** Uploads survive kill/background, tickets refresh on WS reconnect.

---

### Phase 5 — Advanced features
**Branch:** `ios/phase-5-advanced`

- [ ] Google OAuth login (`POST /api/auth/google`) — `ASWebAuthenticationSession`
- [ ] MFA setup + verify (`/api/mfa/setup`, `/api/mfa/verify`)
- [ ] Password reset flow (`POST /api/auth/password-reset`)
- [ ] Tier upgrade flow (`POST /api/tiers/upgrade`) — opens Paystack in `SFSafariViewController`
- [ ] API keys management (`GET /api/keys`, `POST /api/keys/generate`, `DELETE /api/keys/{id}`) — Pro+ only
- [ ] Bulk verification via `PhoneDub` — segment-checkpointed, shows per-segment progress
- [ ] Voice verification (`POST /api/verify/voice/create`, status polling)
- [ ] GDPR export request (`POST /api/gdpr/export`)
- [ ] Push notifications — register device token via `POST /api/push/register`, handle `UNUserNotificationCenter` foreground delivery

**Deliverable:** Full feature parity with web dashboard.

---

### Phase 6 — AltStore packaging + device testing
**Branch:** `ios/phase-6-altstore`

#### Build the IPA

```bash
# Archive (no App Store signing)
xcodebuild archive \
  -project ios/Vrenum/Vrenum.xcodeproj \
  -scheme Vrenum \
  -configuration Release \
  -archivePath build/Vrenum.xcarchive \
  CODE_SIGN_IDENTITY="" \
  CODE_SIGNING_REQUIRED=NO

# Export unsigned IPA
xcodebuild -exportArchive \
  -archivePath build/Vrenum.xcarchive \
  -exportPath build/ \
  -exportOptionsPlist ios/ExportOptions.plist
```

`ios/ExportOptions.plist`:
```xml
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>method</key>
    <string>ad-hoc</string>
    <key>compileBitcode</key>
    <false/>
    <key>stripSwiftSymbols</key>
    <true/>
</dict>
</plist>
```

#### AltStore source JSON

Host at `https://vrenum.app/ios/altstore-source.json`:

```json
{
  "name": "Vrenum",
  "identifier": "app.vrenum.altstore-source",
  "apps": [
    {
      "name": "Vrenum SMS",
      "bundleIdentifier": "app.vrenum.ios",
      "developerName": "Vrenum",
      "subtitle": "SMS Verification Platform",
      "localizedDescription": "Get virtual phone numbers for SMS verification. Supports 50+ services across multiple countries.",
      "iconURL": "https://vrenum.app/static/icons/icon-512x512.png",
      "tintColor": "4CAF50",
      "screenshotURLs": [],
      "versions": [
        {
          "version": "1.0.0",
          "date": "2026-12-01",
          "localizedDescription": "Initial release",
          "downloadURL": "https://vrenum.app/ios/Vrenum-1.0.0.ipa",
          "size": 0
        }
      ]
    }
  ]
}
```

- [ ] Host `altstore-source.json` at the URL above (add static route to FastAPI or serve via nginx)
- [ ] Host signed `.ipa` at `https://vrenum.app/ios/Vrenum-{version}.ipa`
- [ ] Add `/ios` landing page to `templates/ios_install.html` with AltStore install instructions

#### Device testing checklist

- [ ] Install via AltStore on a physical iPhone (iOS 16, 17, 18)
- [ ] Cold launch → Keychain token loads → lands on Dashboard (not Login)
- [ ] Kill app mid-upload → relaunch → `recoverPending` resumes upload
- [ ] Put phone in airplane mode → come back online → `SmokeTransport` re-probes, `DictationStream` reconnects, missed notifications appear
- [ ] Force 401 (expire token manually in DB) → app silently refreshes and retries
- [ ] Background the app for 10 min → return → WS reconnects, notifications badge updates
- [ ] AltStore 7-day re-sign → app continues working after re-sign

**Deliverable:** Signed IPA + source JSON live, device checklist 100% green.

---

## Backend changes required

The existing backend needs **three additions** before the iOS app is fully functional:

### 1. CORS — WebSocket upgrade passthrough

Native apps don't send an `Origin` header. The `cors_origins` list in `main.py` is fine for REST, but `SecurityHeadersMiddleware` (`app/middleware/security.py`) must not reject WebSocket upgrade requests that lack an `Origin` header.

**Action:** In `SecurityHeadersMiddleware`, skip origin validation when `connection: upgrade` + `upgrade: websocket` headers are present.

### 2. `POST /api/auth/refresh` must return `refresh_token` in body

`SessionStore.exchangeRefreshToken()` decodes:
```swift
struct TokenBody: Decodable {
    let accessToken: String
    let refreshToken: String?   // ← must be present or existing token reused
}
```
Check the refresh endpoint response. If it only returns `access_token`, either add `refresh_token` to the response or the Swift code already handles `nil` by reusing the stored token — confirm which path is live.

**File:** `app/api/core/auth_enhanced.py` or `app/api/auth_routes.py` — whichever handles `POST /api/auth/refresh`.

### 3. AltStore static file hosting

Add to nginx (`deploy/nginx/nginx.conf`):
```nginx
location /ios/ {
    alias /var/www/vrenum/ios/;
    add_header Access-Control-Allow-Origin *;
    add_header Content-Disposition inline;
}
```
Create `/var/www/vrenum/ios/` on the server and drop `altstore-source.json` + `Vrenum-{version}.ipa` there.

### 4. Push notification device token registration

Phase 5 requires `POST /api/push/register` to accept an APNS device token. The existing OneSignal integration (`app/services/onesignal_service.py`) handles this indirectly — confirm whether a direct APNS token endpoint exists or if the iOS app should use the OneSignal SDK instead.

**Decision needed before Phase 5 starts.**

---

## File structure (end state)

```
ios/
├── Vrenum/
│   ├── Vrenum.xcodeproj/
│   ├── Vrenum/
│   │   ├── VrenumApp.swift
│   │   ├── AppDelegate.swift
│   │   ├── Config.swift
│   │   ├── Networking/
│   │   │   ├── DictationStream.swift   ✅
│   │   │   ├── SessionStore.swift      ✅
│   │   │   ├── BackgroundUpload.swift  ✅
│   │   │   ├── PhoneDub.swift          ✅
│   │   │   └── SmokeTransport.swift    ✅
│   │   ├── Views/
│   │   │   ├── Auth/
│   │   │   │   ├── LoginView.swift
│   │   │   │   ├── RegisterView.swift
│   │   │   │   └── SplashView.swift
│   │   │   ├── Dashboard/
│   │   │   │   └── DashboardView.swift
│   │   │   ├── Verify/
│   │   │   │   ├── VerifyView.swift
│   │   │   │   └── NumberDisplayView.swift
│   │   │   ├── Wallet/
│   │   │   │   └── WalletView.swift
│   │   │   ├── Notifications/
│   │   │   │   └── NotificationsView.swift
│   │   │   ├── Support/
│   │   │   │   ├── TicketsView.swift
│   │   │   │   └── DisputesView.swift
│   │   │   └── Settings/
│   │   │       └── SettingsView.swift
│   │   └── Models/
│   │       ├── User.swift
│   │       ├── Verification.swift
│   │       ├── Transaction.swift
│   │       └── Notification.swift
│   └── Vrenum.xcodeproj/
├── ExportOptions.plist
└── altstore-source.json
tasks/
└── ios-altstore-delivery.md        ← this file
```

---

## Repo hygiene (done on branch creation)

- `pytest.ini` — `smoke` marker added (fixes 1 collection error, 2708 tests now collect cleanly)
- `.gitignore` — iOS/Xcode entries added (`*.xcuserstate`, `DerivedData/`, `ios/build/`, `*.ipa`)
- Stale root docs deleted: `AD_PORTAL_TEST_REPORT.md`, `CLEANUP_COMPLETE.md`, `CONCURRENT_EXECUTION_COMPLETE.md`, `DEPLOYMENT_CHECKLIST.md`, `FINAL_STATUS.md`, `LOCAL_TESTING_COMPLETE.md`, `PROJECT_COMPLETION_SUMMARY.md`
- `ios/` and `tasks/` directories added and tracked

---

## iOS test strategy

The Python test suite covers the backend only. iOS-specific testing happens in Xcode:

| Layer | Tool | When |
|-------|------|------|
| Swift unit tests | XCTest | Each phase PR |
| Networking layer | XCTest + `URLProtocol` mock | Phase 1 |
| UI flows | XCUITest | Phase 3+ |
| Device integration | Physical iPhone, AltStore install | Phase 6 |

**Minimum per phase:** every new Swift file gets a corresponding `*Tests.swift` in `ios/Vrenum/VrenumTests/`. No phase PR merges to `ios/altstore-delivery` without green XCTest run.

---

## Progress tracker

| Phase | Description | Status |
|-------|-------------|--------|
| 0 | 5 networking files | ✅ Done |
| — | Repo hygiene + doc | ✅ Done |
| 1 | Xcode project scaffold | ✅ Done |
| 2 | Auth screens | ⬜ Not started |
| 3 | Core tabs (5) | ⬜ Not started |
| 4 | Support / disputes / uploads | ⬜ Not started |
| 5 | Advanced features | ⬜ Not started |
| 6 | AltStore packaging + device testing | ⬜ Not started |
| — | Merge to `main` | 🔒 Blocked until Phase 6 |
