# Technical Blockers & Next Steps

## ✅ COMPLETED
- [x] User model push notification fields added
- [x] Database migration created
- [x] Push notification endpoints created
- [x] Auth refresh endpoint returns refresh_token
- [x] Token manager verified
- [x] All routers mounted in main.py
- [x] Backend linting passes

## 🔴 BLOCKING DEVICE TESTING

### 1. Build IPA
**Status**: Not started
**Command**:
```bash
cd ios/Vrenum
./build.sh
```
**Expected**: `build/Vrenum.ipa` (~50-80MB)

### 2. Setup Server Infrastructure
**Status**: Not started
**Commands**:
```bash
# Create iOS directory
sudo mkdir -p /var/www/vrenum/ios
sudo chown www-data:www-data /var/www/vrenum/ios

# Copy nginx config
sudo cp deploy/nginx/ios-location.conf /etc/nginx/conf.d/

# Test nginx
sudo nginx -t
sudo systemctl reload nginx

# Verify
curl https://vrenum.app/ios/altstore-source.json | jq .
```

### 3. Upload IPA to Server
**Status**: Not started
**Command**:
```bash
scp build/Vrenum.ipa user@vrenum.app:/var/www/vrenum/ios/Vrenum-1.0.0.ipa
```

### 4. Run Database Migration
**Status**: Not started
**Command**:
```bash
alembic upgrade head
```

### 5. Test Backend Endpoints
**Status**: Not started
**Commands**:
```bash
# Start server
uvicorn main:app --reload

# Test push endpoints
curl http://localhost:8000/api/push/settings \
  -H "Authorization: Bearer <token>"

curl -X POST http://localhost:8000/api/push/register \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{"enabled": true}'

# Test refresh endpoint
curl -X POST http://localhost:8000/api/auth/refresh \
  -H "Content-Type: application/json" \
  -d '{"refresh_token": "..."}'
```

## 📋 SEQUENTIAL EXECUTION PLAN

### Phase 1: Local Testing (30 min)
1. Run database migration
2. Start backend server
3. Test push endpoints
4. Test refresh endpoint
5. Verify no errors

### Phase 2: Build IPA (15 min)
1. Switch to Phase 6 branch
2. Run build script
3. Verify IPA size
4. Check for build errors

### Phase 3: Server Setup (15 min)
1. Create iOS directory
2. Copy nginx config
3. Reload nginx
4. Verify AltStore source JSON

### Phase 4: Upload & Deploy (10 min)
1. Upload IPA to server
2. Update altstore-source.json with correct size
3. Test download URL
4. Verify installation guide accessible

### Phase 5: Device Testing (varies)
1. Install AltStore on Mac/PC
2. Add Vrenum source
3. Install app on physical iPhone
4. Run device testing checklist
5. Document results

## 🎯 SUCCESS CRITERIA

### Backend
- [ ] Database migration runs without errors
- [ ] POST /api/push/register returns 200
- [ ] GET /api/push/settings returns user preferences
- [ ] POST /api/auth/refresh returns access_token + refresh_token

### Build
- [ ] IPA builds without errors
- [ ] IPA size 50-80MB
- [ ] No compiler warnings

### Server
- [ ] nginx config valid
- [ ] AltStore source JSON accessible
- [ ] IPA download URL works
- [ ] Installation guide loads

### Device
- [ ] App installs via AltStore
- [ ] Cold launch → Dashboard
- [ ] Keychain token persists
- [ ] 401 auto-refresh works
- [ ] WebSocket reconnects
- [ ] Notifications appear
- [ ] Upload survives kill

## ⏱️ ESTIMATED TIME

- Local testing: 30 min
- Build IPA: 15 min
- Server setup: 15 min
- Upload: 10 min
- Device testing: 1-2 hours
- **Total: 2-3 hours**

## 🚀 READY TO START?

All backend code is complete. Next step: Execute Phase 1 (Local Testing).
