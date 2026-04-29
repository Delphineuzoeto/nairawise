"""
label_tool.py — Reddit scam message extraction + labeling for NairaWise

Usage:
    python label_tool.py extract            # Gemma extracts scam messages from narratives
    python label_tool.py extract --limit 50 # only process top 50 filtered posts
    python label_tool.py label              # interactive labeling session

Inputs:
    evals/filtered.jsonl   (scored Reddit posts from Day 1)

Outputs:
    evals/extracted.jsonl  (candidate scam messages + context)
    evals/samples.jsonl    (labeled training/eval set)
"""

import json
import sys
import argparse
from pathlib import Path
from datetime import datetime, timezone
import ollama

EVALS = Path("evals")
FILTERED = EVALS / "filtered.jsonl"
EXTRACTED = EVALS / "extracted.jsonl"
SAMPLES = EVALS / "samples.jsonl"
MODEL = "gemma4:e2b"

# ---------- Extraction ----------

EXTRACT_PROMPT = """You are extracting scam messages from Reddit posts about Nigerian scams.

The post is someone's story about being scammed or nearly scammed. Your job:
find the actual message(s) the scammer sent — the texts, DMs, emails, or call
scripts quoted or paraphrased in the post.

Rules:
- Return ONLY the scammer's words, not the victim's commentary.
- If the post quotes multiple scammer messages, return them joined with " | ".
- If the post describes a scam pattern but contains NO quoted scammer message,
  return exactly: NONE
- Do not invent content. Do not add explanation. Output the message(s) or NONE.

Post:
\"\"\"
{body}
\"\"\"

Extracted scammer message(s):"""


def load_filtered(limit: int | None) -> list[dict]:
    """Load filtered posts, sorted by composite score descending."""
    posts = []
    with FILTERED.open() as f:
        for line in f:
            line = line.strip()
            if line:
                posts.append(json.loads(line))
    # Expecting a 'composite_score' or similar; fall back to 'score'
    def sort_key(p):
        return p.get("composite_score") or p.get("_score") or p.get("score") or 0
    posts.sort(key=sort_key, reverse=True)
    return posts[:limit] if limit else posts


def already_extracted() -> set[str]:
    """Return set of post IDs already in extracted.jsonl (for resume)."""
    if not EXTRACTED.exists():
        return set()
    seen = set()
    with EXTRACTED.open() as f:
        for line in f:
            line = line.strip()
            if line:
                rec = json.loads(line)
                if rec.get("post_id"):
                    seen.add(rec["post_id"])
    return seen


def extract_mode(limit: int | None) -> None:
    if not FILTERED.exists():
        print(f"ERROR: {FILTERED} not found. Run Reddit scraper + scorer first.")
        sys.exit(1)

    posts = load_filtered(limit)
    seen = already_extracted()
    print(f"[extract] {len(posts)} posts to process, {len(seen)} already done")

    processed = 0
    found = 0
    with EXTRACTED.open("a") as out:
        for i, post in enumerate(posts, 1):
            post_id = post.get("id") or post.get("post_id") or post.get("url", "")
            if post_id in seen:
                continue

            body = post.get("selftext") or post.get("body") or ""
            if len(body) < 50:
                continue  # too short to contain a scam message

            prompt = EXTRACT_PROMPT.format(body=body[:4000])  # cap for E2B context

            try:
                resp = ollama.generate(model=MODEL, prompt=prompt)
                extracted = resp["response"].strip()
            except Exception as e:
                print(f"  [{i}] Gemma error: {e}")
                continue

            processed += 1
            if extracted.upper().startswith("NONE"):
                continue

            record = {
                "post_id": post_id,
                "source": "reddit",
                "subreddit": post.get("subreddit"),
                "title": post.get("title"),
                "post_url": post.get("url"),
                "composite_score": post.get("composite_score") or post.get("_score"),
                "extracted_message": extracted,
                "extracted_at": datetime.now(tz=timezone.utc).isoformat(),
            }
            out.write(json.dumps(record, ensure_ascii=False) + "\n")
            out.flush()
            found += 1

            if processed % 10 == 0:
                print(f"  [{i}/{len(posts)}] processed={processed} extracted={found}")

    print(f"\n[done] processed={processed} extracted={found}")
    print(f"[done] output: {EXTRACTED}")


# ---------- Labeling ----------

LABEL_HELP = """
Labels:
  1 = SCAM / financial
  2 = SCAM / safety (kidnapping front, unknown meetup, isolation tactic)
  3 = SCAM / social engineering (OTP, fake HR, phishing link)
  4 = LEGIT (not a scam, or ambiguous)
  5 = NOISE (not sure, or not relevant to our use case)
  s = skip (come back later)
  q = quit & save
"""

LABEL_MAP = {
    "1": ("scam", "financial"),
    "2": ("scam", "safety"),
    "3": ("scam", "social_engineering"),
    "4": ("legit", None),
    "5": ("noise", None),  # for future use if we want a "not sure" category
}


def already_labeled() -> set[str]:
    if not SAMPLES.exists():
        return set()
    seen = set()
    with SAMPLES.open() as f:
        for line in f:
            line = line.strip()
            if line:
                rec = json.loads(line)
                if rec.get("post_id"):
                    seen.add(rec["post_id"])
    return seen


def label_mode() -> None:
    if not EXTRACTED.exists():
        print(f"ERROR: {EXTRACTED} not found. Run `extract` first.")
        sys.exit(1)

    labeled = already_labeled()
    candidates = []
    with EXTRACTED.open() as f:
        for line in f:
            line = line.strip()
            if line:
                rec = json.loads(line)
                if rec["post_id"] not in labeled:
                    candidates.append(rec)

    print(f"[label] {len(candidates)} unlabeled candidates ({len(labeled)} already labeled)")
    print(LABEL_HELP)

    with SAMPLES.open("a") as out:
        for i, rec in enumerate(candidates, 1):
            print("=" * 70)
            print(f"[{i}/{len(candidates)}]  r/{rec.get('subreddit')}  score={rec.get('composite_score')}")
            print(f"Title: {rec.get('title')}")
            print(f"\nExtracted message:\n{rec['extracted_message']}")
            print()

            while True:
                choice = input("Label (1/2/3/4/5/s/q): ").strip().lower()
                if choice == "q":
                    print("[saved and exited]")
                    return
                if choice == "s":
                    break
                if choice in LABEL_MAP:
                    verdict, scam_type = LABEL_MAP[choice]
                    sample = {
                        "post_id": rec["post_id"],
                        "message": rec["extracted_message"],
                        "verdict": verdict,
                        "scam_type": scam_type,
                        "source": rec.get("source"),
                        "subreddit": rec.get("subreddit"),
                        "post_url": rec.get("post_url"),
                        "labeled_at": datetime.now(tz=timezone.utc).isoformat(),
                    }
                    out.write(json.dumps(sample, ensure_ascii=False) + "\n")
                    out.flush()
                    break
                print("  invalid — use 1/2/3/4/5/s/q")

    print("\n[done] all candidates reviewed")


# ---------- Entry ----------

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["extract", "label"])
    ap.add_argument("--limit", type=int, default=None)
    args = ap.parse_args()

    if args.mode == "extract":
        extract_mode(args.limit)
    else:
        label_mode()
