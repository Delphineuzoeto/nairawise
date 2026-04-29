"""
Filter raw_reddit.jsonl into posts likely to contain actual scam content.

Scores each post on three dimensions:
- Keyword density: how many of our search keywords appear in title + selftext
- Length: selftext length (narratives have scam content, link posts don't)
- Score penalty: viral posts (>150 points) are usually news/meta, not victim stories

Output: filtered.jsonl, ranked by composite score, plus a distribution summary
so we can see what threshold makes sense before committing to a sample set.
"""

import json
from pathlib import Path

SCRAPER_DIR = Path(__file__).parent
EVALS_DIR = SCRAPER_DIR.parent / "evals"
RAW_PATH = EVALS_DIR / "raw_reddit.jsonl"
FILTERED_PATH = EVALS_DIR / "filtered.jsonl"

# Keywords to count occurrences of. Same list the scraper used, plus a few
# general scam-narrative markers that show up in victim stories.
CONTENT_KEYWORDS = [
    "scam", "scammer", "fraud", "419", "yahoo", "kidnap", "BVN", "OTP",
    "fake", "ponzi", "MMM", "forex", "ponzi", "phishing",
    "naira", "transfer", "paid", "sent money", "bank account",
    "agent", "slot", "interview", "recruitment",
]


def load_posts(path: Path) -> list[dict]:
    """Load all posts from a JSONL file."""
    posts = []
    with path.open(encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                posts.append(json.loads(line))
    return posts


def score_post(post: dict) -> dict:
    """
    Assign a composite score to a post. Higher = more likely to contain
    actual scam content worth extracting.
    """
    title = (post.get("title") or "").lower()
    selftext = (post.get("selftext") or "").lower()
    full_text = f"{title} {selftext}"

    # 1. Content keyword count — how many scam-narrative words appear
    keyword_hits = sum(1 for kw in CONTENT_KEYWORDS if kw.lower() in full_text)

    # 2. Length score — selftext length, capped at 2000 chars
    selftext_len = len(post.get("selftext") or "")
    length_score = min(selftext_len, 2000) / 2000.0  # 0.0 to 1.0

    # 3. Score penalty — viral posts (usually news/meta) get penalized
    reddit_score = post.get("score", 0)
    if reddit_score > 300:
        viral_penalty = 0.3
    elif reddit_score > 150:
        viral_penalty = 0.6
    else:
        viral_penalty = 1.0  # no penalty

    # 4. Multi-keyword match bonus — posts that hit multiple search keywords
    matched_keywords = post.get("matched_keywords", [])
    multi_match_bonus = min(len(matched_keywords), 5) / 5.0  # 0.0 to 1.0

    composite = (
        keyword_hits * 1.0         # 0 to ~20
        + length_score * 5.0       # 0 to 5
        + multi_match_bonus * 3.0  # 0 to 3
    ) * viral_penalty

    return {
        **post,
        "composite_score": round(composite, 2),
        "_score": round(composite, 2),
        "_keyword_hits": keyword_hits,
        "_selftext_len": selftext_len,
        "_match_count": len(matched_keywords),
    }


def main() -> None:
    posts = load_posts(RAW_PATH)
    print(f"Loaded {len(posts)} posts from {RAW_PATH.name}")

    # Score every post
    scored = [score_post(p) for p in posts]
    scored.sort(key=lambda p: p["_score"], reverse=True)

    # Distribution — how many posts fall into each score bucket
    buckets = {"0-5": 0, "5-10": 0, "10-15": 0, "15-20": 0, "20+": 0}
    for p in scored:
        s = p["_score"]
        if s < 5: buckets["0-5"] += 1
        elif s < 10: buckets["5-10"] += 1
        elif s < 15: buckets["10-15"] += 1
        elif s < 20: buckets["15-20"] += 1
        else: buckets["20+"] += 1

    print("\nScore distribution:")
    for bucket, count in buckets.items():
        print(f"  {bucket}: {count} posts")

    # Preview top 10
    print("\nTop 10 by composite score:")
    for p in scored[:10]:
        title = (p.get("title") or "")[:70]
        print(
            f"  [{p['_score']:>5}] "
            f"kw={p['_keyword_hits']:>2} "
            f"len={p['_selftext_len']:>4} "
            f"match={p['_match_count']} "
            f"reddit_score={p['score']:>4}  "
            f"{title}"
        )

    # Save all scored posts (ranked), we'll pick threshold after seeing distribution
    with FILTERED_PATH.open("w", encoding="utf-8") as f:
        for p in scored:
            f.write(json.dumps(p, ensure_ascii=False) + "\n")
    print(f"\nSaved ranked posts to {FILTERED_PATH.name}")


if __name__ == "__main__":
    main()
