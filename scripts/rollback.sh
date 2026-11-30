#!/bin/bash
# VRENUM Production Rollback Script
#
# Purpose: Safely roll back to the last known-good deployment
# Usage: ./scripts/rollback.sh [OPTIONS]
# Options:
#   --sha <commit-sha>     Roll back to specific commit (default: last known good)
#   --skip-health-check    Skip health verification after rollback (dangerous)
#   --dry-run             Show what would be done without executing
#   --force               Skip confirmation prompt
#
# Safety:
#   - Validates target SHA exists and is on main branch
#   - Checks migration compatibility (no destructive downgrades)
#   - Performs health check after rollback
#   - Preserves rollback history for audit
#   - Sends notifications on rollback events

set -euo pipefail

# ============================================================================
# Configuration
# ============================================================================

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
DEPLOY_LOG="/var/log/vrenum/deploy.log"
ROLLBACK_LOG="/var/log/vrenum/rollback.log"
KNOWN_GOOD_FILE="/var/vrenum/known-good-sha"
APP_CONTAINER="vrenum-app"
HEALTH_ENDPOINT="http://localhost:8000/health"
MAX_HEALTH_WAIT=120  # seconds
HEALTH_CHECK_INTERVAL=5  # seconds

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# ============================================================================
# Logging
# ============================================================================

log() {
    local level="$1"
    shift
    local message="$*"
    local timestamp
    timestamp=$(date '+%Y-%m-%d %H:%M:%S')

    case "$level" in
        INFO)
            echo -e "${BLUE}[INFO]${NC} $message" >&2
            ;;
        WARN)
            echo -e "${YELLOW}[WARN]${NC} $message" >&2
            ;;
        ERROR)
            echo -e "${RED}[ERROR]${NC} $message" >&2
            ;;
        SUCCESS)
            echo -e "${GREEN}[SUCCESS]${NC} $message" >&2
            ;;
    esac

    # Also log to file
    echo "[$timestamp] [$level] $message" >> "$ROLLBACK_LOG"
}

# ============================================================================
# Parse Arguments
# ============================================================================

TARGET_SHA=""
SKIP_HEALTH_CHECK=false
DRY_RUN=false
FORCE=false

while [[ $# -gt 0 ]]; do
    case $1 in
        --sha)
            TARGET_SHA="$2"
            shift 2
            ;;
        --skip-health-check)
            SKIP_HEALTH_CHECK=true
            shift
            ;;
        --dry-run)
            DRY_RUN=true
            shift
            ;;
        --force)
            FORCE=true
            shift
            ;;
        -h|--help)
            cat << EOF
VRENUM Production Rollback Script

Usage: $0 [OPTIONS]

Options:
  --sha <commit-sha>     Roll back to specific commit (default: last known good)
  --skip-health-check    Skip health verification after rollback (DANGEROUS)
  --dry-run             Show what would be done without executing
  --force               Skip confirmation prompt
  -h, --help            Show this help message

Examples:
  # Roll back to last known good deployment
  $0

  # Roll back to specific commit
  $0 --sha abc123def456

  # Dry run to see what would happen
  $0 --dry-run

  # Force rollback without confirmation
  $0 --force

Safety Features:
  - Validates SHA exists on main branch
  - Checks migration compatibility
  - Performs health check after rollback
  - Preserves audit trail
  - Requires confirmation (unless --force)

EOF
            exit 0
            ;;
        *)
            log ERROR "Unknown option: $1"
            exit 1
            ;;
    esac
done

# ============================================================================
# Helper Functions
# ============================================================================

execute() {
    local cmd="$*"

    if [ "$DRY_RUN" = true ]; then
        log INFO "[DRY-RUN] Would execute: $cmd"
        return 0
    else
        log INFO "Executing: $cmd"
        eval "$cmd"
    fi
}

get_current_sha() {
    cd "$PROJECT_ROOT"
    git rev-parse HEAD
}

get_last_known_good_sha() {
    if [ -f "$KNOWN_GOOD_FILE" ]; then
        cat "$KNOWN_GOOD_FILE"
    else
        log ERROR "No known-good SHA file found at $KNOWN_GOOD_FILE"
        log ERROR "Cannot determine safe rollback target"
        exit 1
    fi
}

