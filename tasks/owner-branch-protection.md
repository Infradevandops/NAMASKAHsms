# OWNER TASK: Sprint N — Configure GitHub Branch Protection

**ID**: SPRINT-N
**Owner**: You (GitHub admin action)
**Priority**: P1
**Status**: ⚠️ Documented, not yet applied
**Created**: December 7, 2026

---

## Context

Branch protection on `main` is not configured. This means:
- Code can be pushed directly to `main` without CI passing
- The deploy pipeline can fire on broken code
- No required reviewers enforced

The CI gate (`required-checks` job) is already wired — it just needs to be enforced at the GitHub level.

---

## Steps

1. **Go to** https://github.com/Infradevandops/NAMASKAHsms/settings/branches

2. **Click "Add branch protection rule"**

3. **Branch name pattern**: `main`

4. **Enable these settings**:

   | Setting | Value |
   |---------|-------|
   | Require a pull request before merging | ✅ ON |
   | Require approvals | 1 (or 0 if solo) |
   | Require status checks to pass before merging | ✅ ON |
   | Require branches to be up to date before merging | ✅ ON |
   | Status checks required | `CI Gate / required-checks` |
   | Do not allow bypassing the above settings | ✅ ON (recommended) |
   | Restrict who can push to matching branches | ✅ ON — add your GitHub username |

5. **Click "Create"**

### Required status check name

The exact check name to add is:
```
CI Gate / required-checks
```
This is the `required-checks` job in `.github/workflows/ci.yml` which gates on all 5 enabled jobs.

---

## After enabling

- All pushes to `main` must go through a PR
- PR cannot merge unless `required-checks` passes
- Deploy pipeline only fires on clean CI

### Verify it works

1. Create a test branch with a deliberate flake8 error
2. Open a PR to `main`
3. Confirm the PR is blocked until the error is fixed

---

## Done when

- Branch protection rule active on `main`
- Test PR blocked by failing CI
- Update `SPRINT-N` status to ✅ in ACTIVE_SPRINT.md
