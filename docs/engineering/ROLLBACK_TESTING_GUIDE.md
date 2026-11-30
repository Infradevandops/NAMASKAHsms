# Rollback Testing & Validation Guide

**Purpose**: Verify automatic rollback system works correctly before enabling in production
**Prerequisites**: Staging environment with same Docker setup as production
**Estimated Time**: 2-3 hours for complete validation

---

## Test Environment Setup

###1. Staging Environment Requirements

```bash
# Same structure as production
/home/deploy/vrenum/              # Application directory
/var/vrenum/known-good-sha        # Known-good SHA storage
/var/vrenum/known-good-history.txt # Deployment history
/var/vrenum/rollback-history.jsonl # Rollback audit trail
/var/log/vrenum/deploy.log        # Deployment logs
/var/log/vrenum/rollback.log      # Rollback logs
```

### 2. Create Test Database Snapshots

```bash
# Before testing, create backup
docker exec vrenum-app pg_dump \
  -h localhost -U postgres -d vrenum_test \
  > ~/backup-before-rollback-test.sql

# Or use Docker volume backup
docker run --rm \
  --volumes-from vrenum-app \
  -v $(pwd):/backup \
  ubuntu tar czf /backup/vrenum-data-backup.tar.gz /var/lib/postgresql/data
```

---

## Test Suite

### Test 1: Dry-Run Validation

**Objective**: Verify rollback script runs without making changes

```bash
# Navigate to project
cd ~/vrenum

# Get current SHA
CURRENT_SHA=$(git rev-parse HEAD)
echo "Current SHA: $CURRENT_SHA"

# Get previous SHA
PREVIOUS_SHA=$(git rev-parse HEAD~1)
echo "Previous SHA: $PREVIOUS_SHA"

# Run dry-run
sudo bash scripts/rollback.sh --sha "$PREVIOUS_SHA" --dry-run

# Expected output:
# [DRY-RUN] Would execute: git fetch origin
# [DRY-RUN] Would execute: git checkout $PREVIOUS_SHA
# [DRY-RUN] Would execute: docker compose build app
# [DRY-RUN] Would execute: docker compose up -d app
```

**Success Criteria**:
- ✅ Script completes without errors
- ✅ No actual git checkout occurs
- ✅ No Docker containers restarted
- ✅ All validation checks pass

---

### Test 2: SHA Validation

**Objective**: Verify script rejects invalid SHAs

```bash
cd ~/vrenum

# Test 1: Invalid SHA format
sudo bash scripts/rollback.sh --sha "invalid123" --force || echo "✅ Rejected invalid SHA"

# Test 2: Non-existent SHA
sudo bash scripts/rollback.sh --sha "0000000000000000000000000000000000000000" --force || echo "✅ Rejected non-existent SHA"

# Test 3: SHA not on main branch
git checkout -b test-branch
git commit --allow-empty -m "test"
TEST_SHA=$(git rev-parse HEAD)
git checkout main
git branch -D test-branch
sudo bash scripts/rollback.sh --sha "$TEST_SHA" --force || echo "✅ Rejected non-main SHA"

# Test 4: Short SHA (should fail)
sudo bash scripts/rollback.sh --sha "abc123" --force || echo "✅ Rejected short SHA"
```

**Success Criteria**:
- ✅ All invalid SHAs rejected
- ✅ Proper error messages shown
- ✅ Script exits with non-zero code

---

### Test 3: Migration Compatibility Check

**Objective**: Verify script detects migration conflicts

#### Setup Test Migrations

```bash
cd ~/vrenum

# Create a test migration
docker exec vrenum-app alembic revision -m "test_rollback_migration"

# Edit the migration file to add a new column
# Location: alembic/versions/XXXXX_test_rollback_migration.py

cat > alembic/versions/test_migration.py << 'EOF'
"""test rollback migration

Revision ID: test123
"""
from alembic import op
import sqlalchemy as sa

def upgrade():
    op.add_column('users', sa.Column('test_column', sa.String(50)))

def downgrade():
    op.drop_column('users', 'test_column')
EOF

# Apply migration
docker exec vrenum-app alembic upgrade head

# Commit and deploy
git add alembic/versions/test_migration.py
git commit -m "test: add test migration"
git push origin main

# Wait for deployment...
# Then try to roll back to before migration
```

#### Test Rollback Across Migration

