# iOS Device Testing Checklist

## Pre-Installation
- [ ] iPhone running iOS 16+ (target: iOS 16, 17, 18)
- [ ] AltStore installed on Mac/PC
- [ ] Vrenum source added to AltStore: `https://vrenum.app/ios/altstore-source.json`
- [ ] IPA built and uploaded to `https://vrenum.app/ios/Vrenum-1.0.0.ipa`

## Installation
- [ ] Install via AltStore on physical device
- [ ] Trust developer certificate in Settings > General > VPN & Device Management
- [ ] App launches without crash

## Cold Launch
- [ ] App opens to Dashboard (not Login)
- [ ] Keychain token loads automatically
- [ ] User profile displays correctly
- [ ] No "Unauthorized" errors

## Network Resilience
- [ ] Enable airplane mode → disable → app reconnects
- [ ] Kill app mid-upload → relaunch → upload resumes
- [ ] Background app for 10 min → return → WS reconnects
- [ ] Force 401 (expire token) → app silently refreshes

## WebSocket
- [ ] Real-time notifications appear
- [ ] Missed notifications backfill on reconnect
- [ ] No duplicate notifications

## Background Behavior
- [ ] Background upload survives app kill
- [ ] `recoverPending()` called on launch
- [ ] Upload completes in background

## AltStore Re-sign
- [ ] Open AltStore on Mac/PC after 7 days
- [ ] Re-sign certificate
- [ ] App continues working post-resign

## Performance
- [ ] Cold launch < 3s
- [ ] Dashboard loads < 1s
- [ ] No memory leaks (Xcode Instruments)
- [ ] Battery drain acceptable

## Crash Reporting
- [ ] Sentry captures crashes
- [ ] Breadcrumbs logged correctly
- [ ] User context attached

## Sign-off
- [ ] All checks passed
- [ ] Ready for TestFlight/App Store
- [ ] Date: ___________
- [ ] Tester: ___________
