"""
YouTube Competitor Analyzer — Premium Email Report
Sends a dark-themed HTML email matching the VIRAL/TRENDING/RISING design.
"""
import smtplib
import time
import logging
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime
from config import EMAIL_ADDRESS, EMAIL_PASSWORD, RECIPIENT_EMAIL, SMTP_SERVER, SMTP_PORT

logger = logging.getLogger(__name__)

MAX_RETRIES = 3
RETRY_DELAY = 5  # seconds


def _send_email(subject: str, html_body: str) -> bool:
    """Low-level email sender with retry logic."""
    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = EMAIL_ADDRESS
    msg["To"] = RECIPIENT_EMAIL
    msg.attach(MIMEText(html_body, "html"))

    for attempt in range(1, MAX_RETRIES + 1):
        try:
            logger.info(f"▸ Sending email (attempt {attempt}/{MAX_RETRIES})...")
            with smtplib.SMTP(SMTP_SERVER, SMTP_PORT, timeout=30) as server:
                server.starttls()
                server.login(EMAIL_ADDRESS, EMAIL_PASSWORD)
                server.sendmail(EMAIL_ADDRESS, RECIPIENT_EMAIL, msg.as_string())
            logger.info("  ✓ Email sent successfully!")
            return True
        except smtplib.SMTPAuthenticationError:
            logger.error("  ✗ SMTP Auth Error: Check Gmail App Password in .env")
            return False  # Don't retry auth errors
        except Exception as e:
            logger.error(f"  ✗ Attempt {attempt} failed: {e}")
            if attempt < MAX_RETRIES:
                logger.info(f"  ↻ Retrying in {RETRY_DELAY}s...")
                time.sleep(RETRY_DELAY)
            else:
                logger.error("  ✗ All retry attempts failed!")
                return False
    return False


def send_report(results: dict) -> bool:
    """Send the analysis results as a premium HTML email."""
    if not all([EMAIL_ADDRESS, EMAIL_PASSWORD, RECIPIENT_EMAIL]):
        logger.error("✗ Email credentials not configured. Check .env file.")
        logger.error(f"  EMAIL_ADDRESS: {'set' if EMAIL_ADDRESS else 'MISSING'}")
        logger.error(f"  EMAIL_PASSWORD: {'set' if EMAIL_PASSWORD else 'MISSING'}")
        logger.error(f"  RECIPIENT_EMAIL: {'set' if RECIPIENT_EMAIL else 'MISSING'}")
        return False

    viral = len(results.get("viral", []))
    trending = len(results.get("trending", []))
    rising = len(results.get("rising", []))
    total = viral + trending + rising

    subject = f"🔥 AI Niche Outperformers — {total} Found | {datetime.now().strftime('%b %d, %Y')}"
    html_body = _build_html(results)

    return _send_email(subject, html_body)


def send_error_notification(error_msg: str) -> bool:
    """Send an error notification email when the script crashes."""
    if not all([EMAIL_ADDRESS, EMAIL_PASSWORD, RECIPIENT_EMAIL]):
        return False

    subject = f"⚠️ YouTube Analyzer ERROR — {datetime.now().strftime('%b %d, %H:%M')}"
    html_body = f"""
    <html><body style="margin:0;padding:0;background:#060613;font-family:sans-serif;">
    <div style="max-width:600px;margin:0 auto;padding:30px;">
        <div style="background:#1a0a0a;border:1px solid #ff1744;border-radius:12px;padding:24px;">
            <h2 style="color:#ff1744;margin:0 0 12px;">⚠️ YouTube Analyzer Error</h2>
            <p style="color:#aaa;font-size:14px;">The daily report failed at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
            <div style="background:#0a0a1a;border-radius:8px;padding:16px;margin:16px 0;">
                <code style="color:#ff6b6b;font-size:13px;white-space:pre-wrap;">{error_msg}</code>
            </div>
            <p style="color:#666;font-size:12px;">Check analyzer.log on the server for full details.</p>
        </div>
    </div>
    </body></html>
    """
    return _send_email(subject, html_body)


