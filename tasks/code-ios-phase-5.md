# CODE TASK: iOS Phase 5 — Advanced Features

**Branch**: `ios/phase-5-advanced` (off `ios/phase-4-support`)
**Priority**: P1 — unblocks Phase 6
**Status**: 📋 Ready to start
**Scope**: 6 features + 1 test file

---

## Deliverables

### Features (6 implementations)

#### 1. Google OAuth Login
**File**: `ios/Vrenum/Vrenum/Views/Auth/LoginView.swift` (modify)
- Add "Sign in with Google" button
- Use `ASWebAuthenticationSession` to open Google OAuth flow
- POST `/api/auth/google` with `id_token`
- Store tokens via `SessionStore.store()`
- Test: `testGoogleOAuthLoginSucceeds`

#### 2. MFA Setup & Verify
**File**: `ios/Vrenum/Vrenum/Views/Settings/MFAView.swift` (new)
- Show MFA status (enabled/disabled)
- Setup button → POST `/api/mfa/setup` → show QR code
- Verify button → enter 6-digit code → POST `/api/mfa/verify`
- Disable button → POST `/api/mfa/disable`
- Test: `testMFASetupSucceeds`, `testMFAVerifySucceeds`

#### 3. Password Reset
**File**: `ios/Vrenum/Vrenum/Views/Auth/PasswordResetView.swift` (new)
- Email input → POST `/api/auth/password-reset`
- Show "Check your email" message
- Link in email opens app → verify token → new password form
- POST `/api/auth/password-reset/confirm` with token + new password
- Test: `testPasswordResetEmailSent`

#### 4. Tier Upgrade Flow
**File**: `ios/Vrenum/Vrenum/Views/Settings/UpgradeView.swift` (new)
- Show current tier + available upgrades
- Upgrade button → POST `/api/wallet/paystack/initialize` with tier metadata
- Open Paystack in `SFSafariViewController`
- On return, verify upgrade via GET `/api/tiers/current`
- Test: `testTierUpgradeInitiatesPayment`

#### 5. API Keys Management (Pro+ only)
**File**: `ios/Vrenum/Vrenum/Views/Settings/APIKeysView.swift` (new)
- List API keys with last used date
- Generate button → POST `/api/keys/generate` → show key once
- Revoke button → DELETE `/api/keys/{id}`
- Copy key to clipboard
- Test: `testAPIKeyGenerationSucceeds`, `testAPIKeyRevocationSucceeds`

#### 6. Bulk Verify via PhoneDub
**File**: `ios/Vrenum/Vrenum/Views/Verify/BulkVerifyView.swift` (new)
- Text input: paste phone numbers (one per line)
- Service picker
- Upload button → uses `PhoneDub.run()` for segmented upload
- Show progress per segment
- Test: `testBulkVerifyProgressTracking`

### Test File (1 file)

#### `ios/Vrenum/VrenumTests/AdvancedFeaturesTests.swift`
- 8 XCTest cases:
  - `testGoogleOAuthLoginSucceeds`
  - `testMFASetupSucceeds`
  - `testMFAVerifySucceeds`
  - `testPasswordResetEmailSent`
  - `testTierUpgradeInitiatesPayment`
  - `testAPIKeyGenerationSucceeds`
  - `testAPIKeyRevocationSucceeds`
  - `testBulkVerifyProgressTracking`

---

## Backend Endpoints (Already Exist)

- `POST /api/auth/google` — Google OAuth login
- `POST /api/mfa/setup` — initiate MFA setup
- `POST /api/mfa/verify` — verify MFA code
- `POST /api/mfa/disable` — disable MFA
- `POST /api/auth/password-reset` — request password reset
- `POST /api/auth/password-reset/confirm` — confirm reset with token
- `GET /api/tiers/current` — get current tier
- `POST /api/tiers/upgrade` — upgrade tier
- `GET /api/keys` — list API keys
- `POST /api/keys/generate` — generate new key
- `DELETE /api/keys/{id}` — revoke key

---

## Implementation Notes

1. **OAuth Flow**
   - Use `ASWebAuthenticationSession` for Google OAuth
   - Callback URL: `app.vrenum.ios://oauth/callback`
   - Exchange `id_token` for Vrenum JWT via backend

2. **MFA QR Code**
   - Backend returns QR code as base64 image
   - Display in `Image(uiImage:)` from base64 data
   - User scans with authenticator app (Google Authenticator, Authy, etc.)

3. **PhoneDub Integration**
   - Use existing `PhoneDub.run()` from networking layer
   - Show segment-by-segment progress
   - Persist checkpoints to disk (already handled by PhoneDub)

4. **Push Notifications** (Optional for Phase 5)
   - Register device token via `POST /api/push/register`
   - Handle `UNUserNotificationCenter` foreground delivery
   - Can defer to Phase 5.1 if time-constrained

---

## Done When

- [ ] All 6 features implemented
- [ ] All 8 XCTest cases passing
- [ ] No flake8/bandit errors
- [ ] All 5 CI jobs still passing
- [ ] Commit pushed to `ios/phase-5-advanced`