```bash
# Try to rollback to commit before migration
PRE_MIGRATION_SHA=$(git rev-parse HEAD~1)
sudo bash scripts/rollback.sh --sha "$PRE_MIGRATION_SHA"

# Expected behavior:
# [WARN] Migration downgrade would be required
# [ERROR] Current head: test123
# [ERROR] Target heads: (previous migration)
# [ERROR] ⚠️  DANGEROUS: Rolling back across migrations can cause data loss
# Continue anyway? (type 'yes' to confirm):
```

**Success Criteria**:
- ✅ Script detects migration mismatch
- ✅ Warning shown to user
- ✅ Requires explicit confirmation
- ✅ Logs migration head details

---

### Test 4: Health Check Validation

**Objective**: Verify health check correctly detects application failures

#### Test 4A: Healthy Application

```bash
cd ~/vrenum

# Roll back to previous commit
PREVIOUS_SHA=$(git rev-parse HEAD~1)
sudo bash scripts/rollback.sh --sha "$PREVIOUS_SHA" --force

# Monitor health check output
# Expected:
# [INFO] Waiting for application health check...
# [INFO] Health check attempt 1... (5s elapsed)
# [SUCCESS] Application is healthy
```

**Success Criteria**:
- ✅ Health endpoint responds within timeout
- ✅ Status is "healthy"
- ✅ Rollback completes successfully

#### Test 4B: Unhealthy Application

```bash
# Simulate application failure by breaking config
cd ~/vrenum

# Temporarily break database connection
mv .env .env.backup
echo "DATABASE_URL=postgresql://invalid:invalid@localhost:5432/invalid" > .env

# Try rollback (should fail health check)
PREVIOUS_SHA=$(git rev-parse HEAD~1)
sudo bash scripts/rollback.sh --sha "$PREVIOUS_SHA" --force

# Expected:
# [INFO] Waiting for application health check...
# [INFO] Health check attempt 1... (5s elapsed)
# ...
# [ERROR] Application did not become healthy after 120s
# Exit code: 1

# Restore config
mv .env.backup .env
docker compose restart app
```

**Success Criteria**:
- ✅ Script waits full timeout period
- ✅ Error logged when health check fails
- ✅ Rollback marked as failed
- ✅ Script exits with non-zero code

---

### Test 5: Known-Good SHA Recording

**Objective**: Verify deployment records known-good SHAs correctly

```bash
# Check known-good file exists
cat /var/vrenum/known-good-sha

# Check history file
cat /var/vrenum/known-good-history.txt

# Expected format:
# 2026-11-30T12:34:56+00:00 abc123def456...
# 2026-11-30T13:45:67+00:00 def456abc789...

# Verify rollback uses correct default
sudo bash scripts/rollback.sh --dry-run
# Should show: "Using last known good: <SHA from file>"
```

**Success Criteria**:
- ✅ File contains 40-character SHA
- ✅ History file has timestamps
- ✅ Rollback uses file by default
- ✅ File updated after successful deployment

---

### Test 6: Audit Trail Recording

**Objective**: Verify rollback events are logged correctly

```bash
# Perform a rollback
PREVIOUS_SHA=$(git rev-parse HEAD~1)
sudo bash scripts/rollback.sh --sha "$PREVIOUS_SHA" --force

# Check audit trail
cat /var/vrenum/rollback-history.jsonl

# Expected format (JSONL):
# {"timestamp":"2026-11-30T12:34:56+00:00","from_sha":"abc123...","to_sha":"def456...","reason":"manual rollback","user":"deploy","hostname":"vm800zlhy"}

# Verify JSON is valid
jq . /var/vrenum/rollback-history.jsonl

# Check rollback log
tail -50 /var/log/vrenum/rollback.log
```

**Success Criteria**:
- ✅ JSONL file contains valid JSON per line
- ✅ Timestamp in ISO 8601 format
- ✅ from_sha and to_sha recorded
- ✅ User and hostname captured
- ✅ Rollback log has detailed output

---

### Test 7: Concurrent Request Handling

**Objective**: Verify only one rollback can run at a time

```bash
# Start rollback in background
sudo bash scripts/rollback.sh --sha "$(git rev-parse HEAD~1)" --force &
PID1=$!

# Try to start another rollback immediately
sudo bash scripts/rollback.sh --sha "$(git rev-parse HEAD~2)" --force &
PID2=$!

# Wait for both
wait $PID1
EXIT1=$?
wait $PID2
EXIT2=$?

echo "First rollback exit: $EXIT1"
echo "Second rollback exit: $EXIT2"

# Expected: One succeeds (0), one fails (non-zero)
```

