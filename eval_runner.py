"""
NairaWise eval runner — score a system prompt against the labeled sample set.

Usage:
    python eval_runner.py                       # use prompts/system_v2.txt by default
    python eval_runner.py --prompt prompts/system_v1.txt
    python eval_runner.py --limit 10            # only run first 10 samples
    python eval_runner.py --save                # save results to evals/results_<timestamp>.jsonl
    python eval_runner.py --save --resume       # resume from interrupted run

For each labeled sample:
1. Load the system prompt
2. Send message to Gemma via Ollama
3. Parse structured output (VERDICT / TYPE / CONFIDENCE / WHY / WHAT TO DO)
4. Compare parsed verdict + scam_type to the gold label
5. Print per-category accuracy + failure list

Resume behavior:
- With --save, every result is appended to disk immediately, not buffered
- With --resume, the script reads the in-progress results file and skips
  samples whose sample_idx is already there. Use this after a crash or Ctrl+C.

The parser is tolerant. E2B sometimes breaks format; we handle case variations,
missing lines, and stray prose around the structured block.
"""

import argparse
import json
import re
import sys
import time
from datetime import datetime
from pathlib import Path

import ollama

ROOT = Path(__file__).parent
SAMPLES = ROOT / "evals" / "samples.jsonl"
DEFAULT_PROMPT = ROOT / "prompts" / "system_v2.txt"
RESULTS_DIR = ROOT / "evals"
MODEL = "gemma4:e2b"


def load_samples(path: Path) -> list[dict]:
    """Load all labeled samples from JSONL."""
    samples = []
    with path.open(encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                samples.append(json.loads(line))
    return samples


def load_prompt(path: Path) -> str:
    """Load the system prompt as a single string."""
    return path.read_text(encoding="utf-8")


def run_detector(system_prompt: str, message: str) -> str:
    """Send message to Gemma and return the raw response."""
    response = ollama.chat(
        model=MODEL,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": message},
        ],
    )
    return response["message"]["content"]


def parse_output(raw: str) -> dict:
    """
    Parse the structured output into fields. Tolerant of case variations,
    missing lines, and stray text. Missing fields return None.
    """
    fields = {
        "verdict": None,
        "scam_type": None,
        "confidence": None,
        "why": None,
        "what_to_do": None,
    }

    patterns = {
        "verdict": r"VERDICT\s*:\s*(\w+)",
        "scam_type": r"TYPE\s*:\s*(\w+)",
        "confidence": r"CONFIDENCE\s*:\s*(\w+)",
        "why": r"WHY\s*:\s*(.+?)(?=\n[A-Z][A-Z\s]+:|\Z)",
        "what_to_do": r"WHAT\s+TO\s+DO\s*:\s*(.+?)(?=\n[A-Z][A-Z\s]+:|\Z)",
    }

    for field, pattern in patterns.items():
        match = re.search(pattern, raw, re.IGNORECASE | re.DOTALL)
        if match:
            value = match.group(1).strip()
            if field in {"verdict", "scam_type", "confidence"}:
                value = value.lower()
            fields[field] = value

    # Normalize "none" scam_type to None for comparison with gold labels
    if fields["scam_type"] == "none":
        fields["scam_type"] = None

    return fields


def progress_path(prompt_path: Path) -> Path:
    """
    Return the resume-progress file path for a given prompt.

    One progress file per prompt — re-running the same prompt resumes from
    where it left off; switching prompts (e.g. v2 -> v3) starts fresh.
    Delete this file to force a full re-run with the same prompt.
    """
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    return RESULTS_DIR / f"_progress_{prompt_path.stem}.jsonl"


def load_progress(path: Path) -> tuple[list[dict], set[int]]:
    """Load any results already saved from a previous (interrupted) run."""
    if not path.exists():
        return [], set()
    results = []
    done_idx = set()
    with path.open(encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                rec = json.loads(line)
                results.append(rec)
                done_idx.add(rec["sample_idx"])
    return results, done_idx


def append_result(path: Path, result: dict) -> None:
    """Append a single result to the progress file and flush immediately."""
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(result, ensure_ascii=False) + "\n")
        f.flush()


