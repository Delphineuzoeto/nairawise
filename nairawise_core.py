"""
Shared NairaWise detector helpers.

The Streamlit app and eval runner both consume the same five-line model output.
Keeping the parser here prevents the UI and metrics from drifting apart when
Gemma returns small format variations.
"""

from __future__ import annotations

import re

MODEL_NAME = "gemma4:e2b"

VALID_VERDICTS = {"scam", "legit", "unclear"}
VALID_TYPES = {"financial", "safety", "social_engineering"}
VALID_CONFIDENCES = {"high", "medium", "low"}

VERDICT_ALIASES = {
    "yes": "scam",
    "fraud": "scam",
    "fraudulent": "scam",
    "likely_scam": "scam",
    "not_safe": "scam",
    "no": "legit",
    "safe": "legit",
    "likely_safe": "legit",
    "not_scam": "legit",
    "legitimate": "legit",
    "unsure": "unclear",
    "unknown": "unclear",
}

TYPE_ALIASES = {
    "social": "social_engineering",
    "engineering": "social_engineering",
    "phishing": "social_engineering",
    "otp": "social_engineering",
    "bvn": "social_engineering",
    "nin": "social_engineering",
    "job": "social_engineering",
    "employment": "social_engineering",
    "investment": "financial",
    "money": "financial",
    "ponzi": "financial",
    "physical": "safety",
    "kidnap": "safety",
    "kidnapping": "safety",
}


def _extract_field(raw: str, label: str) -> str | None:
    label_pattern = label.replace(" ", r"\s+")
    next_label = r"VERDICT|TYPE|CONFIDENCE|WHY|WHAT\s+TO\s+DO"
    pattern = rf"^\s*(?:[-*]\s*)?(?:\*\*)?{label_pattern}(?:\*\*)?\s*:\s*(.+?)(?=^\s*(?:[-*]\s*)?(?:\*\*)?(?:{next_label})(?:\*\*)?\s*:|\Z)"
    match = re.search(pattern, raw, re.IGNORECASE | re.MULTILINE | re.DOTALL)
    if not match:
        return None
    return match.group(1).strip()


def _normalize_token(value: str | None) -> str | None:
    if value is None:
        return None
    token = value.strip().lower()
    token = re.sub(r"^[^\w]+|[^\w]+$", "", token)
    token = re.sub(r"[\s-]+", "_", token)
    return token or None


def normalize_verdict(value: str | None) -> str | None:
    token = _normalize_token(value)
    if token in VALID_VERDICTS:
        return token
    return VERDICT_ALIASES.get(token or "")


def normalize_scam_type(value: str | None) -> str | None:
    token = _normalize_token(value)
    if token in {None, "none", "n/a", "na", "not_applicable", "no"}:
        return None
    if token in VALID_TYPES:
        return token
    return TYPE_ALIASES.get(token or "")


def normalize_confidence(value: str | None) -> str | None:
    token = _normalize_token(value)
    if token in VALID_CONFIDENCES:
        return token
    return None


def parse_detector_output(raw: str) -> dict:
    """
    Parse Gemma's structured output into normalized fields.

    The prompt asks for exact labels, but small local models sometimes add
    markdown, use yes/no verdicts, write social-engineering with a hyphen, or
    place a type word in the verdict slot. This parser accepts those common
    variations while still returning the canonical NairaWise labels.
    """
    verdict_raw = _extract_field(raw, "VERDICT")
    type_raw = _extract_field(raw, "TYPE")
    confidence_raw = _extract_field(raw, "CONFIDENCE")

    verdict = normalize_verdict(verdict_raw)
    scam_type = normalize_scam_type(type_raw)
    confidence = normalize_confidence(confidence_raw)

    misplaced_type = normalize_scam_type(verdict_raw)
    if verdict is None and misplaced_type is not None:
        verdict = "scam"
        scam_type = scam_type or misplaced_type

    if verdict == "legit":
        scam_type = None

    return {
        "verdict": verdict,
        "scam_type": scam_type,
        "confidence": confidence,
        "why": _extract_field(raw, "WHY"),
        "what_to_do": _extract_field(raw, "WHAT TO DO"),
        "raw": raw,
    }