**Success Criteria**:
- ✅ Only one rollback executes at a time
- ✅ Second rollback either waits or fails gracefully
- ✅ No corruption from concurrent execution

**Note**: Current script doesn't have lock file. Consider adding:

```bash
# Add to rollback.sh
LOCKFILE="/var/lock/vrenum-rollback.lock"
if ! mkdir "$LOCKFILE" 2>/dev/null; then
    log ERROR "Another rollback is in progress"
    exit 1
fi
trap 'rmdir "$LOCKFILE"' EXIT
```

---

### Test 8: Auto-Rollback Workflow

**Objective**: Verify GitHub Actions workflow triggers correctly

#### Test 8A: Deployment Failure Detection

```bash
# Create intentional deployment failure
cd ~/vrenum

# Break deployment script temporarily
sed -i 's/alembic upgrade head/alembic upgrade head && exit 1/' \
  .github/workflows/deploy.yml

git add .github/workflows/deploy.yml
git commit -m "test: force deployment failure"
git push origin main

# Wait for CI to pass, then deployment to fail
# Check GitHub Actions: Deploy to Production should fail
# Check Auto-Rollback workflow: should trigger

# Verify issue was created
gh issue list --label rollback

# Expected: Issue titled "🔴 Deployment Failed: <SHA> - Manual Rollback Required"
```

#### Test 8B: Issue Contains Correct Information

```bash
# View the created issue
ISSUE_NUMBER=$(gh issue list --label rollback --limit 1 --json number --jq '.[0].number')
gh issue view $ISSUE_NUMBER

# Expected fields:
# - Failed SHA
# - Workflow run link
# - Timestamp
# - Rollback commands
# - Investigation steps
```

**Success Criteria**:
- ✅ Workflow triggers on deployment failure
- ✅ Issue created with rollback label
- ✅ Issue contains actionable information
- ✅ Commands are copy-pasteable
- ✅ Links work correctly

---

### Test 9: End-to-End Rollback Flow

**Objective**: Complete rollback simulation from failure to recovery

```bash
# 1. Record current healthy state
GOOD_SHA=$(git rev-parse HEAD)
echo "$GOOD_SHA" | sudo tee /var/vrenum/known-good-sha

# 2. Deploy a "broken" version
git checkout -b test-broken-deploy
echo "BROKEN CONFIG" >> .env
git add .env
git commit -m "test: broken deployment"
git push origin test-broken-deploy

# 3. Merge to main (simulating bad deployment)
gh pr create --title "TEST: Broken Deployment" --body "For rollback testing"
PR_NUMBER=$(gh pr list --limit 1 --json number --jq '.[0].number')
gh pr merge $PR_NUMBER --squash

# 4. Wait for deployment to fail (or health check to fail)

# 5. Execute rollback
sudo bash scripts/rollback.sh --force

# 6. Verify system returned to good state
CURRENT_SHA=$(git rev-parse HEAD)
if [ "$CURRENT_SHA" = "$GOOD_SHA" ]; then
    echo "✅ Rollback successful"
else
    echo "❌ Rollback failed"
fi

# 7. Verify application is healthy
curl -f http://localhost:8000/health | jq .
```

**Success Criteria**:
- ✅ Broken deployment detected
- ✅ Rollback executed automatically or via issue
- ✅ System returned to known-good SHA
- ✅ Application healthy after rollback
- ✅ All services running correctly
- ✅ No data loss occurred

---

## Validation Checklist

Before enabling automatic rollback in production:

- [ ] All 9 test scenarios passed in staging
- [ ] Rollback completes within acceptable time (< 5 minutes)
- [ ] Health check timeout appropriate for application
- [ ] Migration compatibility warnings are accurate
- [ ] Audit trail recording works correctly
- [ ] Known-good SHA recording reliable
- [ ] GitHub Actions workflow triggers correctly
- [ ] Issue creation includes all needed information
- [ ] Rollback script has proper permissions (sudo, file access)
- [ ] Log files rotate correctly (not filling disk)
- [ ] Notification integration tested (Slack/PagerDuty)
- [ ] Team trained on rollback procedures
- [ ] Rollback runbook documented
- [ ] Escalation path defined for rollback failures

---

## Enabling Automatic Rollback

After all tests pass:

