# iOS IPA Build Guide

## Prerequisites

- Xcode 14+ with iOS 16+ SDK
- Apple Developer Account (free or paid)
- Mac with 50GB free space
- CocoaPods or SPM dependencies installed

## Step 1: Prepare Signing

### Option A: Ad-Hoc (AltStore)
No App Store signing required. Uses local development certificate.

```bash
# Ensure ExportOptions.plist exists
ls ios/ExportOptions.plist
```

### Option B: App Store (Future)
Requires App Store Connect provisioning profile.

## Step 2: Build IPA

```bash
# Make build script executable
chmod +x ios/build.sh

# Run build
./ios/build.sh
```

**Output:**
- `build/Vrenum.xcarchive/` — Archive
- `build/Vrenum.ipa` — Unsigned IPA (~50-80MB)

## Step 3: Sign IPA (Optional)

For AltStore distribution, signing is optional. For App Store, use:

```bash
# Requires provisioning profile
codesign -fs "iPhone Developer" build/Vrenum.ipa
```

## Step 4: Upload to AltStore Source

```bash
# Copy IPA to web server
scp build/Vrenum.ipa user@vrenum.app:/var/www/vrenum/ios/

# Update altstore-source.json with new version
# - Increment version number
# - Update date
# - Update downloadURL
# - Update size (du -b build/Vrenum.ipa)

# Commit and push
git add ios/altstore-source.json
git commit -m "chore: update AltStore source to v1.0.1"
git push
```

## Step 5: Verify AltStore Source

```bash
# Test JSON validity
curl https://vrenum.app/ios/altstore-source.json | jq .

# Test IPA download
curl -I https://vrenum.app/ios/Vrenum-1.0.0.ipa
```

## Troubleshooting

### Build fails: "Code signing required"
```bash
# Disable code signing for ad-hoc
xcodebuild archive \
  -project ios/Vrenum/Vrenum.xcodeproj \
  -scheme Vrenum \
  CODE_SIGN_IDENTITY="" \
  CODE_SIGNING_REQUIRED=NO
```

### IPA too large (>100MB)
```bash
# Enable bitcode stripping in ExportOptions.plist
<key>stripSwiftSymbols</key>
<true/>
```

### AltStore can't find app
- Verify JSON syntax: `jq . altstore-source.json`
- Check downloadURL is accessible: `curl -I <url>`
- Verify bundle ID matches: `app.vrenum.ios`

## CI/CD Integration

Add to GitHub Actions:

```yaml
- name: Build iOS IPA
  run: ./ios/build.sh

- name: Upload to AltStore
  run: |
    scp build/Vrenum.ipa ${{ secrets.ALTSTORE_HOST }}:/var/www/vrenum/ios/
    curl -X POST ${{ secrets.ALTSTORE_WEBHOOK }}
```

## Version Management

Update version in:
1. `ios/Vrenum/Vrenum.xcodeproj/project.pbxproj` — `MARKETING_VERSION`
2. `ios/altstore-source.json` — `versions[0].version`
3. Git tag: `git tag -a v1.0.0 -m "Release v1.0.0"`
