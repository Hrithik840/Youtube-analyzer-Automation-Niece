"""
YouTube Competitor Analyzer — Keyword-Based Search Engine
Uses YouTube Data API v3 (free) to find trending AI videos,
categorizes them into VIRAL / TRENDING / RISING tiers.
"""
import requests
import re
import sys
import os
import time
import logging
from collections import Counter
from datetime import datetime, timezone, timedelta
from config import YOUTUBE_API_KEY, LOOKBACK_HOURS

logger = logging.getLogger(__name__)

YOUTUBE_SEARCH_URL = "https://www.googleapis.com/youtube/v3/search"
YOUTUBE_VIDEOS_URL = "https://www.googleapis.com/youtube/v3/videos"
MAX_API_RETRIES = 3
API_RETRY_DELAY = 5


def _api_request(url: str, params: dict) -> dict:
    """Make an API request with retry logic."""
    for attempt in range(1, MAX_API_RETRIES + 1):
        try:
            resp = requests.get(url, params=params, timeout=60)
            if resp.status_code == 403:
                error_data = resp.json()
                reason = error_data.get("error", {}).get("errors", [{}])[0].get("reason", "")
                if reason == "quotaExceeded":
                    logger.error("  ✗ YouTube API daily quota exceeded!")
                    return {}
                logger.error(f"  ✗ API forbidden: {reason}")
                return {}
            resp.raise_for_status()
            return resp.json()
        except requests.exceptions.Timeout:
            logger.warning(f"  ⏱ Timeout (attempt {attempt}/{MAX_API_RETRIES})")
            if attempt < MAX_API_RETRIES:
                time.sleep(API_RETRY_DELAY)
        except requests.exceptions.ConnectionError:
            logger.warning(f"  🌐 Connection error (attempt {attempt}/{MAX_API_RETRIES})")
            if attempt < MAX_API_RETRIES:
                time.sleep(API_RETRY_DELAY)
        except Exception as e:
            logger.error(f"  ✗ API error: {e}")
            return {}
    logger.error(f"  ✗ All {MAX_API_RETRIES} attempts failed")
    return {}


def search_youtube(query: str, published_after: str) -> list:
    """Search YouTube using the official YouTube Data API v3."""
    params = {
        "key": YOUTUBE_API_KEY,
        "q": query,
        "part": "snippet",
        "type": "video",
        "order": "viewCount",
        "publishedAfter": published_after,
        "maxResults": 15,
        "relevanceLanguage": "en",
    }
    data = _api_request(YOUTUBE_SEARCH_URL, params)
    items = data.get("items") or []
    logger.info(f"  ✓ Got {len(items)} results")
    return items


def get_video_stats(video_ids: list) -> dict:
    """Get view counts and durations for a batch of video IDs."""
    if not video_ids:
        return {}
    stats = {}
    for i in range(0, len(video_ids), 50):
        batch = video_ids[i:i+50]
        params = {
            "key": YOUTUBE_API_KEY,
            "id": ",".join(batch),
            "part": "statistics,contentDetails",
        }
        data = _api_request(YOUTUBE_VIDEOS_URL, params)
        for item in data.get("items", []):
            vid_id = item["id"]
            s = item.get("statistics", {})
            c = item.get("contentDetails", {})
            stats[vid_id] = {
                "views": int(s.get("viewCount", 0)),
                "likes": int(s.get("likeCount", 0)),
                "comments": int(s.get("commentCount", 0)),
                "duration": _parse_duration(c.get("duration", "")),
            }
    return stats


def _parse_duration(iso_duration: str) -> str:
    """Parse ISO 8601 duration: 'PT1H2M33S' → '1:02:33'"""
    if not iso_duration:
        return ""
    match = re.match(r'PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?', iso_duration)
    if not match:
        return ""
    h, m, s = int(match.group(1) or 0), int(match.group(2) or 0), int(match.group(3) or 0)
    if h > 0:
        return f"{h}:{m:02d}:{s:02d}"
    return f"{m}:{s:02d}"


