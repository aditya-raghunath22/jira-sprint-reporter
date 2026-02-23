#!/bin/bash
# Setup cron job for bi-weekly sprint reports

set -e

echo "========================================"
echo "Jira Sprint Reporter - Cron Setup"
echo "========================================"
echo ""

SCRIPT_DIR="$HOME"
WRAPPER_SCRIPT="$SCRIPT_DIR/run_sprint_report.sh"

# Make scripts executable
chmod +x "$WRAPPER_SCRIPT"
chmod +x "$SCRIPT_DIR/jira_sprint_reporter.py"
echo "✓ Made scripts executable"

# Create cron entry
CRON_ENTRY="0 9 * * 1 $WRAPPER_SCRIPT >> $HOME/jira_sprint_reporter_cron.log 2>&1"

echo ""
echo "Recommended cron entry (runs every Monday at 9:00 AM):"
echo "$CRON_ENTRY"
echo ""
echo "The wrapper script includes bi-weekly logic, so it will automatically"
echo "skip runs that are less than 12 days apart."
echo ""

# Check if cron entry already exists
if crontab -l 2>/dev/null | grep -q "run_sprint_report.sh"; then
    echo "⚠ Cron entry already exists. Current crontab:"
    echo ""
    crontab -l | grep "run_sprint_report.sh"
    echo ""
    read -p "Do you want to update it? (y/n): " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        echo "Setup cancelled."
        exit 0
    fi
    # Remove old entry
    (crontab -l 2>/dev/null | grep -v "run_sprint_report.sh") | crontab -
fi

# Add cron entry
(crontab -l 2>/dev/null; echo "$CRON_ENTRY") | crontab -

echo ""
echo "✓ Cron job installed successfully!"
echo ""
echo "Manual commands:"
echo "  Run now:         bash $WRAPPER_SCRIPT --force"
echo "  View logs:       tail -f $HOME/jira_sprint_reporter.log"
echo "  View cron log:   tail -f $HOME/jira_sprint_reporter_cron.log"
echo "  List cron jobs:  crontab -l"
echo "  Remove cron:     crontab -l | grep -v 'run_sprint_report.sh' | crontab -"
echo ""
echo "The automation will run every Monday at 9:00 AM (with bi-weekly logic)."
echo ""
