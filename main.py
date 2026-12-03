"""
YouTube AI Niche Analyzer — Main Entry Point

Usage:
    python main.py              Run analysis and send email report
    python main.py --dry-run    Run analysis only (no email)
"""
import sys
import os

# Fix Windows console encoding — force UTF-8 so emojis don't crash
if os.name == 'nt':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    sys.stderr.reconfigure(encoding='utf-8', errors='replace')

import logging
import traceback
from pathlib import Path
from datetime import datetime

# ─── Setup logging to file + console ─────────────────────────
_BASE_DIR = Path(__file__).resolve().parent
_LOG_FILE = _BASE_DIR / "analyzer.log"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler(_LOG_FILE, encoding="utf-8"),
        logging.StreamHandler(),
    ],
)
logger = logging.getLogger(__name__)

from config import SEARCH_KEYWORDS
from youtube_analyzer import analyze_keywords
from email_sender import send_report


def main():
    logger.info("=" * 60)
    logger.info("Starting YouTube AI Niche Analyzer")
    logger.info(f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    logger.info("=" * 60)

    dry_run = "--dry-run" in sys.argv

    if dry_run:
        logger.info("🔍 DRY RUN MODE — No email will be sent.")

    try:
        # Run keyword-based analysis
        results = analyze_keywords(SEARCH_KEYWORDS)

        if not results:
            logger.error("❌ Analysis returned no results!")
            return None

        # Send email report (unless dry-run)
        if not dry_run:
            email_sent = send_report(results)
            if email_sent:
                logger.info("✅ Workflow complete — report sent!")
            else:
                logger.error("❌ Workflow complete — email failed. Check credentials.")
            return {"results": results, "email_sent": email_sent}
        else:
            logger.info("✅ Dry run complete — analysis finished, no email sent.")
            return {"results": results, "email_sent": True}  # Dry run counts as success

    except Exception as e:
        logger.error(f"❌ FATAL ERROR: {e}")
        logger.error(traceback.format_exc())

        # Try to send an error notification email
        try:
            from email_sender import send_error_notification
            send_error_notification(str(e))
        except Exception:
            pass

        return None


if __name__ == "__main__":
    main()