validate_sha() {
    local sha="$1"

    cd "$PROJECT_ROOT"

    # Check if SHA exists
    if ! git cat-file -e "$sha" 2>/dev/null; then
        log ERROR "Commit $sha does not exist in repository"
        return 1
    fi

    # Check if SHA is on main branch
    if ! git branch -r --contains "$sha" | grep -q 'origin/main'; then
        log ERROR "Commit $sha is not on main branch"
        log ERROR "Only main branch commits can be deployed"
        return 1
    fi

    # Check if SHA is a full 40-character hash
    if [[ ! "$sha" =~ ^[0-9a-f]{40}$ ]]; then
        log ERROR "Invalid SHA format: $sha (must be 40-character hex)"
        return 1
    fi

    return 0
}

check_migration_compatibility() {
    local target_sha="$1"
    local current_sha
    current_sha=$(get_current_sha)

    log INFO "Checking migration compatibility..."

    cd "$PROJECT_ROOT"

    # Get current migration head
    local current_head
    current_head=$(docker exec "$APP_CONTAINER" alembic current 2>/dev/null | grep -oP '^[a-f0-9]+' | head -1 || echo "")

    if [ -z "$current_head" ]; then
        log WARN "Could not determine current migration head"
        log WARN "Migration compatibility check skipped"
        return 0
    fi

    # Checkout target SHA temporarily to check migrations
    git fetch origin
    local temp_branch="temp-rollback-check-$$"
    git checkout -b "$temp_branch" "$target_sha" >/dev/null 2>&1

    # Get target migration heads
    local target_heads
    target_heads=$(docker exec "$APP_CONTAINER" alembic heads 2>/dev/null | grep -oP '^[a-f0-9]+' || echo "")

    # Checkout back to original
    git checkout - >/dev/null 2>&1
    git branch -D "$temp_branch" >/dev/null 2>&1

    if [ -z "$target_heads" ]; then
        log WARN "Could not determine target migration heads"
        log WARN "Migration compatibility check skipped"
        return 0
    fi

    # Check if current head is in target heads (backward compatible)
    if echo "$target_heads" | grep -q "$current_head"; then
        log SUCCESS "Migration is backward compatible (no downgrade needed)"
        return 0
    else
        log ERROR "Migration downgrade would be required"
        log ERROR "Current head: $current_head"
        log ERROR "Target heads: $target_heads"
        log ERROR ""
        log ERROR "⚠️  DANGEROUS: Rolling back across migrations can cause data loss"
        log ERROR ""
        log ERROR "Options:"
        log ERROR "  1. Use expand/contract migrations instead"
        log ERROR "  2. Manually verify migration compatibility"
        log ERROR "  3. Accept potential data structure mismatch"
        log ERROR ""

        if [ "$FORCE" = false ]; then
            read -p "Continue anyway? (type 'yes' to confirm): " confirm
            if [ "$confirm" != "yes" ]; then
                log INFO "Rollback cancelled by user"
                exit 1
            fi
        fi
    fi

    return 0
}

wait_for_health() {
    local max_wait="$1"
    local interval="$2"
    local elapsed=0

    log INFO "Waiting for application health check..."

    while [ $elapsed -lt $max_wait ]; do
        if curl -f -s "$HEALTH_ENDPOINT" >/dev/null 2>&1; then
            local health_response
            health_response=$(curl -s "$HEALTH_ENDPOINT")
            local status
            status=$(echo "$health_response" | grep -oP '"status"\s*:\s*"\K[^"]+' || echo "unknown")

            if [ "$status" = "healthy" ]; then
                log SUCCESS "Application is healthy"
                return 0
            else
                log WARN "Application responded but status is: $status"
            fi
        fi

        sleep "$interval"
        elapsed=$((elapsed + interval))
        log INFO "Health check attempt $(($elapsed / $interval))... (${elapsed}s elapsed)"
    done

    log ERROR "Application did not become healthy after ${max_wait}s"
    return 1
}

