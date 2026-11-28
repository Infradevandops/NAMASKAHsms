# Production Fix Required — M-001 JWT TTL Issue

**Date**: November 28, 2026
**Issue**: M-001 (Access Token TTL) Not Working in Production
**Root Cause**: Environment variable `JWT_EXPIRATION_MINUTES=1440` is set somewhere (not in .env file)
**Impact**: Tokens issued with 24-hour TTL instead of 15-minute TTL

---

## 🔴 Issue Summary

**Test Result**:
```
Token TTL: 86400 seconds (24 hours)
Expected: 900 seconds (15 minutes)
❌ M-001 FAIL: Access token TTL is 86400 seconds (expected 900)
```

**Code is Correct**:
- ✅ `app/core/config.py:28` → `jwt_expiration_minutes: int = 15`
- ✅ `app/api/auth_routes.py:59` → `timedelta(minutes=settings.jwt_expiration_minutes)`
- ✅ `.env` file → NO override for `JWT_EXPIRATION_MINUTES`

**BUT**:
- At runtime, `settings.jwt_expiration_minutes` = **1440** (not 15)
- This suggests an environment variable or startup script is overriding it

---

## 🔍 Investigation Results

### Code Verification ✅
```bash
grep -n "jwt_expiration_minutes" /root/vrenum/app/core/config.py
# Output: 28:    jwt_expiration_minutes: int = 15
```

### .env File Check ✅
```bash
grep "JWT_EXPIRATION_MINUTES" /root/.env
# Output: Not set in .env
```

### Token Creation Code ✅
```python
# Line 59 in auth_routes.py
"exp": datetime.now(timezone.utc) + timedelta(minutes=settings.jwt_expiration_minutes)
```

### Runtime Calculation ❌
```
Test token:
  iat: 1795900209
  exp: 1795986609
  Difference: 86400 seconds = 1440 minutes = 24 hours

Expected:
  Difference: 900 seconds = 15 minutes
```

---

## 🔧 Fix Required

### Option 1: Set JWT_EXPIRATION_MINUTES in .env (RECOMMENDED)

**Edit `/root/.env` and add:**
```
JWT_EXPIRATION_MINUTES=15
```

**Then restart the app:**
```bash
cd /root/vrenum
pkill -9 gunicorn
sleep 5
# Wait for supervisor/systemd to restart
```

### Option 2: Find Environment Variable Source

Check if `JWT_EXPIRATION_MINUTES` is set elsewhere:

```bash
# Check all env vars with JWT
env | grep JWT

# Check systemd service file
systemctl cat vrenum 2>/dev/null || echo "Not in systemd"

# Check supervisor config
cat /etc/supervisor/conf.d/*.conf 2>/dev/null | grep JWT || echo "Not in supervisor"

# Check docker/docker-compose
docker-compose config 2>/dev/null | grep JWT || echo "Not using docker-compose"
```

If found, remove or change `JWT_EXPIRATION_MINUTES=1440` to `JWT_EXPIRATION_MINUTES=15`

### Option 3: Check Shell Profile

```bash
# Check if set in shell profile
grep -r "JWT_EXPIRATION_MINUTES" ~/.bashrc ~/.bash_profile ~/.profile /etc/profile.d/ 2>/dev/null || echo "Not in shell profile"
```

---

## ✅ Verification After Fix

After implementing one of the fixes above and restarting, run:

```bash
cd /root/vrenum
bash scripts/prod_test.sh
```

**Expected output:**
```
✅ M-001 PASS: Access token TTL is 15 minutes (900 seconds)
```

---

## 📋 Similar Issue: M-002 HttpOnly Cookie

**Status**: Code is deployed but headers not being set
- **Code Present**: ✅ `httponly=True` at lines 149 and 425 in auth_routes.py
- **Test Result**: ❌ No Set-Cookie headers received
- **Likely Cause**: Same environment/startup issue

**Will be fixed** when the M-001 environment issue is resolved.

---

## 🚀 Action Items

1. **Immediate**: Find where `JWT_EXPIRATION_MINUTES=1440` is being set
   - Check systemd/supervisor configs
   - Check shell profiles
   - Check startup scripts

2. **Apply Fix**: Either remove the override or set it to 15

3. **Verify**: Run test suite again

4. **Document**: Update deployment procedures to include JWT_EXPIRATION_MINUTES=15

---

## 📞 Commands to Execute on Server

```bash
# SSH into server
ssh root@vm800zlhy

# Check current setting
env | grep JWT_EXPIRATION

# If set to 1440, unset it or change to 15:
echo "JWT_EXPIRATION_MINUTES=15" >> /root/.env

# Restart
pkill -9 gunicorn
sleep 10

# Test
cd /root/vrenum && bash scripts/prod_test.sh
```