### 1. Update Auto-Rollback Workflow

```bash
cd ~/vrenum
vi .github/workflows/auto-rollback.yml

# Uncomment the "Execute rollback via SSH" step (lines 55-82)
# Remove the comment markers (#) from:
# - name: Execute rollback via SSH
#   uses: appleboy/ssh-action@...
#   ...
```

### 2. Add Notification Integration

```bash
# Add to rollback.sh send_notification function
send_notification() {
    local message="$1"
    local level="${2:-info}"

    # Slack notification
    if [ -n "${SLACK_WEBHOOK_URL:-}" ]; then
        curl -X POST "$SLACK_WEBHOOK_URL" \
          -H 'Content-Type: application/json' \
          -d "{\"text\":\"$message\",\"username\":\"VRENUM Rollback\",\"icon_emoji\":\":warning:\"}"
    fi

    # PagerDuty alert
    if [ -n "${PAGERDUTY_INTEGRATION_KEY:-}" ] && [ "$level" = "critical" ]; then
        curl -X POST https://events.pagerduty.com/v2/enqueue \
          -H 'Content-Type: application/json' \
          -d "{
            \"routing_key\":\"$PAGERDUTY_INTEGRATION_KEY\",
            \"event_action\":\"trigger\",
            \"payload\":{
              \"summary\":\"$message\",
              \"severity\":\"critical\",
              \"source\":\"vrenum-rollback\",
              \"custom_details\":{\"reason\":\"automatic-rollback\"}
            }
          }"
    fi
}
```

### 3. Configure Secrets

```bash
# Add to production environment
# GitHub Settings → Secrets and variables → Actions → New repository secret

# Required secrets:
# - SLACK_WEBHOOK_URL (for notifications)
# - PAGERDUTY_INTEGRATION_KEY (for critical alerts)
# - Already configured: SERVER_HOST, SERVER_USER, SERVER_SSH_KEY
```

### 4. Test Production Rollback (Off-Hours)

```bash
# Schedule during low-traffic window
# 1. Deploy a known-good version
# 2. Force a minor failure (e.g., break health check temporarily)
# 3. Verify auto-rollback triggers
# 4. Verify notifications sent
# 5. Verify rollback completes
# 6. Document any issues

# Monitor closely during first production rollback
```

---

## Rollback Failure Scenarios

### Scenario 1: Rollback Script Fails

**Detection**: Script exits with non-zero, alert sent
**Resolution**:
1. SSH to server immediately
2. Check `/var/log/vrenum/rollback.log`
3. Identify failure point
4. Execute manual rollback steps
5. File incident report

### Scenario 2: Health Check Never Passes

**Detection**: Rollback completes but health check times out
**Resolution**:
1. Check application logs: `docker logs vrenum-app --tail 100`
2. Check database connection: `docker exec vrenum-app alembic current`
3. Verify environment variables
4. Roll back to even earlier known-good if needed
5. Consider hotfix forward instead of rollback

### Scenario 3: Data Migration Conflict

**Detection**: Migration compatibility check warns about downgrade
**Resolution**:
1. **DO NOT** proceed with automatic rollback
2. Assess data added by new migration
3. Options:
   - Write migration downgrade that preserves data
   - Hotfix forward with migration fixes
   - Manual data export/import process
4. Document migration rollback procedure

---

## Maintenance

### Weekly

- [ ] Review rollback history: `cat /var/vrenum/rollback-history.jsonl | jq .`
- [ ] Check log file sizes: `du -sh /var/log/vrenum/`
- [ ] Verify known-good SHA is current: `cat /var/vrenum/known-good-sha`

### Monthly

- [ ] Test rollback in staging (dry-run + full)
- [ ] Review and update rollback runbook
- [ ] Verify notification integrations working
- [ ] Check for rollback script updates

### Quarterly

- [ ] Full rollback drill in production (off-hours)
- [ ] Update team training materials
- [ ] Review incident response procedures
- [ ] Audit rollback permissions and access

---

## References

- **Rollback Script**: `scripts/rollback.sh`
- **Deploy Workflow**: `.github/workflows/deploy.yml`
- **Auto-Rollback Workflow**: `.github/workflows/auto-rollback.yml`
- **Branch Protection**: `docs/engineering/BRANCH_PROTECTION_SETUP.md`
- **CI Green-Gate Task**: `docs/engineering/CI_GREEN_DEPLOYMENT_GATE_TASK.md`
