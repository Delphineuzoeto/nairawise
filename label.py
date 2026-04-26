import csv, json
from pathlib import Path
from datetime import datetime, timezone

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
    with SAMPLES.open() as f:
        for line in f:
            line = line.strip()
            if line:
                seen.add(json.loads(line).get("post_id"))
    return seen

def main():
    labeled = already_labeled()
    rows = []
    with CANDIDATES.open() as f:
        for row in csv.DictReader(f):
            if row.get("post_id") not in labeled:
                rows.append(row)

    print(f"{len(rows)} to label ({len(labeled)} done)")
    print("1=financial 2=safety 3=social_eng 4=legit s=skip q=quit\n")

    with SAMPLES.open("a") as out:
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
                    out.write(json.dumps({
                        "post_id": row.get("post_id"),
                        "title": row.get("title"),
                        "body": row.get("body", ""),
                        "verdict": v,
                        "scam_type": t,
                        "labeled_at": datetime.now(tz=timezone.utc).isoformat(),
                    }) + "\n")
                    out.flush()
                    break
                print("  use 1/2/3/4/s/q")

if __name__ == "__main__":
    main()
