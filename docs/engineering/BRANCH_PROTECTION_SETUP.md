# Branch Protection Setup Guide

**Repository**: `Infradevandops/NAMASKAHsms`
**Target Branch**: `main`
**Ruleset ID**: `26335898` (already exists, needs configuration)
**Purpose**: Make CI the absolute deployment gate - no merge without green CI

---

## ⚠️ CRITICAL: Required Status Check Configuration

**Current State**: Ruleset `26335898` is active but has EMPTY `required_status_checks` list
**Required State**: Must enforce `CI Gate / required-checks` as blocking status

### Step-by-Step Configuration

#### Option A: GitHub Web UI (Recommended)

1. **Navigate to Repository Settings**
   ```
   https://github.com/Infradevandops/NAMASKAHsms/settings
   ```

2. **Go to Branches Section**
   - Click "Branches" in left sidebar
   - Find "Branch protection rules" or "Rulesets"

3. **Edit Ruleset `26335898`** (or create new rule for `main`)
   - Click on existing ruleset for `main` branch
   - Scroll to "Require status checks to pass before merging"
   - **Enable** the checkbox

4. **Add Required Status Check**
   - In the "Status checks that are required" field, search for:
     ```
     CI Gate / required-checks
     ```
   - **Select it** from the dropdown
   - This is the aggregate job from `.github/workflows/ci.yml` line 302

5. **Additional Recommended Settings**
   - ✅ Require status checks to pass before merging
   - ✅ Require branches to be up to date before merging
   - ✅ Require conversation resolution before merging
   - ✅ Do not allow bypassing the above settings
   - ⚠️ **DO NOT** enable "Allow force pushes" - defeats the purpose

6. **Save Changes**
   - Click "Save changes" or "Update ruleset"
   - Verify the status check appears in the list

#### Option B: GitHub API (For Automation)

**Prerequisites**: GitHub token with `repo` scope

```bash
# Get current branch protection
curl -H "Authorization: token $GITHUB_TOKEN" \
  https://api.github.com/repos/Infradevandops/NAMASKAHsms/branches/main/protection

# Update required status checks
curl -X PUT \
  -H "Authorization: token $GITHUB_TOKEN" \
  -H "Accept: application/vnd.github.v3+json" \
  https://api.github.com/repos/Infradevandops/NAMASKAHsms/branches/main/protection/required_status_checks \
  -d '{
    "strict": true,
    "contexts": [
      "CI Gate / required-checks"
    ]
  }'
```

#### Option C: GitHub CLI (If `gh` is installed)

```bash
# View current protection
gh api repos/Infradevandops/NAMASKAHsms/branches/main/protection

# Enable required status check
gh api -X PUT \
  repos/Infradevandops/NAMASKAHsms/branches/main/protection/required_status_checks \
  -f strict=true \
  -f 'contexts[]=CI Gate / required-checks'
```

---

## Verification Steps

### 1. Verify Protection is Active

**Via GitHub UI**:
- Navigate to: `https://github.com/Infradevandops/NAMASKAHsms/settings/branches`
- Confirm ruleset shows "1 required status check" (not 0)
- Status check name should be: `CI Gate / required-checks`

**Via API**:
```bash
curl -H "Authorization: token $GITHUB_TOKEN" \
  https://api.github.com/repos/Infradevandops/NAMASKAHsms/branches/main/protection/required_status_checks
```

Expected response:
```json
{
  "url": "https://api.github.com/repos/Infradevandops/NAMASKAHsms/branches/main/protection/required_status_checks",
  "strict": true,
  "contexts": [
    "CI Gate / required-checks"
  ],
  "contexts_url": "https://api.github.com/repos/Infradevandops/NAMASKAHsms/branches/main/protection/required_status_checks/contexts"
}
```

### 2. Test Protection (Dry Run)

Create a test PR that intentionally fails CI:

```bash
# Create test branch
git checkout -b test/branch-protection
echo "# Test" >> README.md
git add README.md
git commit -m "test: verify branch protection blocks failing CI"

# Push and create PR
git push origin test/branch-protection
gh pr create --title "TEST: Branch Protection" --body "Should be blocked if CI fails"
```

**Expected Behavior**:
- If CI fails: PR shows "Merging is blocked" with red X
- Merge button should be disabled
- Cannot merge until CI is green

### 3. Verify Deployment Trigger

After branch protection is active:

1. **Push to main** (via merged PR)
2. **Verify CI runs** automatically
3. **Verify deployment workflow** only triggers after CI succeeds
4. **Check deployment workflow** validates:
   - Workflow ID: `182845832` (CI Gate)
   - Branch: `main`
   - Conclusion: `success`
   - SHA: 40-character hex (not stale)

---

## CI Gate Workflow Details

### Required Status Check Name
```
CI Gate / required-checks
```

### Workflow Location
```
.github/workflows/ci.yml
```

### Job Definition (Lines 302-330)
```yaml
required-checks:
  name: CI Gate / required-checks
  runs-on: ubuntu-22.04
  if: always()
  needs:
    - secrets-scan
    - code-quality
    - dependency-audit
    - frontend-unit-tests
    - python-tests
    - e2e-tests
    - codeql
  steps:
    - name: Enforce every required result
      env:
        SECRETS: ${{ needs.secrets-scan.result }}
        QUALITY: ${{ needs.code-quality.result }}
        DEPENDENCIES: ${{ needs.dependency-audit.result }}
        FRONTEND: ${{ needs.frontend-unit-tests.result }}
        PYTHON: ${{ needs.python-tests.result }}
        E2E: ${{ needs.e2e-tests.result }}
        CODEQL: ${{ needs.codeql.result }}
      run: |
        set -eu
        for result in "$SECRETS" "$QUALITY" "$DEPENDENCIES" "$FRONTEND" "$PYTHON" "$CODEQL"; do
          test "$result" = success || { echo "Required CI job did not succeed: $result"; exit 1; }
        done
        test "$E2E" = success || { echo "Required E2E job did not succeed: $E2E"; exit 1; }
```