def _video_card(video: dict, rank: int = 0) -> str:
    """Build a single video card HTML."""
    tier = video.get("tier", "")
    badge_colors = {
        "VIRAL": ("#ff1744", "#ff174422"),
        "TRENDING": ("#ff9100", "#ff910022"),
        "RISING": ("#00e676", "#00e67622"),
    }
    badge_color, badge_bg = badge_colors.get(tier, ("#81d4fa", "#81d4fa22"))
    verified = " ✓" if video.get("channel_verified") else ""
    rank_html = f'<span style="color:{badge_color};font-size:22px;font-weight:900;margin-right:12px;">#{rank}</span>' if rank else ""

    channel_link = video.get("channel_link", "")
    channel_html = f'<a href="{channel_link}" style="color:#aaa;text-decoration:none;">{video["channel_name"]}{verified}</a>' if channel_link else f'{video["channel_name"]}{verified}'

    return f"""
    <div style="background:#0f1126;border-radius:12px;padding:20px;margin-bottom:16px;border-left:4px solid {badge_color};">
        <div style="display:flex;justify-content:space-between;align-items:flex-start;margin-bottom:8px;">
            <div style="flex:1;">
                <div style="font-size:16px;font-weight:700;color:#e8e8e8;line-height:1.4;margin-bottom:6px;">
                    {rank_html}{video['title']}
                </div>
                <div style="color:#888;font-size:13px;">{channel_html}</div>
            </div>
            <span style="background:{badge_bg};color:{badge_color};padding:4px 14px;border-radius:6px;font-size:12px;font-weight:800;white-space:nowrap;margin-left:12px;">
                {tier}
            </span>
        </div>
        <div style="background:#0a0a1a;border-radius:8px;padding:12px 16px;margin:12px 0;">
            <div style="font-size:11px;color:#888;text-transform:uppercase;letter-spacing:1px;margin-bottom:6px;">🔗 VIDEO LINK</div>
            <a href="{video['url']}" style="color:#64b5f6;font-size:13px;text-decoration:none;word-break:break-all;">{video['url']}</a>
        </div>
        <div style="display:flex;gap:16px;flex-wrap:wrap;align-items:center;margin:10px 0;font-size:13px;color:#aaa;">
            <span>👁 <span style="color:#4fc3f7;font-weight:700;">{video['views_display']} views</span></span>
            <span>📅 {video['published']}</span>
            <span>⏱ {video.get('length', '')}</span>
            <span>🔍 "{video.get('keyword', '')}"</span>
        </div>
        <div style="margin-top:14px;">
            <a href="{video['url']}" style="display:inline-block;background:{badge_color};color:#000;padding:8px 20px;border-radius:8px;text-decoration:none;font-size:13px;font-weight:700;">
                ▶ Watch Video →
            </a>
        </div>
    </div>
    """