def evaluate(samples: list[dict], system_prompt: str, prompt_path: Path,
             limit: int | None = None, fresh: bool = False) -> list[dict]:
    """
    Run the detector on each sample and collect results.

    Resume-aware: writes each result to a per-prompt progress file as soon
    as it's completed. If the run is interrupted (laptop freeze, ctrl-c,
    OOM kill), the next run with the same prompt picks up from the next
    unfinished sample. Pass --fresh to discard prior progress and start over.
    """
    if limit:
        samples = samples[:limit]

    progress_file = progress_path(prompt_path)
    if fresh and progress_file.exists():
        progress_file.unlink()
        print(f"Cleared previous progress at {progress_file.name}\n")

    results, done_idx = load_progress(progress_file)
    if results:
        print(f"Resuming: {len(results)} samples already done, "
              f"{len(samples) - len(results)} remaining\n")

    total = len(samples)
    for i, sample in enumerate(samples, 1):
        sample_idx = i - 1
        if sample_idx in done_idx:
            continue  # already done in a prior run

        message = sample["message"]
        gold_verdict = sample["verdict"]
        gold_scam_type = sample.get("scam_type")

        start = time.time()
        try:
            raw = run_detector(system_prompt, message)
            elapsed = time.time() - start
        except Exception as e:
            print(f"  [{i}/{total}] ERROR: {e}")
            err_result = {
                "sample_idx": sample_idx,
                "gold_verdict": gold_verdict,
                "gold_scam_type": gold_scam_type,
                "predicted_verdict": None,
                "predicted_scam_type": None,
                "verdict_correct": False,
                "scam_type_correct": False,
                "raw_output": f"ERROR: {e}",
                "elapsed_sec": None,
                "source": sample.get("source", ""),
            }
            results.append(err_result)
            append_result(progress_file, err_result)
            continue

        parsed = parse_output(raw)
        verdict_correct = parsed["verdict"] == gold_verdict
        scam_type_correct = parsed["scam_type"] == gold_scam_type

        result = {
            "sample_idx": sample_idx,
            "gold_verdict": gold_verdict,
            "gold_scam_type": gold_scam_type,
            "predicted_verdict": parsed["verdict"],
            "predicted_scam_type": parsed["scam_type"],
            "verdict_correct": verdict_correct,
            "scam_type_correct": scam_type_correct,
            "raw_output": raw,
            "elapsed_sec": round(elapsed, 1),
            "source": sample.get("source", ""),
        }
        results.append(result)
        append_result(progress_file, result)  # persist before next sample

        mark = "✓" if verdict_correct else "✗"
        pred = parsed["verdict"] or "?"
        print(f"  [{i}/{total}] {mark} gold={gold_verdict:<8} pred={pred:<8} ({elapsed:.1f}s)")

    # Sort so the final summary is in sample order regardless of resume sequence
    results.sort(key=lambda r: r["sample_idx"])
    return results