### What This Job Does
1. **Waits** for all 7 required jobs to complete
2. **Fails** if ANY required job is not `success`
3. **Provides** single aggregate status for branch protection
4. **Blocks** merge if any check fails (when branch protection is active)

---

## Deployment Workflow Protection

### Current State (Lines 1-14 of `.github/workflows/deploy.yml`)

```yaml
name: Deploy to Production

on:
  workflow_run:
    workflows: ["CI Gate"]
    types: [completed]
    branches: [main]

concurrency:
  group: production-deployment
  cancel-in-progress: false
```

### Validation Logic (Lines 20-50)

The deployment workflow validates:

1. **Workflow Identity**: Must be CI Gate (ID: `182845832`)
2. **Branch**: Must be `main`
3. **Conclusion**: Must be `success` (not `failure`, `cancelled`, `skipped`)
4. **SHA**: Must be 40-character commit hash (not stale)
5. **Event**: Must be `push` or valid `workflow_run`

```bash
# From deploy.yml validation step
if [ "$WORKFLOW_ID" != "182845832" ]; then
  echo "ERROR: Deployment can only be triggered by 'CI Gate' workflow"
  exit 1
fi

if [ "$BRANCH" != "main" ]; then
  echo "ERROR: Deployment can only run from main branch"
  exit 1
fi

if [ "$CONCLUSION" != "success" ]; then
  echo "ERROR: CI did not succeed (conclusion: $CONCLUSION)"
  exit 1
fi
```

---

## Troubleshooting

### Issue: Status Check Not Appearing

**Symptoms**: "CI Gate / required-checks" not in dropdown when configuring branch protection

**Solutions**:
1. **Wait for CI to run once** - GitHub only shows status checks that have run at least once
2. **Check workflow name** - Must match exactly: `CI Gate / required-checks`
3. **Verify job completed** - Check recent CI runs show the aggregate job
4. **Try searching** - Type exact name in search box (case-sensitive)

### Issue: Can Still Merge Despite Failing CI

**Symptoms**: Merge button enabled even when CI is red

**Causes**:
1. Branch protection not configured correctly
2. Required status check name mismatch
3. User has admin bypass enabled
4. Force push allowed (defeats protection)

**Fix**:
- Verify ruleset has `required_status_checks` with correct context
- Disable "Allow administrators to bypass" if testing
- Ensure "Do not allow bypassing" is checked

### Issue: Deployment Runs with Stale SHA

**Symptoms**: Deployment deploys different commit than CI tested

**Root Cause**: Server script uses `git pull origin main` instead of exact SHA

**Fix**: Already implemented in deploy script:
```bash
# Correct (current implementation)
git fetch origin
git checkout "$TESTED_SHA"

# Incorrect (old implementation)
git pull origin main  # ❌ Uses latest, not tested SHA
```

### Issue: CI Passes But Deployment Fails

**Expected Behavior**: This is correct if post-CI issues exist (migration failure, Neon auth, health check)

**Investigation**:
1. Check deployment logs for exact failure point
2. Verify Neon credentials in production environment
3. Test migrations locally: `alembic upgrade head`
4. Check application health endpoint: `curl https://www.vrenum.app/health`

---

## Security Considerations

### What Branch Protection DOES
✅ Prevents merging without CI passing
✅ Ensures all code is tested before production
✅ Blocks force push to protected branch
✅ Requires conversation resolution

### What Branch Protection DOES NOT
❌ Prevent direct pushes by repository admins (unless "no bypass" enabled)
❌ Validate the quality of tests (only that they pass)
❌ Prevent deployment if branch protection is misconfigured
❌ Guarantee production health (needs post-deploy verification)

### Additional Recommendations

1. **Enable "Require conversation resolution"**
   - Forces all PR review comments to be resolved
   - Prevents premature merging

2. **Enable "Require signed commits"**
   - Ensures commit authenticity
   - Prevents spoofed commits

3. **Limit direct push access**
   - Only allow merges via PR
   - Even admins should use PR workflow

4. **Configure CODEOWNERS**
   - Require specific team approval for critical files
   - Example: `/.github/workflows/ @security-team`

5. **Enable "Require deployments to succeed"**
   - Block merge until staging deployment succeeds
   - Catch environment-specific issues early

---

## Post-Configuration Checklist

After configuring branch protection:

- [ ] Verify ruleset shows required status check
- [ ] Test with a PR that has passing CI (should merge)
- [ ] Test with a PR that has failing CI (should block)
- [ ] Verify deployment only triggers on success
- [ ] Confirm exact SHA is deployed (not latest main)
- [ ] Check post-deploy smoke tests run
- [ ] Document any admin bypass exceptions
- [ ] Train team on new merge requirements
- [ ] Update CONTRIBUTING.md with new process

---

## References

- **GitHub Docs**: [Branch Protection Rules](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches)
- **Task Document**: `docs/engineering/CI_GREEN_DEPLOYMENT_GATE_TASK.md`
- **CI Workflow**: `.github/workflows/ci.yml`
- **Deploy Workflow**: `.github/workflows/deploy.yml`
- **Sprint Status**: `docs/status/ACTIVE_SPRINT.md`

---

## Contact

If branch protection cannot be configured due to permissions:
1. Contact repository owner/admin
2. Share this document
3. Verify configuration using verification steps above
4. Request confirmation when complete

**Configuration Time**: ~10 minutes
**Verification Time**: ~5 minutes
**Testing Time**: ~15 minutes (create test PR)

**Total Effort**: ~30 minutes