def _format_views(views: int) -> str:
    """Format views for display: 97000 → '97.0K'"""
    if views >= 1_000_000:
        return f"{views/1_000_000:.1f}M"
    elif views >= 1_000:
        return f"{views/1_000:.1f}K"
    return str(views)


def _time_ago(published_str: str) -> str:
    """Convert ISO timestamp to '3 hours ago' style string."""
    try:
        published = datetime.fromisoformat(published_str.replace("Z", "+00:00"))
        diff = datetime.now(timezone.utc) - published
        hours = int(diff.total_seconds() / 3600)
        if hours < 1:
            return f"{int(diff.total_seconds() / 60)} minutes ago"
        elif hours < 24:
            return f"{hours} hours ago"
        else:
            days = hours // 24
            return f"{days} day{'s' if days > 1 else ''} ago"
    except Exception:
        return published_str


def _extract_trending_topics(videos: list) -> list:
    """Extract trending bigrams from video titles."""
    stop_words = {
        "the", "a", "an", "in", "on", "at", "to", "for", "of", "and",
        "is", "it", "this", "that", "with", "from", "by", "i", "my",
        "you", "your", "how", "what", "why", "just", "new", "has",
        "are", "was", "will", "can", "do", "all", "its", "not", "but",
        "or", "be", "so", "if", "no", "up", "out", "about", "into",
        "than", "them", "these", "those", "then", "here", "there",
        "now", "get", "got", "one", "two", "three", "use", "using",
    }
    bigrams = Counter()
    for v in videos:
        words = re.findall(r'[a-z]+', v["title"].lower())
        words = [w for w in words if w not in stop_words and len(w) > 2]
        for i in range(len(words) - 1):
            bigrams[(words[i], words[i+1])] += 1
    return [f"{a} {b}" for (a, b), _ in bigrams.most_common(8)]


def _extract_keywords(videos: list) -> list:
    """Extract most mentioned keywords from video titles."""
    stop_words = {
        "the", "a", "an", "in", "on", "at", "to", "for", "of", "and",
        "is", "it", "this", "that", "with", "from", "by", "i", "my",
        "you", "your", "how", "what", "why", "just", "new", "has",
        "are", "was", "will", "can", "do", "all", "its", "not", "but",
        "or", "be", "so", "if", "no", "up", "out", "about", "every",
        "into", "than", "them", "these", "those", "then", "here",
        "there", "now", "get", "got", "one", "two", "three",
    }
    words_counter = Counter()
    for v in videos:
        for w in re.findall(r'[a-z]+', v["title"].lower()):
            if w not in stop_words and len(w) > 2:
                words_counter[w] += 1
    return [word for word, _ in words_counter.most_common(15)]


