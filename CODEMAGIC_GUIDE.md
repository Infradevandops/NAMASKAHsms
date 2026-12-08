# Getting IPA Without Xcode — CodeMagic + AltStore Guide

**Problem**: Xcode not available on macOS 12 Monterey
**Solution**: Use CodeMagic CI/CD to build IPA automatically

---

## 🚀 OPTION 1: CodeMagic (Recommended — Fully Automated)

### What is CodeMagic?
- Cloud-based CI/CD for iOS apps
- Builds on Mac Mini M2 with Xcode 15.4
- Automatically triggered on git push
- Produces unsigned IPA ready for AltStore

### Setup (5 minutes)

#### Step 1: Connect GitHub to CodeMagic
1. Go to https://codemagic.io
2. Sign up with GitHub account
3. Authorize CodeMagic to access your repos
4. Select `Vrenum` repository

#### Step 2: Activate Workflow
1. CodeMagic auto-detects `codemagic.yaml`
2. Workflow `ios-altstore` appears in dashboard
3. Click "Start new build"

#### Step 3: Trigger Build
```bash
# Push to ios/altstore-delivery branch
git checkout ios/altstore-delivery
git commit --allow-empty -m "trigger: CodeMagic iOS build"
git push origin ios/altstore-delivery
```

#### Step 4: Monitor Build
1. Go to CodeMagic dashboard
2. Watch build progress (takes ~10-15 min)
3. Build completes with artifacts

#### Step 5: Download IPA
1. Build finishes → "Artifacts" tab
2. Download `Vrenum.ipa`
3. IPA is ready for AltStore

### What CodeMagic Does
```yaml
✅ Runs Swift unit tests
✅ Builds unsigned archive
✅ Exports IPA (ad-hoc)
✅ Uploads artifacts
✅ Sends email notification
```

---

## 🎯 OPTION 2: Manual — Use Pre-Built IPA

If you have a pre-built IPA from another source:

### Step 1: Prepare IPA
```bash
# Place IPA in build directory
mkdir -p build
cp /path/to/Vrenum.ipa build/Vrenum.ipa

# Verify size
du -h build/Vrenum.ipa
```

### Step 2: Update AltStore Source
```bash
# Get exact file size in bytes
SIZE=$(du -b build/Vrenum.ipa | cut -f1)

# Update altstore-source.json
cat > ios/altstore-source.json << EOF
{
  "name": "Vrenum",
  "identifier": "app.vrenum.altstore-source",
  "apps": [
    {
      "name": "Vrenum SMS",
      "bundleIdentifier": "app.vrenum.ios",
      "developerName": "Vrenum",
      "subtitle": "SMS Verification Platform",
      "localizedDescription": "Get virtual phone numbers for SMS verification.",
      "iconURL": "https://vrenum.app/static/icons/icon-512x512.png",
      "tintColor": "4CAF50",
      "screenshotURLs": [],
      "versions": [
        {
          "version": "1.0.0",
          "date": "2026-12-01",
          "localizedDescription": "Initial release",
          "downloadURL": "https://vrenum.app/ios/Vrenum-1.0.0.ipa",
          "size": $SIZE
        }
      ]
    }
  ]
}
EOF
```

### Step 3: Upload to Server
```bash
# Copy IPA
scp build/Vrenum.ipa user@vrenum.app:/var/www/vrenum/ios/Vrenum-1.0.0.ipa

# Copy source JSON
scp ios/altstore-source.json user@vrenum.app:/var/www/vrenum/ios/

# Verify
curl https://vrenum.app/ios/altstore-source.json | jq .
```

---

## 📋 ALTSTORE DEPLOYMENT (Same for Both Options)

### Step 1: Server Setup
```bash
# Create iOS directory
sudo mkdir -p /var/www/vrenum/ios
sudo chown www-data:www-data /var/www/vrenum/ios

# Copy nginx config
sudo cp deploy/nginx/ios-location.conf /etc/nginx/conf.d/

# Test and reload
sudo nginx -t
sudo systemctl reload nginx
```

### Step 2: Verify Deployment
```bash
# Test JSON
curl https://vrenum.app/ios/altstore-source.json | jq .

# Test IPA download
curl -I https://vrenum.app/ios/Vrenum-1.0.0.ipa
# Should return: 200 OK, Content-Type: application/octet-stream
```

### Step 3: Create QR Code
```bash
# Generate QR code for source URL
# Use: https://qr-code-generator.com/
# Input: https://vrenum.app/ios/altstore-source.json
```

---

## 📱 DEVICE TESTING (Same for Both Options)

### Step 1: Install AltStore
- Download AltStore from https://altstore.io
- Install on Mac/PC

### Step 2: Add Vrenum Source
1. Open AltStore
2. Go to "Sources" tab
3. Click "+" button
4. Paste: `https://vrenum.app/ios/altstore-source.json`
5. Vrenum app appears in AltStore

### Step 3: Install on iPhone
1. Connect iPhone to Mac/PC
2. In AltStore, find "Vrenum SMS"
3. Click "Install"
4. Wait for installation (2-3 min)
5. Trust developer certificate on iPhone

### Step 4: Run Device Testing Checklist
See: `ios/DEVICE_TESTING_CHECKLIST.md`

---

## 🎯 RECOMMENDED PATH

### For Fastest Results:
1. **Use CodeMagic** (fully automated)
   - Push to `ios/altstore-delivery`
   - CodeMagic builds automatically
   - Download IPA from dashboard
   - Takes ~15 min total

2. **Setup Server** (15 min)
   - Create `/var/www/vrenum/ios`
   - Configure nginx
   - Upload IPA + source JSON

3. **Device Testing** (1-2 hours)
   - Install AltStore
   - Add source
   - Install on iPhone
   - Run checklist

**Total time: ~2 hours (no Xcode needed)**

---

## 📊 COMPARISON

| Method | Time | Xcode | Cost | Automation |
|--------|------|-------|------|-----------|
| CodeMagic | 15 min | ❌ | Free | ✅ Full |
| Manual IPA | N/A | ❌ | Free | ❌ None |
| Local Xcode | 30 min | ✅ | Free | ❌ Manual |

---

## ✅ NEXT STEPS

### Immediate (No Xcode):
1. Go to https://codemagic.io
2. Sign up with GitHub
3. Connect Vrenum repo
4. Trigger build on `ios/altstore-delivery`
5. Download IPA when ready

### Then:
1. Setup server (nginx + directory)
2. Upload IPA + source JSON
3. Device testing on physical iPhone

---

## 🔗 RESOURCES

- **CodeMagic**: https://codemagic.io
- **AltStore**: https://altstore.io
- **Device Checklist**: `ios/DEVICE_TESTING_CHECKLIST.md`
- **Deployment Guide**: `ios/ALTSTORE_DEPLOYMENT.md`

---

**Status**: ✅ Ready to build without Xcode
**Blocker**: None
**Next step**: Sign up for CodeMagic
