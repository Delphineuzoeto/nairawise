from datetime import datetime, timezone
import csv
import json
from pathlib import Path

CANDIDATES = Path("evals/candidates.csv")
SAMPLES = Path("evals/samples.jsonl")

LABEL_MAP = {
    "1": ("scam", "financial"),
    "2": ("scam", "safety"),
    "3": ("scam", "social_engineering"),
    "4": ("legit", None),
    "5": ("off_topic", None),
}

def already_labeled():
    if not SAMPLES.exists():
        return set()
    seen = set()
    with SAMPLES.open(encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                seen.add(json.loads(line).get("post_id"))
    return seen

def main():
    labeled = already_labeled()
    rows = []
    with CANDIDATES.open(encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            if row.get("post_id") not in labeled:
                rows.append(row)

    print(f"{len(rows)} to label ({len(labeled)} done)")
    print("1=financial 2=safety 3=social_eng 4=legit 5=off_topic s=skip q=quit\n")

    with SAMPLES.open("a", encoding="utf-8") as out:
        for i, row in enumerate(rows, 1):
            print("=" * 60)
            print(f"[{i}/{len(rows)}] r/{row.get('subreddit')} score={row.get('score')}")
            print(f"Title: {row.get('title')}\n")
            print(row.get("body", "")[:1500])
            print()
            while True:
                c = input("Label: ").strip().lower()
                if c == "q": return
                if c == "s": break
                if c in LABEL_MAP:
                    v, t = LABEL_MAP[c]
                    message = row.get("body") or row.get("title") or ""
                    out.write(json.dumps({
                        "post_id": row.get("post_id"),
                        "message": message,
                        "title": row.get("title"),
                        "body": row.get("body", ""),
                        "verdict": v,
                        "scam_type": t,
                        "source": "candidates_csv",
                        "post_url": row.get("url"),
                        "labeled_at": datetime.now(tz=timezone.utc).isoformat(),
                    }, ensure_ascii=False) + "\n")
                    out.flush()
                    break
                print("  use 1/2/3/4/s/q")

if __name__ == "__main__":
    main()