def analyze_keywords(keywords: list) -> dict:
    """Search each keyword, collect recent videos, categorize into tiers."""
    results = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "date_display": datetime.now().strftime("%A, %d %B %Y"),
        "keywords_searched": 0,
        "total_videos_found": 0,
        "viral": [], "trending": [], "rising": [], "top_5": [],
        "trending_topics": [], "keywords_mentioned": [],
        "avg_views": 0,
    }

    print(f"\n{'='*60}")
    print(f"  🔥 AI Niche Outperformer Scanner")
    print(f"  {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"  Searching {len(keywords)} keywords...")
    print(f"{'='*60}\n")

    # Cutoff time for recent videos
    cutoff = datetime.now(timezone.utc) - timedelta(hours=LOOKBACK_HOURS)
    published_after = cutoff.strftime("%Y-%m-%dT%H:%M:%SZ")

    # Step 1: Search all keywords
    all_videos_raw = []
    seen_ids = set()

    for keyword in keywords:
        print(f"▸ Searching: \"{keyword}\"...")
        items = search_youtube(keyword, published_after)
        if not items:
            print(f"  ✗ No results\n")
            continue

        results["keywords_searched"] += 1
        count = 0
        for item in items:
            vid_id = item.get("id", {}).get("videoId", "")
            if not vid_id or vid_id in seen_ids:
                continue
            seen_ids.add(vid_id)
            snippet = item.get("snippet", {})
            all_videos_raw.append({
                "video_id": vid_id,
                "title": snippet.get("title", "Unknown"),
                "url": f"https://www.youtube.com/watch?v={vid_id}",
                "published_at": snippet.get("publishedAt", ""),
                "channel_name": snippet.get("channelTitle", "Unknown"),
                "channel_id": snippet.get("channelId", ""),
                "channel_link": f"https://www.youtube.com/channel/{snippet.get('channelId', '')}",
                "thumbnail": snippet.get("thumbnails", {}).get("high", {}).get("url", ""),
                "keyword": keyword,
            })
            count += 1
        results["total_videos_found"] += count
        print(f"  ▹ {count} new unique videos\n")

    if not all_videos_raw:
        print("⚠ No videos found.\n")
        return results

    # Step 2: Get view counts (batch API — very cheap, 1 unit per 50 videos)
    print(f"▸ Fetching stats for {len(all_videos_raw)} videos...")
    stats = get_video_stats([v["video_id"] for v in all_videos_raw])

    # Step 3: Merge stats
    all_recent = []
    for v in all_videos_raw:
        vs = stats.get(v["video_id"], {})
        views = vs.get("views", 0)
        if views <= 0:
            continue
        v["views"] = views
        v["views_display"] = _format_views(views)
        v["likes"] = vs.get("likes", 0)
        v["comments"] = vs.get("comments", 0)
        v["length"] = vs.get("duration", "")
        v["published"] = _time_ago(v["published_at"])
        v["channel_verified"] = False
        all_recent.append(v)

    if not all_recent:
        print("⚠ No videos with view data found.\n")
        return results

    # Step 4: Categorize
    total_views = sum(v["views"] for v in all_recent)
    avg = total_views / len(all_recent)
    results["avg_views"] = round(avg)
    all_recent.sort(key=lambda x: x["views"], reverse=True)

    for v in all_recent:
        ratio = round(v["views"] / avg, 1) if avg > 0 else 0
        v["ratio"] = ratio
        v["avg_views"] = round(avg)
        if ratio >= 3.0:
            v["tier"] = "VIRAL"
            results["viral"].append(v)
        elif ratio >= 2.0:
            v["tier"] = "TRENDING"
            results["trending"].append(v)
        elif ratio >= 1.5:
            v["tier"] = "RISING"
            results["rising"].append(v)

    results["top_5"] = all_recent[:5]
    for i, v in enumerate(results["top_5"]):
        v["rank"] = i + 1

    outperformers = results["viral"] + results["trending"] + results["rising"]
    if outperformers:
        results["trending_topics"] = _extract_trending_topics(outperformers)
        results["keywords_mentioned"] = _extract_keywords(outperformers)

    # Print summary
    print(f"{'─'*60}")
    print(f"  Total recent videos: {len(all_recent)}")
    print(f"  Average views: {int(avg):,}")
    print(f"  🚀 VIRAL (3x+): {len(results['viral'])}")
    print(f"  🔥 TRENDING (2x+): {len(results['trending'])}")
    print(f"  📈 RISING (1.5x+): {len(results['rising'])}")
    print(f"{'─'*60}\n")

    for tier_name, tier_videos in [("VIRAL", results["viral"]), ("TRENDING", results["trending"]), ("RISING", results["rising"])]:
        if tier_videos:
            print(f"  {tier_name}:")
            for v in tier_videos:
                print(f"    • {v['title'][:55]} | {v['views_display']} views | {v['published']}")
            print()

    print(f"{'='*60}")
    print(f"  Analysis complete!")
    print(f"{'='*60}\n")
    return results
