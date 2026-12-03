# Youtube analyzer Automation Niece

An automated Python workflow that scans YouTube for trending videos in the AI & automation niche using the **YouTube Data API v3**, identifies outperforming videos against the 24-hour niche average, categorizes them into **VIRAL**, **TRENDING**, and **RISING** tiers, and delivers a dark-themed HTML email report daily.

---

## Table of Contents

1. [How It Works](#how-it-works)
2. [Outperformer Tiers](#outperformer-tiers)
3. [Project Structure](#project-structure)
4. [Prerequisites](#prerequisites)
5. [Installation & Setup](#installation--setup)
6. [Usage](#usage)
7. [Automated Scheduling](#automated-scheduling)
8. [Customization](#customization)
9. [Troubleshooting & Logs](#troubleshooting--logs)

---

## How It Works

```text
1. Search Keywords  ──▶ Queries YouTube Data API v3 for 15 AI/automation keywords (last 24h)
2. Deduplicate      ──▶ Removes duplicate video IDs across keyword searches
3. Fetch Stats      ──▶ Batch-fetches view counts, likes, comments, and durations
4. Score & Tier     ──▶ Computes the average view count and ranks outperformers
5. Email Report     ──▶ Sends a formatted dark-themed HTML report via Gmail SMTP
```

---

## Outperformer Tiers

Every video published within the lookback window (default: **24 hours**) is compared against the average view count of all unique videos found in that run:

| Tier | Threshold | Meaning |
| :--- | :--- | :--- |
| 🚀 **VIRAL** | `>= 3.0x` average views | Breakout videos gaining massive traction |
| 🔥 **TRENDING** | `>= 2.0x` average views | Strong outperformers above 2x the niche average |
| 📈 **RISING** | `>= 1.5x` average views | Early momentum videos worth watching |

---

## Project Structure

| File | Purpose |
| :--- | :--- |
| `main.py` | Entry point — runs the keyword analysis and triggers the email report (`--dry-run` supported). |
| `youtube_analyzer.py` | YouTube Data API v3 client, batch statistics fetcher, and VIRAL/TRENDING/RISING classifier. |
| `email_sender.py` | Builds and sends the dark-themed HTML email report (with retry logic and error notifications). |
| `config.py` | Loads `.env` credentials and defines `LOOKBACK_HOURS` and `SEARCH_KEYWORDS`. |
| `scheduler.py` | Smart daily scheduler (2:00 PM IST) with catch-up support and once-per-day deduplication via `last_run.json`. |
| `SETUP_CLICK_ME.bat` | Windows one-click setup script to install dependencies and register the Windows Scheduled Task. |
| `setup_windows_task.ps1` | PowerShell script that creates the Windows Task Scheduler job. |
| `setup_cron.sh` | Shell script to configure a daily cron job on Linux/macOS servers. |
| `requirements.txt` | Python dependencies (`requests`, `python-dotenv`). |
| `.env.example` | Template for required API keys and Gmail SMTP credentials. |

---

## Prerequisites

- **Python 3.10+** installed and accessible via `python` or `py`
- **YouTube Data API v3 Key** (free from [Google Cloud Console](https://console.cloud.google.com/) → *APIs & Services → Credentials*)
- **Gmail Account with 2-Step Verification** and a **Gmail App Password** (*Google Account → Security → 2-Step Verification → App Passwords*)

---

## Installation & Setup

### 1. Clone the repository

```bash
git clone https://github.com/Hrithik840/Youtube-analyzer-Automation-Niece.git
cd Youtube-analyzer-Automation-Niece
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```
*(On Windows, if `python` is not on PATH, use `py -m pip install -r requirements.txt`.)*

### 3. Configure environment variables

Copy `.env.example` to `.env` and fill in your credentials:

```bash
cp .env.example .env
```

Edit `.env`:

```env
YOUTUBE_API_KEY=your_youtube_api_key_here
EMAIL_ADDRESS=your_email@gmail.com
EMAIL_PASSWORD=your_gmail_app_password_here
RECIPIENT_EMAIL=your_email@gmail.com
```

> **Note:** `.env` is gitignored so your API keys and email credentials stay private on your machine.

---

## Usage

### Dry Run (Analysis Only — No Email Sent)

Test that your YouTube API key works and preview the results in the terminal:

```bash
python main.py --dry-run
```
*(Windows `py` launcher: `py main.py --dry-run`)*

### Full Run (Analysis + Email Report)

Run the full scan and send the HTML report to `RECIPIENT_EMAIL`:

```bash
python main.py
```
*(Windows `py` launcher: `py main.py`)*

### Force Scheduler Run

Trigger the scheduler immediately regardless of the time of day or `last_run.json`:

```bash
python scheduler.py --force
```

---

## Automated Scheduling

### Windows (One-Click Setup)

Double-click **`SETUP_CLICK_ME.bat`** (requests Administrator privileges to register a Windows Scheduled Task).

How `scheduler.py` works on Windows:
- Targets **2:00 PM IST** every day.
- **Catch-up mode:** If your PC was turned off at 2:00 PM, it sends the report the next time the PC turns on.
- **No duplicates:** Tracks the last successful run date in `last_run.json` so it never sends more than once per day. If email delivery fails, it does not mark the day as sent and retries on the next trigger.

### Linux / macOS Server (Cron)

```bash
chmod +x setup_cron.sh
./setup_cron.sh
```

---

## Customization

### Change Keywords or Lookback Window

Edit `config.py`:

```python
LOOKBACK_HOURS = 24  # Change to 48 for a 2-day window, etc.

SEARCH_KEYWORDS = [
    "AI tools 2026",
    "AI automation tutorial",
    # Add or remove niche keywords here
]
```

### Change Scheduled Time

Edit `scheduler.py`:

```python
SCHEDULED_HOUR = 14    # 24-hour format (14 = 2:00 PM)
SCHEDULED_MINUTE = 0
```

---

## Troubleshooting & Logs

- **`analyzer.log`** — Detailed log of keyword searches, API responses, and email delivery attempts.
- **`scheduler.log`** — Log of Windows Task Scheduler / `scheduler.py` check decisions (`RUN` vs `SKIP`).
- **`last_run.json`** — Stores the date of the last successful email report. Delete this file if you want the scheduler to re-run today without `--force`.
- **SMTP Auth Error** — Ensure you are using a 16-character **Gmail App Password**, not your regular Gmail password.
- **YouTube Quota Exceeded** — YouTube Data API v3 has a free daily quota (10,000 units/day). Each keyword search uses 100 units, so 15 keywords use ~1,500 units per run.
