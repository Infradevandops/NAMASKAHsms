# AltStore Deployment Guide

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│ User's iPhone                                           │
│ ┌──────────────────────────────────────────────────┐   │
│ │ AltStore App                                     │   │
│ │ - Scans QR code or enters source URL             │   │
│ │ - Downloads altstore-source.json                 │   │
│ │ - Fetches Vrenum-1.0.0.ipa                       │   │
│ │ - Installs app (7-day certificate)               │   │
│ └──────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────────┐
│ vrenum.app (nginx)                                      │
│ ┌──────────────────────────────────────────────────┐   │
│ │ /ios/altstore-source.json (JSON manifest)        │   │
│ │ /ios/Vrenum-1.0.0.ipa (binary app)               │   │
│ │ /ios_install.html (installation guide)           │   │
│ └──────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────┘
```

## Server Setup

### 1. Create iOS Directory

```bash
sudo mkdir -p /var/www/vrenum/ios
sudo chown -R www-data:www-data /var/www/vrenum/ios
sudo chmod 755 /var/www/vrenum/ios
```

### 2. Configure nginx

Add to `/etc/nginx/sites-available/vrenum`:

```nginx
# Include ios-location.conf
include /etc/nginx/conf.d/ios-location.conf;
```

Or inline:

```nginx
location /ios/ {
    alias /var/www/vrenum/ios/;
    add_header Access-Control-Allow-Origin *;
    add_header Content-Disposition inline;
    types {
        application/json json;
        application/octet-stream ipa;
    }
}

location /ios_install.html {
    alias /var/www/vrenum/templates/ios_install.html;
    add_header Content-Type text/html;
}
```

### 3. Reload nginx

```bash
sudo nginx -t
sudo systemctl reload nginx
```

## Deployment Steps

### Step 1: Build IPA

```bash
cd /path/to/vrenum
./ios/build.sh
```

### Step 2: Upload Files

```bash
# Copy IPA
sudo cp build/Vrenum.ipa /var/www/vrenum/ios/Vrenum-1.0.0.ipa

# Copy source JSON
sudo cp ios/altstore-source.json /var/www/vrenum/ios/

# Copy install guide
sudo cp templates/ios_install.html /var/www/vrenum/templates/

# Fix permissions
sudo chown www-data:www-data /var/www/vrenum/ios/*
sudo chmod 644 /var/www/vrenum/ios/*
```

### Step 3: Verify Deployment

```bash
# Test JSON
curl https://vrenum.app/ios/altstore-source.json | jq .

# Test IPA download
curl -I https://vrenum.app/ios/Vrenum-1.0.0.ipa
# Should return: Content-Length, Content-Type: application/octet-stream

# Test install page
curl https://vrenum.app/ios_install.html | head -20
```

### Step 4: Update Source JSON

Edit `ios/altstore-source.json`:

```json
{
  "versions": [
    {
      "version": "1.0.0",
      "date": "2026-12-01",
      "downloadURL": "https://vrenum.app/ios/Vrenum-1.0.0.ipa",
      "size": 75000000
    }
  ]
}
```

Get actual size:

```bash
du -b /var/www/vrenum/ios/Vrenum-1.0.0.ipa
```

## User Installation

### Via QR Code

1. Generate QR code for: `https://vrenum.app/ios/altstore-source.json`
2. User opens AltStore → Sources → Scan QR
3. App appears in AltStore
4. Tap Install

### Via Manual URL

1. User opens AltStore → Sources → +
2. Paste: `https://vrenum.app/ios/altstore-source.json`
3. App appears in AltStore
4. Tap Install

### Via Web Link

1. User visits: `https://vrenum.app/ios_install.html`
2. Follows installation instructions
3. Opens AltStore and adds source

## Maintenance

### Weekly Re-signing

AltStore certificates expire after 7 days. Users must:

1. Open AltStore on Mac/PC
2. Connect iPhone
3. AltStore auto-refreshes certificate

### Version Updates

To release v1.0.1:

```bash
# Build new IPA
./ios/build.sh

# Upload
sudo cp build/Vrenum.ipa /var/www/vrenum/ios/Vrenum-1.0.1.ipa

# Update source JSON
# - Add new version entry
# - Keep old versions for rollback

# Commit
git add ios/altstore-source.json
git commit -m "chore: release v1.0.1"
git push
```

### Rollback

If v1.0.1 has issues:

```json
{
  "versions": [
    {
      "version": "1.0.1",
      "date": "2026-12-02",
      "downloadURL": "https://vrenum.app/ios/Vrenum-1.0.1.ipa",
      "size": 75100000
    },
    {
      "version": "1.0.0",
      "date": "2026-12-01",
      "downloadURL": "https://vrenum.app/ios/Vrenum-1.0.0.ipa",
      "size": 75000000
    }
  ]
}
```

Users can downgrade by selecting v1.0.0 in AltStore.

## Monitoring

### Check Deployment Health

```bash
# Test all endpoints
./scripts/test_altstore_deployment.sh

# Monitor nginx logs
tail -f /var/log/nginx/access.log | grep "/ios/"

# Check disk usage
du -sh /var/www/vrenum/ios/
```

### Metrics

- IPA download count: Parse nginx logs
- Installation success: Monitor app analytics
- Certificate expiry: Track in AltStore
