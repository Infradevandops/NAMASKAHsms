# CODE TASK: iOS Phase 6 — AltStore Packaging & Device Testing

**Branch**: `ios/phase-6-altstore` (off `ios/phase-5-advanced`)
**Priority**: P0 — final phase before main merge
**Status**: 📋 Ready to start
**Scope**: Build pipeline + device testing checklist

---

## Deliverables

### 1. Build & Package (Codemagic)

**File**: `codemagic.yaml` (already exists, verify)

The `ios-altstore` workflow should:
- Trigger on push to `ios/phase-6-altstore`
- Build unsigned IPA (no provisioning profile needed for AltStore)
- Export via `ios/ExportOptions.plist` (ad-hoc method)
- Upload IPA to `https://vrenum.app/ios/Vrenum-{version}.ipa`
- Update `altstore-source.json` with new version

**Verify**:
- [ ] Xcode 15.4+ available on Mac runner
- [ ] Swift tests run and pass
- [ ] IPA builds without code signing errors
- [ ] IPA size < 100MB

### 2. AltStore Source JSON

**File**: `ios/Vrenum/altstore-source.json` (create)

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
          "date": "2026-12-07",
          "localizedDescription": "Initial release",
          "downloadURL": "https://vrenum.app/ios/Vrenum-1.0.0.ipa",
          "size": 0
        }
      ]
    }
  ]
}
```

**Host at**: `https://vrenum.app/ios/altstore-source.json`

### 3. nginx Static Route

**File**: `deploy/nginx/nginx.conf` (modify)

Add location block:
```nginx
location /ios/ {
    alias /var/www/vrenum/ios/;
    add_header Access-Control-Allow-Origin *;
    add_header Content-Disposition inline;
}
```

Create directory on server:
```bash
mkdir -p /var/www/vrenum/ios/
```

### 4. Install Guide Page

**File**: `templates/ios_install.html` (create)

- Heading: "Install Vrenum on iPhone"
- Step 1: Download AltServer (link to altserver.io)
- Step 2: Connect iPhone via USB or Wi-Fi
- Step 3: Open AltServer → Add app → select Vrenum IPA
- Step 4: Sign with Apple ID (free tier OK)
- Step 5: App appears on home screen
- Step 6: Trust developer in Settings → General → VPN & Device Management
- Link to AltStore source JSON for auto-updates

### 5. Device Testing Checklist

**File**: `tasks/code-ios-phase-6-device-testing.md` (create)

Test on physical iPhones (iOS 16, 17, 18):

**Cold Launch**
- [ ] App opens → SplashView shown
- [ ] Keychain loads token → lands on Dashboard (not Login)
- [ ] No crashes in Xcode console

**Auth Flow**
- [ ] Login with email/password → MainTabView
- [ ] Logout → LoginView
- [ ] Session expiry (manually expire token in DB) → pops to LoginView with message

**Verify Tab**
- [ ] Service picker loads
- [ ] Purchase number → SSE stream shows steps
- [ ] Number displays with copy button
- [ ] SMS code arrives within 5 min
- [ ] Cancel button works

**Wallet Tab**
- [ ] Balance displays correctly
- [ ] Add credits → opens Paystack
- [ ] After payment → balance updates
- [ ] Transaction history shows

**Background & Kill**
- [ ] Background app for 10 min → return → WS reconnects
- [ ] Kill app mid-upload → relaunch → upload resumes
- [ ] Kill app mid-SMS poll → relaunch → continues polling

**Network Changes**
- [ ] Airplane mode on → SmokeTransport shows offline
- [ ] Airplane mode off → auto-reconnects
- [ ] WiFi → cellular → WS reconnects

**Memory & Performance**
- [ ] No memory leaks (Xcode Instruments)
- [ ] App responds within 1s to taps
- [ ] No jank during scrolling

---

## Backend Changes (None Required)

All backend endpoints already exist. No code changes needed.

---

## Done When

- [ ] IPA builds successfully on Codemagic
- [ ] `altstore-source.json` hosted at `https://vrenum.app/ios/altstore-source.json`
- [ ] nginx `/ios/` route configured
- [ ] Install guide page live at `https://vrenum.app/ios`
- [ ] Device testing checklist 100% green on iOS 16, 17, 18
- [ ] All 5 CI jobs still passing
- [ ] Commit pushed to `ios/phase-6-altstore`
- [ ] PR opened from `ios/phase-6-altstore` → `main`
- [ ] Code review approved
- [ ] Merged to `main`

---

## Post-Merge

After merge to `main`:
- [ ] Tag release: `git tag v1.0.0`
- [ ] Update README.md with iOS install link
- [ ] Announce on status page
- [ ] Monitor Sentry for crashes