def _build_html(results: dict) -> str:
    """Build the full premium dark-themed HTML email."""
    date_display = results.get("date_display", datetime.now().strftime("%A, %d %B %Y"))
    keywords_searched = results.get("keywords_searched", 0)
    total_found = results.get("total_videos_found", 0)
    viral = results.get("viral", [])
    trending = results.get("trending", [])
    rising = results.get("rising", [])
    top_5 = results.get("top_5", [])
    topics = results.get("trending_topics", [])
    keywords = results.get("keywords_mentioned", [])

    # ─── Stats cards ───
    stats_html = f"""
    <table width="100%" cellpadding="0" cellspacing="0" style="margin-bottom:24px;">
        <tr>
            <td width="25%" style="padding:6px;">
                <div style="background:#0f1126;border-radius:12px;padding:20px;text-align:center;border-top:3px solid #ff1744;">
                    <div style="font-size:28px;font-weight:900;color:#ff1744;">{len(viral)}</div>
                    <div style="font-size:11px;color:#888;margin-top:4px;text-transform:uppercase;letter-spacing:1px;">🚀 VIRAL</div>
                </div>
            </td>
            <td width="25%" style="padding:6px;">
                <div style="background:#0f1126;border-radius:12px;padding:20px;text-align:center;border-top:3px solid #ff9100;">
                    <div style="font-size:28px;font-weight:900;color:#ff9100;">{len(trending)}</div>
                    <div style="font-size:11px;color:#888;margin-top:4px;text-transform:uppercase;letter-spacing:1px;">🔥 TRENDING</div>
                </div>
            </td>
            <td width="25%" style="padding:6px;">
                <div style="background:#0f1126;border-radius:12px;padding:20px;text-align:center;border-top:3px solid #00e676;">
                    <div style="font-size:28px;font-weight:900;color:#00e676;">{len(rising)}</div>
                    <div style="font-size:11px;color:#888;margin-top:4px;text-transform:uppercase;letter-spacing:1px;">📈 RISING</div>
                </div>
            </td>
            <td width="25%" style="padding:6px;">
                <div style="background:#0f1126;border-radius:12px;padding:20px;text-align:center;border-top:3px solid #ffd54f;">
                    <div style="font-size:28px;font-weight:900;color:#ffd54f;">{keywords_searched}</div>
                    <div style="font-size:11px;color:#888;margin-top:4px;text-transform:uppercase;letter-spacing:1px;">🔑 KEYWORDS</div>
                </div>
            </td>
        </tr>
    </table>
    """

    # ─── Trending Topics ───
    topics_pills = ""
    for t in topics:
        topics_pills += f'<span style="display:inline-block;background:#1a1a2e;color:#ff9100;padding:6px 14px;border-radius:20px;font-size:12px;font-weight:600;margin:4px;">🔥 {t}</span>'

    topics_html = f"""
    <div style="background:#0f1126;border-radius:12px;padding:20px;margin-bottom:16px;border-left:4px solid #ff9100;">
        <div style="font-size:16px;font-weight:800;color:#ff9100;margin-bottom:4px;">🔥 TRENDING TOPICS</div>
        <div style="font-size:12px;color:#666;margin-bottom:12px;">Hot topics from outperforming video titles</div>
        <div>{topics_pills}</div>
    </div>
    """ if topics else ""

    # ─── Keywords ───
    keywords_pills = ""
    for k in keywords:
        keywords_pills += f'<span style="display:inline-block;background:#1a1a2e;color:#ffd54f;padding:6px 14px;border-radius:20px;font-size:12px;font-weight:600;margin:4px;">🔑 {k}</span>'

    keywords_html = f"""
    <div style="background:#0f1126;border-radius:12px;padding:20px;margin-bottom:24px;border-left:4px solid #ffd54f;">
        <div style="font-size:16px;font-weight:800;color:#ffd54f;margin-bottom:4px;">🔑 KEYWORDS</div>
        <div style="font-size:12px;color:#666;margin-bottom:12px;">Most mentioned words in outperforming titles</div>
        <div>{keywords_pills}</div>
    </div>
    """ if keywords else ""

    # ─── Viral Videos ───
    viral_cards = "".join(_video_card(v) for v in viral)
    viral_html = f"""
    <div style="background:#0a0a1a;border-radius:16px;padding:24px;margin-bottom:24px;border:1px solid #ff174433;">
        <div style="font-size:18px;font-weight:800;color:#ff1744;margin-bottom:4px;">🚀 VIRAL VIDEOS</div>
        <div style="font-size:12px;color:#666;margin-bottom:20px;">These videos are exploding! Consider making similar content.</div>
        {viral_cards}
    </div>
    """ if viral else ""

    # ─── Trending Videos ───
    trending_cards = "".join(_video_card(v) for v in trending)
    trending_html = f"""
    <div style="background:#0a0a1a;border-radius:16px;padding:24px;margin-bottom:24px;border:1px solid #ff910033;">
        <div style="font-size:18px;font-weight:800;color:#ff9100;margin-bottom:4px;">🔥 TRENDING VIDEOS</div>
        <div style="font-size:12px;color:#666;margin-bottom:20px;">Videos heating up fast — watch these topics closely.</div>
        {trending_cards}
    </div>
    """ if trending else ""

    # ─── Top 5 ───
    top5_cards = "".join(_video_card(v, rank=v.get("rank", i+1)) for i, v in enumerate(top_5))
    top5_html = f"""
    <div style="background:#0a0a1a;border-radius:16px;padding:24px;margin-bottom:24px;border:1px solid #ffd54f33;">
        <div style="font-size:18px;font-weight:800;color:#ffd54f;margin-bottom:4px;">⭐ TOP 5 TRENDING VIDEOS</div>
        <div style="font-size:12px;color:#666;margin-bottom:20px;">Highest viewed AI videos found today</div>
        {top5_cards}
    </div>
    """ if top_5 else ""

    # ─── Rising Videos ───
    rising_cards = "".join(_video_card(v) for v in rising)
    rising_html = f"""
    <div style="background:#0a0a1a;border-radius:16px;padding:24px;margin-bottom:24px;border:1px solid #00e67633;">
        <div style="font-size:18px;font-weight:800;color:#00e676;margin-bottom:4px;">📈 RISING VIDEOS</div>
        <div style="font-size:12px;color:#666;margin-bottom:20px;">Videos gaining momentum — potential opportunities.</div>
        {rising_cards}
    </div>
    """ if rising else ""

    # ─── No results fallback ───
    no_results = ""
    if not viral and not trending and not rising:
        no_results = """
        <div style="text-align:center;padding:50px 20px;">
            <div style="font-size:48px;margin-bottom:16px;">📊</div>
            <div style="font-size:18px;color:#aaa;">No outperforming videos detected today</div>
            <div style="font-size:14px;color:#555;margin-top:8px;">All AI niche videos are performing at or below the average.</div>
        </div>
        """

    # ─── Full email ───
    html = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="utf-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
    </head>
    <body style="margin:0;padding:0;background-color:#060613;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;">
        <div style="max-width:680px;margin:0 auto;padding:20px;">

            <!-- Header -->
            <div style="background:linear-gradient(135deg,#1a0a3e 0%,#2d1b69 50%,#1a237e 100%);border-radius:16px;padding:36px 24px;margin-bottom:24px;text-align:center;">
                <div style="font-size:32px;font-weight:900;color:#ffffff;margin-bottom:8px;">
                    🔥 AI Niche Outperformers
                </div>
                <div style="font-size:14px;color:#b0b0cc;margin-bottom:6px;">{date_display}</div>
                <div style="font-size:13px;color:#8888aa;">Searched {keywords_searched} keywords • Found {total_found} videos</div>
            </div>

            <!-- Stats -->
            {stats_html}

            <!-- Trending Topics & Keywords -->
            {topics_html}
            {keywords_html}

            <!-- Viral Videos -->
            {viral_html}

            <!-- Trending Videos -->
            {trending_html}

            <!-- Top 5 -->
            {top5_html}

            <!-- Rising Videos -->
            {rising_html}

            <!-- No results fallback -->
            {no_results}

            <!-- Footer -->
            <div style="text-align:center;padding:24px;color:#444;font-size:12px;border-top:1px solid #1a1a2e;margin-top:16px;">
                YouTube AI Niche Analyzer • Automated Daily Report<br>
                <span style="color:#333;">Powered by ScrapingDog API</span>
            </div>
        </div>
    </body>
    </html>
    """
    return html
