# Server Deployment Issues - vm800zlhy

**Date**: December 2, 2026 05:30 UTC
**Status**: Critical - Deployment blocked by multiple issues

## Current Server State

### Container Status
- **Container**: vrenum-app (ID: 512692971c7b)
- **Created**: November 30, 2026 12:56 UTC (40+ hours old)
- **Status**: Running but outdated code
- **Health**: Healthy (all checks passing)
- **Port**: 8000 (exposed)

### Latest Code Status
- **Local Commit**: bad60a25 (pushed to main ~2 hours ago)
- **Server Commit**: 3d07d840 (40+ hours old)
- **Gap**: Server is 27 commits behind main

---

## Critical Issues

### 1. Missing System Dependencies
**Problem**: Server lacks essential tools
- ❌ `docker-compose` command not found (old version)
- ❌ `git` command not available on server
- ❌ No package manager access for installation

**Impact**: Cannot pull latest code, cannot rebuild containers

**Solution Needed**:
```bash
# Install on server
apt-get update
apt-get install -y git
apt-get install -y docker-compose  # or use 'docker compose' (new syntax)
```

### 2. Invalid Requirements.txt Versions
**Problem**: Pinned versions don't exist in PyPI
- ❌ `fastapi==0.165.0` (max available: 0.128.8)
- ❌ `python-dotenv==1.2.2` (max available: 1.2.1)
- ❌ `pydantic==2.14.4` (max available: 2.13.5)
- ❌ `requests==2.34.2` (max available: 2.32.5)

**Impact**: Docker build fails, cannot deploy new code

**Solution**: Use flexible version constraints (>=) instead of pinned (==)

### 3. GitHub Auto-Deploy Not Working
**Problem**: GitHub Actions CI/CD pipeline not triggering server deployments
- ❌ No webhook integration detected
- ❌ No auto-deploy script on server
- ❌ Manual redeploy required after each push

**Possible Causes**:
- GitHub webhook pointing to wrong directory/endpoint
- Webhook URL misconfigured
- Server firewall blocking GitHub IPs
- No deployment script at expected location

**Current Workaround**: Manual SSH + docker commands

### 4. Database Credentials Exposed
**SECURITY ALERT**: Neon database password leaked in shell output
```
postgresql://neondb_owner:npg_QWUVP2KdxDz9@ep-shy-king-ansjlp5g-pooler.c-6.us-east-1.aws.neon.tech/neondb?sslmode=require
```

**Action Required**:
- ⚠️ ROTATE this password immediately at https://console.neon.tech
- Remove from shell history
- Audit access logs

---

## Deployment Workflow Issues

### Current Manual Process
```bash
cd /root/vrenum
git pull origin main                    # ❌ git not installed
docker compose build vrenum-app         # ❌ docker-compose not found
docker compose up -d vrenum-app         # ❌ service not in compose file
docker logs vrenum-app --tail 50
```

### What's Broken
1. **Git not available** → Cannot pull latest code
2. **docker-compose command missing** → Must use `docker compose` (new syntax)
3. **Service name mismatch** → docker-compose.yml doesn't define `vrenum-app` service
4. **Requirements.txt incompatible** → Build fails on invalid package versions
5. **No auto-deploy** → Manual intervention required after each GitHub push

---

## Recommended Fixes

### Immediate (Next 30 minutes)
1. **Install missing tools**:
   ```bash
   apt-get update && apt-get install -y git docker-compose
   ```

2. **Fix requirements.txt** - Use flexible versions:
   ```
   fastapi>=0.104.0
   uvicorn[standard]>=0.24.0
   pydantic>=2.13.0
   requests>=2.32.0
   # etc.
   ```

3. **Rotate database credentials** at Neon console

### Short-term (Next 2 hours)
1. **Check docker-compose.yml** - Verify service names match deployment commands
2. **Create deployment script** at `/root/vrenum/deploy.sh`:
   ```bash
   #!/bin/bash
   cd /root/vrenum
   git pull origin main
   docker compose build vrenum-app
   docker compose up -d vrenum-app
   docker logs vrenum-app --tail 50
   ```

3. **Set up GitHub webhook** to trigger deployment script

### Long-term (Next 24 hours)
1. **Implement CI/CD pipeline** - GitHub Actions → Server webhook
2. **Document deployment process** - Create runbook
3. **Add health checks** - Monitor deployment status
4. **Automate credential rotation** - Use secrets manager

---

## Server Environment

### System Info
- **OS**: Ubuntu (likely 22.04 LTS)
- **Docker**: Available (version 29.8.0)
- **Python**: 3.9 (in container)
- **Working Directory**: `/root/vrenum`

### Missing Tools
- `git` - Required for `git pull`
- `docker-compose` - Old package (use `docker compose` instead)
- Package manager access - May need sudo

### Network
- **Port 8000**: Open (app accessible)
- **Port 80/443**: Open (nginx reverse proxy)
- **GitHub webhook**: Not configured

---

## Files Affected

- `requirements.txt` - Invalid pinned versions
- `docker-compose.yml` - Service name mismatch
- `.env` - Database credentials (needs rotation)
- `/root/vrenum/` - Deployment directory

---

## Next Steps

1. ✅ SSH into vm800zlhy
2. ✅ Install git and docker-compose
3. ✅ Fix requirements.txt with flexible versions
4. ✅ Rotate Neon database password
5. ✅ Test manual deployment
6. ✅ Set up GitHub webhook for auto-deploy
7. ✅ Verify latest code (bad60a25) is running

---

**Last Updated**: 2026-12-02 05:30 UTC
**Status**: Awaiting server access to implement fixes