def print_summary(results: list[dict], samples: list[dict]) -> None:
    """Print accuracy breakdown by verdict, scam_type, source class, plus failures."""
    total = len(results)
    if total == 0:
        print("\nNo results to summarize.")
        return

    verdict_correct = sum(1 for r in results if r["verdict_correct"])
    print(f"\n{'='*60}")
    print("OVERALL ACCURACY")
    print(f"{'='*60}")
    print(f"Verdict accuracy:   {verdict_correct}/{total} = {verdict_correct/total*100:.1f}%")

    scam_results = [r for r in results if r["gold_verdict"] == "scam"]
    type_correct = sum(1 for r in scam_results if r["scam_type_correct"])
    if scam_results:
        pct = type_correct / len(scam_results) * 100
        print(f"Scam type accuracy: {type_correct}/{len(scam_results)} = {pct:.1f}% (on scam samples only)")

    print(f"\n{'='*60}")
    print("PER-CLASS BREAKDOWN")
    print(f"{'='*60}")
    by_type: dict[str, list[dict]] = {}
    for r in results:
        key = r["gold_scam_type"] or r["gold_verdict"]
        by_type.setdefault(key, []).append(r)

    for class_name, class_results in sorted(by_type.items()):
        correct = sum(1 for r in class_results if r["verdict_correct"])
        n = len(class_results)
        print(f"  {class_name:<22} {correct}/{n} = {correct/n*100:.1f}%")

    print(f"\n{'='*60}")
    print("REAL vs SEED BREAKDOWN")
    print(f"{'='*60}")
    real_results = [r for r in results if r.get("source", "").startswith(("real_", "social_media_report"))]
    seed_results = [r for r in results if not r.get("source", "").startswith(("real_", "social_media_report"))]
    if real_results:
        rc = sum(1 for r in real_results if r["verdict_correct"])
        print(f"  Real samples:   {rc}/{len(real_results)} = {rc/len(real_results)*100:.1f}%")
    if seed_results:
        sc = sum(1 for r in seed_results if r["verdict_correct"])
        print(f"  Seed samples:   {sc}/{len(seed_results)} = {sc/len(seed_results)*100:.1f}%")

    failures = [r for r in results if not r["verdict_correct"]]
    if failures:
        print(f"\n{'='*60}")
        print(f"FAILURES ({len(failures)})")
        print(f"{'='*60}")
        for r in failures:
            sample = samples[r["sample_idx"]]
            preview = sample["message"][:80].replace("\n", " ")
            print(f"\n  Sample {r['sample_idx']}: gold={r['gold_verdict']}/{r['gold_scam_type']} -> pred={r['predicted_verdict']}/{r['predicted_scam_type']}")
            print(f"  Source: {r.get('source', '')}")
            print(f"  Message: {preview}...")
            if r["predicted_verdict"] is None:
                print(f"  PARSE FAILURE - raw output:")
                print(f"    {r['raw_output'][:200]}")

    times = [r["elapsed_sec"] for r in results if r["elapsed_sec"] is not None]
    if times:
        avg = sum(times) / len(times)
        print(f"\n{'='*60}")
        print("TIMING")
        print(f"{'='*60}")
        print(f"  Average inference: {avg:.1f}s per sample")
        print(f"  Total wall time:   {sum(times):.0f}s")


def save_results(results: list[dict], prompt_path: Path) -> Path:
    """Save full results to a timestamped JSONL file."""
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    prompt_name = prompt_path.stem
    out_path = RESULTS_DIR / f"results_{prompt_name}_{timestamp}.jsonl"
    with out_path.open("w", encoding="utf-8") as f:
        for r in results:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    return out_path


def main() -> None:
    ap = argparse.ArgumentParser(description="NairaWise eval runner")
    ap.add_argument("--prompt", type=Path, default=DEFAULT_PROMPT, help="Path to system prompt file")
    ap.add_argument("--samples", type=Path, default=SAMPLES, help="Path to samples.jsonl")
    ap.add_argument("--limit", type=int, default=None, help="Only run first N samples")
    ap.add_argument("--save", action="store_true", help="Save full results to evals/results_*.jsonl")
    ap.add_argument("--fresh", action="store_true",
                    help="Discard prior progress and start over (default: resume if previous run was interrupted)")
    args = ap.parse_args()

    if not args.samples.exists():
        print(f"ERROR: {args.samples} not found")
        sys.exit(1)
    if not args.prompt.exists():
        print(f"ERROR: {args.prompt} not found")
        sys.exit(1)

    samples = load_samples(args.samples)
    system_prompt = load_prompt(args.prompt)

    print(f"Prompt:  {args.prompt}")
    print(f"Samples: {args.samples} ({len(samples)} loaded)")
    print(f"Model:   {MODEL}")
    if args.limit:
        print(f"Limit:   {args.limit}")
    print()

    results = evaluate(samples, system_prompt, args.prompt,
                       limit=args.limit, fresh=args.fresh)
    print_summary(results, samples)

    if args.save:
        out_path = save_results(results, args.prompt)
        print(f"\nResults saved to {out_path}")


if __name__ == "__main__":
    main()