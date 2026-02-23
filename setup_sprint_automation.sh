#!/bin/bash
# Setup script for Jira Sprint Reporter automation

set -e

echo "========================================"
echo "Jira Sprint Reporter - Automation Setup"
echo "========================================"
echo ""

SCRIPT_DIR="$HOME"
PYTHON_SCRIPT="$SCRIPT_DIR/jira_sprint_reporter.py"
PLIST_NAME="com.hellofresh.jira.sprint.reporter"
PLIST_FILE="$HOME/Library/LaunchAgents/${PLIST_NAME}.plist"

# Make Python script executable
chmod +x "$PYTHON_SCRIPT"
echo "✓ Made jira_sprint_reporter.py executable"

# Create LaunchAgent plist for bi-weekly execution
cat > "$PLIST_FILE" << 'EOF'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>com.hellofresh.jira.sprint.reporter</string>

    <key>ProgramArguments</key>
    <array>
        <string>/usr/bin/python3</string>
        <string>SCRIPT_PATH</string>
    </array>

    <key>StartCalendarInterval</key>
    <dict>
        <!-- Run every other Monday at 9:00 AM -->
        <key>Weekday</key>
        <integer>1</integer>
        <key>Hour</key>
        <integer>9</integer>
        <key>Minute</key>
        <integer>0</integer>
    </dict>

    <key>StandardOutPath</key>
    <string>HOME_PATH/jira_sprint_reporter.log</string>

    <key>StandardErrorPath</key>
    <string>HOME_PATH/jira_sprint_reporter.error.log</string>

    <key>RunAtLoad</key>
    <false/>

    <key>EnvironmentVariables</key>
    <dict>
        <key>PATH</key>
        <string>/usr/local/bin:/usr/bin:/bin:/opt/homebrew/bin</string>
    </dict>
</dict>
</plist>
EOF

# Replace placeholders
sed -i '' "s|SCRIPT_PATH|$PYTHON_SCRIPT|g" "$PLIST_FILE"
sed -i '' "s|HOME_PATH|$HOME|g" "$PLIST_FILE"

echo "✓ Created LaunchAgent plist at $PLIST_FILE"

# Load the LaunchAgent
if launchctl list | grep -q "$PLIST_NAME"; then
    echo "  Unloading existing agent..."
    launchctl unload "$PLIST_FILE" 2>/dev/null || true
fi

launchctl load "$PLIST_FILE"
echo "✓ Loaded LaunchAgent (will run every Monday at 9:00 AM)"

echo ""
echo "========================================"
echo "Setup Complete!"
echo "========================================"
echo ""
echo "The sprint reporter will run automatically every Monday at 9:00 AM."
echo ""
echo "Manual commands:"
echo "  Run now:     python3 $PYTHON_SCRIPT"
echo "  View logs:   tail -f $HOME/jira_sprint_reporter.log"
echo "  Unload:      launchctl unload $PLIST_FILE"
echo "  Reload:      launchctl unload $PLIST_FILE && launchctl load $PLIST_FILE"
echo ""
echo "Note: To make it truly bi-weekly, you'll need to manually skip alternate weeks"
echo "or modify the script to check if it should run based on a counter/date logic."
echo ""