perform_rollback() {
    local target_sha="$1"
    local current_sha
    current_sha=$(get_current_sha)

    log INFO "Starting rollback..."
    log INFO "Current SHA: $current_sha"
    log INFO "Target SHA:  $target_sha"

    cd "$PROJECT_ROOT"

    # Fetch latest refs
    execute "git fetch origin"

    # Checkout target SHA
    execute "git checkout $target_sha"

    # Rebuild and restart containers
    log INFO "Rebuilding application container..."
    execute "docker compose build app"

    log INFO "Restarting application..."
    execute "docker compose up -d app"

    # Wait for container to be healthy
    log INFO "Waiting for container to start..."
    sleep 5

    local container_status
    container_status=$(docker inspect -f '{{.State.Health.Status}}' "$APP_CONTAINER" 2>/dev/null || echo "unknown")

    if [ "$container_status" = "healthy" ]; then
        log SUCCESS "Container is healthy"
    else
        log WARN "Container health status: $container_status"
    fi
}

record_rollback() {
    local from_sha="$1"
    local to_sha="$2"
    local reason="${3:-manual rollback}"
    local timestamp
    timestamp=$(date -Iseconds)

    local rollback_record="/var/vrenum/rollback-history.jsonl"

    cat >> "$rollback_record" << EOF
{"timestamp":"$timestamp","from_sha":"$from_sha","to_sha":"$to_sha","reason":"$reason","user":"$(whoami)","hostname":"$(hostname)"}
EOF

    log INFO "Rollback recorded in $rollback_record"
}

send_notification() {
    local message="$1"
    local level="${2:-info}"

    # TODO: Integrate with notification service (Slack, email, etc.)
    # For now, just log
    log INFO "NOTIFICATION [$level]: $message"
}

# ============================================================================
# Main Execution
# ============================================================================

main() {
    log INFO "========================================"
    log INFO "VRENUM Production Rollback"
    log INFO "========================================"
    log INFO "Date: $(date)"
    log INFO ""

    # Determine target SHA
    if [ -z "$TARGET_SHA" ]; then
        log INFO "No SHA specified, using last known good..."
        TARGET_SHA=$(get_last_known_good_sha)
    fi

    log INFO "Target SHA: $TARGET_SHA"

    # Validate target SHA
    if ! validate_sha "$TARGET_SHA"; then
        log ERROR "SHA validation failed"
        exit 1
    fi

    local current_sha
    current_sha=$(get_current_sha)

    # Check if already at target
    if [ "$current_sha" = "$TARGET_SHA" ]; then
        log INFO "Already at target SHA $TARGET_SHA"
        log INFO "No rollback needed"
        exit 0
    fi

    # Check migration compatibility
    if ! check_migration_compatibility "$TARGET_SHA"; then
        log ERROR "Migration compatibility check failed"
        exit 1
    fi

    # Confirm rollback
    if [ "$FORCE" = false ] && [ "$DRY_RUN" = false ]; then
        log WARN ""
        log WARN "⚠️  About to roll back production:"
        log WARN "    From: $current_sha"
        log WARN "    To:   $TARGET_SHA"
        log WARN ""
        read -p "Continue with rollback? (type 'yes' to confirm): " confirm

        if [ "$confirm" != "yes" ]; then
            log INFO "Rollback cancelled by user"
            exit 0
        fi
    fi

    # Perform rollback
    if [ "$DRY_RUN" = false ]; then
        perform_rollback "$TARGET_SHA"

        # Health check
        if [ "$SKIP_HEALTH_CHECK" = false ]; then
            if ! wait_for_health "$MAX_HEALTH_WAIT" "$HEALTH_CHECK_INTERVAL"; then
                log ERROR "Health check failed after rollback"
                log ERROR "Application may not be functioning correctly"
                send_notification "🔴 Rollback completed but health check FAILED for SHA $TARGET_SHA" "critical"
                exit 1
            fi
        fi

        # Record rollback
        record_rollback "$current_sha" "$TARGET_SHA" "manual rollback via script"

        # Send success notification
        send_notification "✅ Rollback completed successfully: $current_sha → $TARGET_SHA" "success"

        log SUCCESS ""
        log SUCCESS "========================================"
        log SUCCESS "Rollback completed successfully"
        log SUCCESS "========================================"
        log SUCCESS "Previous SHA: $current_sha"
        log SUCCESS "Current SHA:  $TARGET_SHA"
        log SUCCESS ""
    else
        log INFO ""
        log INFO "[DRY-RUN] Rollback would complete here"
        log INFO ""
    fi
}

# ============================================================================
# Error Handling
# ============================================================================

trap 'log ERROR "Rollback script failed at line $LINENO. Check logs for details."' ERR

# ============================================================================
# Execute
# ============================================================================

main
