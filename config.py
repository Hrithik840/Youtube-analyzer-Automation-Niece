"""
YouTube Competitor Analyzer — Configuration
"""
import os
from pathlib import Path
from dotenv import load_dotenv

# ─── Load .env from the same directory as this script ────────
_BASE_DIR = Path(__file__).resolve().parent
load_dotenv(_BASE_DIR / ".env")

# ─── API Keys ───────────────────────────────────────────────
YOUTUBE_API_KEY = os.getenv("YOUTUBE_API_KEY", "")

# ─── Email Settings ─────────────────────────────────────────
EMAIL_ADDRESS = os.getenv("EMAIL_ADDRESS", "")
EMAIL_PASSWORD = os.getenv("EMAIL_PASSWORD", "")  # Gmail App Password
RECIPIENT_EMAIL = os.getenv("RECIPIENT_EMAIL", "")
SMTP_SERVER = "smtp.gmail.com"
SMTP_PORT = 587

# ─── Analysis Settings ──────────────────────────────────────
LOOKBACK_HOURS = 24  # How far back to look for new videos

# ─── AI Niche Search Keywords ───────────────────────────────
SEARCH_KEYWORDS = [
    "AI tools 2026",
    "AI automation tutorial",
    "no code AI",
    "AI agents tutorial",
    "best AI tools",
    "ChatGPT tutorial",
    "AI for business",
    "n8n automation",
    "AI startup ideas",
    "AI passive income",
    "AI workflow automation",
    "make.com automation",
    "AI SaaS tutorial",
    "Claude AI tutorial",
    "AI coding assistant",
]
