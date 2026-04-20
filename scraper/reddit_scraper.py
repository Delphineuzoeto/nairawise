"""
NairaWise Reddit scraper — pull scam-related posts from Nigerian subreddits.

Uses Reddit's public .json endpoint (no PRAW, no auth required).
Target output: ~300-500 search-filtered posts saved as JSONL for downstream
filtering and labeling into NairaWise's evaluation set.
"""

import json
import time
from pathlib import Path

import requests

# Reddit requires a custom User-Agent or returns 429/403.
HEADERS = {
    "User-Agent": "linux:nairawise-scraper:0.1 (by /u/nairawise_builder)"
}

SUBREDDITS = ["Nigeria", "nigerianfraud"]

# Focused list — one keyword per scam pattern.
# Kept tight so dedup doesn't eat most of our returns.
KEYWORDS = [
    # General
    "scam", "419", "kidnap", "BVN",
    # Job scams
    "fake job", "slot fee", "recruitment scam",
    # Real estate
    "fake agent", "rent scam", "agent fee",
    # Investment
    "ponzi", "MMM", "forex scam", "money doubler",
    # Phishing / bank
    "OTP", "phishing", "account suspended",
]

OUTPUT_PATH = Path(__file__).parent.parent / "evals" / "raw_reddit.jsonl"
REQUEST_DELAY_SECONDS = 1.5  # polite to Reddit's servers


def search_subreddit(subreddit: str, keyword: str, limit: int = 100) -> list[dict]:
    """
    Search a single subreddit for a single keyword.

    Returns empty list on error so the main loop can continue through
    all keyword/subreddit combinations without crashing.
    """
    url = f"https://www.reddit.com/r/{subreddit}/search.json"
    params = {
        "q": keyword,
        "restrict_sr": 1,
        "sort": "relevance",
        "limit": limit,
    }

    try:
        response = requests.get(url, headers=HEADERS, params=params, timeout=30)
        response.raise_for_status()
    except requests.RequestException as e:
        print(f"  ! error fetching r/{subreddit} for '{keyword}': {e}")
        return []

    data = response.json()
    children = data.get("data", {}).get("children", [])

    posts = []
    for child in children:
        post = child.get("data", {})
        posts.append({
            "id": post.get("id"),
            "subreddit": post.get("subreddit"),
            "title": post.get("title"),
            "selftext": post.get("selftext", ""),
            "score": post.get("score", 0),
            "num_comments": post.get("num_comments", 0),
            "created_utc": post.get("created_utc"),
            "author": post.get("author"),
            "permalink": post.get("permalink"),
            "url": post.get("url"),
            "matched_keywords": [keyword],  # list so we can merge on dedup
        })
    return posts


def run_scrape() -> dict[str, dict]:
    """
    Loop over every (subreddit, keyword) combination and collect posts.

    Returns a dict keyed by post ID for automatic deduplication.
    If the same post appears under multiple keywords, we merge the
    matched_keywords list rather than overwriting.
    """
    all_posts: dict[str, dict] = {}
    total_requests = len(SUBREDDITS) * len(KEYWORDS)
    request_num = 0

    for subreddit in SUBREDDITS:
        for keyword in KEYWORDS:
            request_num += 1
            print(f"[{request_num}/{total_requests}] r/{subreddit} ← '{keyword}'", end=" ")

            posts = search_subreddit(subreddit, keyword, limit=100)
            new_count = 0
            dup_count = 0

            for post in posts:
                post_id = post["id"]
                if post_id in all_posts:
                    # already seen under a different keyword — merge keywords
                    all_posts[post_id]["matched_keywords"].append(keyword)
                    dup_count += 1
                else:
                    all_posts[post_id] = post
                    new_count += 1

            print(f"→ {len(posts)} fetched, {new_count} new, {dup_count} dup")
            time.sleep(REQUEST_DELAY_SECONDS)

    return all_posts


def save_to_jsonl(posts: dict[str, dict], path: Path) -> None:
    """Save posts as JSONL — one JSON object per line, appendable format."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        for post in posts.values():
            f.write(json.dumps(post, ensure_ascii=False) + "\n")


def main() -> None:
    print(f"Scraping {len(SUBREDDITS)} subreddits x {len(KEYWORDS)} keywords")
    print(f"Output: {OUTPUT_PATH}\n")

    posts = run_scrape()

    print(f"\nTotal unique posts: {len(posts)}")
    save_to_jsonl(posts, OUTPUT_PATH)
    print(f"Saved to {OUTPUT_PATH}")

    # Quick stats
    subreddit_counts: dict[str, int] = {}
    for post in posts.values():
        sub = post["subreddit"]
        subreddit_counts[sub] = subreddit_counts.get(sub, 0) + 1
    print("\nPer-subreddit counts:")
    for sub, count in subreddit_counts.items():
        print(f"  r/{sub}: {count} posts")


if __name__ == "__main__":
    main()