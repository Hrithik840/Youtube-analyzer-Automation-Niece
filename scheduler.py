"""
YouTube AI Niche Analyzer — Smart Scheduler

This script is called by Windows Task Scheduler. It ensures:
  1. The report runs at exactly 2:00 PM IST daily.
  2. If the laptop was OFF at 2 PM, the report is sent as soon as
     the laptop turns on (catch-up mode).
  3. The report is sent only ONCE per day — never duplicated.

How it works:
  - Tracks the last successful run date in 'last_run.txt'
  - On each trigger, checks if today's report has already been sent
  - If not sent and current time >= 2:00 PM IST → runs and sends report
  - If not sent and it's before 2:00 PM IST → skips (too early)
"""
import sys
import os
import json
import logging
import traceback

# Fix Windows console encoding — force UTF-8 so emojis don't crash
if os.name == 'nt':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    sys.stderr.reconfigure(encoding='utf-8', errors='replace')
from pathlib import Path
from datetime import datetime, timezone, timedelta

# ─── Setup ──────────────────────────────────────────────────────
BASE_DIR = Path(__file__).resolve().parent
LAST_RUN_FILE = BASE_DIR / "last_run.json"
LOG_FILE = BASE_DIR / "scheduler.log"

# IST timezone offset: UTC+5:30
IST = timezone(timedelta(hours=5, minutes=30))
SCHEDULED_HOUR = 14  # 2:00 PM IST
SCHEDULED_MINUTE = 0

# ─── Logging ────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler(LOG_FILE, encoding="utf-8"),
        logging.StreamHandler(),
    ],
)
logger = logging.getLogger("scheduler")


def get_ist_now() -> datetime:
    """Get current time in IST."""
    return datetime.now(IST)


def get_last_run_date() -> str | None:
    """Read the last successful run date from tracking file."""
    try:
        if LAST_RUN_FILE.exists():
            data = json.loads(LAST_RUN_FILE.read_text(encoding="utf-8"))
            return data.get("last_run_date")
    except Exception as e:
        logger.warning(f"Could not read last_run.json: {e}")
    return None


def save_last_run_date(date_str: str):
    """Save the current run date to tracking file."""
    try:
        data = {
            "last_run_date": date_str,
            "last_run_timestamp": get_ist_now().isoformat(),
        }
        LAST_RUN_FILE.write_text(
            json.dumps(data, indent=2), encoding="utf-8"
        )
        logger.info(f"✅ Saved last run date: {date_str}")
    except Exception as e:
        logger.error(f"Could not save last_run.json: {e}")


def should_run() -> tuple[bool, str]:
    """
    Decide whether to run the report.

    Returns:
        (should_run: bool, reason: str)
    """
    now_ist = get_ist_now()
    today_str = now_ist.strftime("%Y-%m-%d")
    last_run = get_last_run_date()

    # Already sent today → skip
    if last_run == today_str:
        return False, f"Report already sent today ({today_str}). Skipping."

    # Check if we are past the scheduled time today
    scheduled_time_today = now_ist.replace(
        hour=SCHEDULED_HOUR, minute=SCHEDULED_MINUTE, second=0, microsecond=0
    )

    if now_ist >= scheduled_time_today:
        # It's past 2:00 PM IST and report not sent yet → RUN
        if last_run is None:
            return True, "First run ever. Sending report now."
        return True, (
            f"Scheduled time passed (2:00 PM IST). "
            f"Last run: {last_run}, Today: {today_str}. "
            f"Sending report now (catch-up)."
        )
    else:
        # Before 2:00 PM IST → too early
        return False, (
            f"Too early. Current IST: {now_ist.strftime('%H:%M')}. "
            f"Scheduled at {SCHEDULED_HOUR:02d}:{SCHEDULED_MINUTE:02d} IST."
        )


def run_report():
    """Execute the YouTube analysis and send the email report."""
    # Import here to avoid loading everything on skip
    from main import main as run_main

    logger.info("─" * 60)
    logger.info("🚀 Running YouTube AI Niche Analyzer...")
    logger.info(f"   IST Time: {get_ist_now().strftime('%Y-%m-%d %H:%M:%S')}")
    logger.info("─" * 60)

    try:
        result = run_main()
        if result is None:
            logger.error("❌ Analysis returned no results or fatal error.")
            return False

        # result is now {"results": ..., "email_sent": True/False}
        email_sent = result.get("email_sent", False)
        if email_sent:
            save_last_run_date(get_ist_now().strftime("%Y-%m-%d"))
            logger.info("✅ Report sent successfully!")
            return True
        else:
            # Do NOT save last_run_date — so next trigger will retry
            logger.error("❌ Analysis completed but email failed. Will retry on next trigger.")
            return False
    except Exception as e:
        logger.error(f"❌ FATAL ERROR during report: {e}")
        logger.error(traceback.format_exc())
        return False


def main():
    logger.info("=" * 60)
    logger.info("⏰ YouTube Analyzer Scheduler Check")
    logger.info(f"   IST Time: {get_ist_now().strftime('%Y-%m-%d %H:%M:%S %Z')}")
    logger.info(f"   Local Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    logger.info("=" * 60)

    # --force flag to skip schedule check (manual trigger)
    force = "--force" in sys.argv
    if force:
        logger.info("🔧 FORCE MODE — Skipping schedule check.")
        run_report()
        return

    should, reason = should_run()
    logger.info(f"   Decision: {'RUN' if should else 'SKIP'}")
    logger.info(f"   Reason: {reason}")

    if should:
        run_report()
    else:
        logger.info("⏭ Skipping this trigger cycle.")


if __name__ == "__main__":
    main()
