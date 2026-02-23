#!/bin/bash
# Wrapper script for running Jira Sprint Reporter
# Can be used for cron jobs or manual execution

set -e

# Configuration
SCRIPT_DIR="$HOME"
PYTHON_SCRIPT="$SCRIPT_DIR/jira_sprint_reporter.py"
LOG_FILE="$HOME/jira_sprint_reporter.log"
LAST_RUN_FILE="$HOME/.jira_sprint_reporter_last_run"

# Function to log with timestamp
log() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] $1" | tee -a "$LOG_FILE"
}

# Check if we should run (for bi-weekly automation)
check_should_run() {
    if [ ! -f "$LAST_RUN_FILE" ]; then
        # First run
        return 0
    fi

    last_run=$(cat "$LAST_RUN_FILE")
    current_date=$(date +%s)
    days_diff=$(( (current_date - last_run) / 86400 ))

    # Run if it's been at least 12 days (allowing some flexibility for weekly scheduling)
    if [ $days_diff -ge 12 ]; then
        return 0
    else
        log "Skipping run - only $days_diff days since last run (need 12+)"
        return 1
    fi
}

# Main execution
main() {
    log "========================================"
    log "Jira Sprint Reporter - Automated Run"
    log "========================================"

    # Check if this is a forced run
    if [ "$1" = "--force" ]; then
        log "Forced run requested"
    else
        # Check if we should run based on schedule
        if ! check_should_run; then
            exit 0
        fi
    fi

    # Ensure gcloud authentication is valid
    if ! gcloud auth print-access-token >/dev/null 2>&1; then
        log "ERROR: gcloud authentication failed. Please run:"
        log "  gcloud auth login --enable-gdrive-access"
        exit 1
    fi

    # Run the Python script
    log "Running sprint report generator..."
    if python3 "$PYTHON_SCRIPT" 2>&1 | tee -a "$LOG_FILE"; then
        log "✓ Sprint report completed successfully"
        # Update last run timestamp
        date +%s > "$LAST_RUN_FILE"
    else
        log "✗ Sprint report failed"
        exit 1
    fi

    log "========================================"
}

# Run main function
main "$@"
