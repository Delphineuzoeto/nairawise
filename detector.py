"""
NairaWise scam detector — core logic.

This module wraps Ollama's Python client with a Nigerian-context system prompt
and returns structured analysis of a potentially fraudulent message.

Everything else in NairaWise (Streamlit UI, evaluation script, future Android
port) calls into analyze_message(). Keep the contract stable.
"""

from pathlib import Path

import ollama

from nairawise_core import MODEL_NAME

ROOT = Path(__file__).parent
SYSTEM_PROMPT_PATH = ROOT / "prompts" / "system_v2.txt"


def analyze_message(message: str) -> str:
    """
    Send a message to Gemma 4 E2B via Ollama and return the analysis.

    Args:
        message: The suspicious text the user wants analyzed.

    Returns:
        The model's analysis as a string.
    """
    system_prompt = SYSTEM_PROMPT_PATH.read_text(encoding="utf-8")
    response = ollama.chat(
        model=MODEL_NAME,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": message},
        ],
    )
    return response["message"]["content"]


if __name__ == "__main__":
    # Quick smoke test — run this file directly to verify end-to-end.
    test_message = (
        "Urgent: Your BVN has been suspended. "
        "Call 08012345678 to reactivate now."
    )
    print(f"Input:\n{test_message}\n")
    print("Analysis:")
    print(analyze_message(test_message))
