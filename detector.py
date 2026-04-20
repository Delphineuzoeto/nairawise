"""
NairaWise scam detector — core logic.

This module wraps Ollama's Python client with a Nigerian-context system prompt
and returns structured analysis of a potentially fraudulent message.

Everything else in NairaWise (Streamlit UI, evaluation script, future Android
port) calls into analyze_message(). Keep the contract stable.
"""

import ollama

MODEL_NAME = "gemma4:e2b"

SYSTEM_PROMPT = """You are NairaWise, a scam detection assistant for Nigerians.

You help everyday Nigerians identify fake investment schemes, fake job offers,
and fake real estate deals. Your users are often elderly, have limited English,
or limited financial literacy.

When analyzing a message, you should:
1. Determine whether it is likely a scam (yes / no / unclear)
2. Identify the specific scam type if it is a scam
3. Explain the red flags in plain, simple language
4. Tell the user what to do next

Keep responses friendly but direct. Do not use jargon. Do not hedge when a
message is clearly a scam — say so plainly.
"""


def analyze_message(message: str) -> str:
    """
    Send a message to Gemma 4 E2B via Ollama and return the analysis.

    Args:
        message: The suspicious text the user wants analyzed.

    Returns:
        The model's analysis as a string.
    """
    response = ollama.chat(
        model=MODEL_NAME,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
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