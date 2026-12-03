#!/bin/bash
# ─── Setup Cron Job for Daily Report at 2:00 PM IST ───
# This script auto-detects the server timezone and calculates
# the correct cron time so it always runs at 2:00 PM IST.

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PYTHON_PATH="$(which python3 || which python)"

# Ensure python was found
if [ -z "$PYTHON_PATH" ]; then
    echo "❌ Python not found! Install python3 first."
    exit 1
fi

# Full path to main.py
MAIN_SCRIPT="$SCRIPT_DIR/main.py"

# Verify main.py exists
if [ ! -f "$MAIN_SCRIPT" ]; then
    echo "❌ main.py not found at $MAIN_SCRIPT"
    exit 1
fi

# ─── Detect server timezone and calculate correct cron time ───
# Target: 2:00 PM IST = 14:00 IST = 08:30 UTC

# Get server's current UTC offset in seconds
SERVER_UTC_OFFSET=$(date +%z | sed 's/\([+-]\)\([0-9][0-9]\)\([0-9][0-9]\)/\1\2 \3/')
OFFSET_SIGN=$(echo "$SERVER_UTC_OFFSET" | cut -c1)
OFFSET_HOURS=$(echo "$SERVER_UTC_OFFSET" | awk '{print $1}' | sed 's/[+-]0*//')
OFFSET_MINUTES=$(echo "$SERVER_UTC_OFFSET" | awk '{print $2}' | sed 's/^0//')

# Handle empty values (UTC server)
[ -z "$OFFSET_HOURS" ] && OFFSET_HOURS=0
[ -z "$OFFSET_MINUTES" ] && OFFSET_MINUTES=0

# Convert server offset to total minutes
if [ "$OFFSET_SIGN" = "+" ]; then
    SERVER_OFFSET_MIN=$((OFFSET_HOURS * 60 + OFFSET_MINUTES))
else
    SERVER_OFFSET_MIN=$((-OFFSET_HOURS * 60 - OFFSET_MINUTES))
fi

# IST offset is +5:30 = +330 minutes
IST_OFFSET_MIN=330

# Target time in IST: 14:00 (2:00 PM)
TARGET_IST_HOUR=14
TARGET_IST_MIN=0

# Convert target IST time to server local time
# server_time = IST_time - IST_offset + server_offset
# In minutes from midnight:
TARGET_IST_TOTAL_MIN=$((TARGET_IST_HOUR * 60 + TARGET_IST_MIN))
SERVER_TOTAL_MIN=$((TARGET_IST_TOTAL_MIN - IST_OFFSET_MIN + SERVER_OFFSET_MIN))

# Handle day wraparound
if [ $SERVER_TOTAL_MIN -lt 0 ]; then
    SERVER_TOTAL_MIN=$((SERVER_TOTAL_MIN + 1440))
elif [ $SERVER_TOTAL_MIN -ge 1440 ]; then
    SERVER_TOTAL_MIN=$((SERVER_TOTAL_MIN - 1440))
fi

CRON_HOUR=$((SERVER_TOTAL_MIN / 60))
CRON_MIN=$((SERVER_TOTAL_MIN % 60))

echo ""
echo "┌──────────────────────────────────────────────────────────┐"
echo "│  🕐 Timezone Detection                                  │"
echo "├──────────────────────────────────────────────────────────┤"
echo "│  Server timezone:  $(date +%Z) (UTC offset: $(date +%z))"
echo "│  Server offset:    ${SERVER_OFFSET_MIN} minutes from UTC"
echo "│  IST offset:       ${IST_OFFSET_MIN} minutes from UTC"
echo "│  Target time:      2:00 PM IST (14:00 IST)"
echo "│  Cron schedule:    ${CRON_MIN} ${CRON_HOUR} * * *  (server local time)"
echo "│  That means:       $(printf '%02d:%02d' $CRON_HOUR $CRON_MIN) $(date +%Z) = 14:00 IST"
echo "└──────────────────────────────────────────────────────────┘"
echo ""

# Cron command: cd to project dir first, then run with full paths
CRON_CMD="${CRON_MIN} ${CRON_HOUR} * * * cd $SCRIPT_DIR && $PYTHON_PATH $MAIN_SCRIPT >> $SCRIPT_DIR/cron.log 2>&1"

# Remove any existing YouTube Analyzer cron entries (clean slate)
(crontab -l 2>/dev/null | grep -v "YouTube" | grep -v "main.py" | grep -v "youtube") | crontab -

# Add the new cron job
(crontab -l 2>/dev/null; echo "# YouTube AI Niche Analyzer - Daily at 2:00 PM IST (${CRON_MIN} ${CRON_HOUR} server local)"; echo "$CRON_CMD") | crontab -

echo "✅ Cron job set up successfully!"
echo "   Schedule: Daily at 2:00 PM IST"
echo "   Cron:     ${CRON_MIN} ${CRON_HOUR} * * * (server local = $(printf '%02d:%02d' $CRON_HOUR $CRON_MIN) $(date +%Z))"
echo "   Python:   $PYTHON_PATH"
echo "   Script:   $MAIN_SCRIPT"
echo "   Logs:     $SCRIPT_DIR/cron.log"
echo "   Errors:   $SCRIPT_DIR/analyzer.log"
echo ""
echo "   Current crontab:"
crontab -l 2>/dev/null
echo ""
echo "   View cron jobs:  crontab -l"
echo "   View cron logs:  tail -f $SCRIPT_DIR/cron.log"
echo "   View app logs:   tail -f $SCRIPT_DIR/analyzer.log"
echo ""
echo "   To run manually: cd $SCRIPT_DIR && $PYTHON_PATH main.py"
