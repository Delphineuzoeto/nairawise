"""
NairaWise — Streamlit UI

Wraps detector.py with a simple interface for non-technical Nigerian users.
Accepts either pasted text or uploaded screenshots (OCR via Tesseract).
Renders the 5-line structured output from system_v2.txt with color-coded
verdict, badges for type and confidence, and clear action steps.

Run with:
    streamlit run app.py

Requires:
    pip install streamlit ollama pytesseract Pillow
    sudo apt install tesseract-ocr

The UI is intentionally minimal. No sidebar, no settings, no tabs. The user's
job is to paste or upload a suspicious message and get a clear answer.
"""

from pathlib import Path

import ollama
import pytesseract
import streamlit as st
from PIL import Image
from nairawise_core import MODEL_NAME, parse_detector_output

# --- Configuration ---
ROOT = Path(__file__).parent
PROMPT_PATH = ROOT / "prompts" / "system_v2.txt"

# Pre-populated example messages for the demo. Pulled from the strongest
# samples in evals/samples.jsonl — one of each major category.
EXAMPLES = {
    "Fake job interview (real Lagos pattern)":
        "From: +234 902 xxx xxxx\n"
        "Hello, I am calling from the HR dept of an Oil & Gas firm. We saw "
        "your profile on LinkedIn for the admin role. Can you make it to "
        "our annex office in Mowe tomorrow for a physical screening? It's "
        "a bit far so we have a staff bus at Berger bus stop by 7am to "
        "pick candidates. Please confirm availability so we reserve your seat.",

    "WhatsApp investment recruitment (CBEX-style)":
        "From: +234 803 xxx xxxx (WhatsApp)\n"
        "My brother how far. Remember the trading thing I mentioned? It's "
        "called CBEX. I just withdrew 1.2M last week, that's how I bought "
        "the new car. Minimum to start is $100, you'll see returns in 30 "
        "days, 100% guaranteed, audited by British company. I'll add you "
        "to the WhatsApp group. Don't waste time, slots are filling up.",

    "BVN phishing SMS":
        "From: +234 706 xxx xxxx (SMS)\n"
        "Dear Customer, your BVN 22********4 has been flagged for "
        "suspension due to unusual activity. To prevent loss of access "
        "to all your bank accounts, kindly verify within 24 hours via: "
        "http://nibss-verify.com.ng/bvn-update Failure to verify will "
        "result in permanent suspension. - NIBSS",

    "Real bank credit alert (legit)":
        "From: GTBank (SMS shortcode 32483)\n"
        "Dear Customer, your account ****3421 has been credited with "
        "NGN 75,000.00 from ADEKUNLE TOBI (UBA) on 24-APR-2026 02:14PM. "
        "Available balance: NGN 312,540.55. Ref: TRF/REF/9982341.",
}


# --- Detector logic ---

@st.cache_data
def load_system_prompt() -> str:
    """Load the v2 system prompt. Cached so we don't re-read on every rerun."""
    return PROMPT_PATH.read_text(encoding="utf-8")


def analyze_message(message: str, system_prompt: str) -> str:
    """Send message to Gemma and return the raw structured response."""
    response = ollama.chat(
        model=MODEL_NAME,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": message},
        ],
    )
    return response["message"]["content"]


def extract_text_from_image(uploaded_file) -> str:
    """
    Run Tesseract OCR on an uploaded screenshot and return extracted text.

    No preprocessing is applied — testing against real Nigerian WhatsApp
    screenshots showed default Tesseract is accurate enough on phone
    screenshots. Minor errors (missing spaces, mangled emojis) are caught
    by the user via the editable text preview before analysis.
    """
    image = Image.open(uploaded_file)
    return pytesseract.image_to_string(image)


def parse_output(raw: str) -> dict:
    """Parse Gemma's structured output into canonical NairaWise fields."""
    return parse_detector_output(raw)


# --- UI rendering ---

def render_verdict_banner(verdict: str | None) -> None:
    """Big color-coded banner with the headline verdict."""
    if verdict == "scam":
        st.markdown(
            "<div style='background:#c0392b;color:white;padding:20px;"
            "border-radius:8px;text-align:center;font-size:32px;font-weight:bold;'>"
            "⚠️ SCAM</div>",
            unsafe_allow_html=True,
        )
    elif verdict == "legit":
        st.markdown(
            "<div style='background:#27ae60;color:white;padding:20px;"
            "border-radius:8px;text-align:center;font-size:32px;font-weight:bold;'>"
            "✅ LIKELY SAFE</div>",
            unsafe_allow_html=True,
        )
    elif verdict == "unclear":
        st.markdown(
            "<div style='background:#f39c12;color:white;padding:20px;"
            "border-radius:8px;text-align:center;font-size:32px;font-weight:bold;'>"
            "❓ UNCLEAR — BE CAREFUL</div>",
            unsafe_allow_html=True,
        )
    else:
        st.warning("Could not parse the model's response. See raw output below.")


def render_badges(scam_type: str | None, confidence: str | None) -> None:
    """Small inline badges for type and confidence."""
    cols = st.columns(2)
    with cols[0]:
        if scam_type:
            label = scam_type.replace("_", " ").title()
            st.markdown(f"**Type:** `{label}`")
        else:
            st.markdown("**Type:** _none_")
    with cols[1]:
        if confidence:
            st.markdown(f"**Confidence:** `{confidence.title()}`")


def render_result(parsed: dict) -> None:
    """Render the full structured result."""
    render_verdict_banner(parsed["verdict"])
    st.markdown("")  # spacing
    render_badges(parsed["scam_type"], parsed["confidence"])
    st.markdown("---")

    if parsed["why"]:
        st.markdown("### 🔍 Why")
        st.write(parsed["why"])

    if parsed["what_to_do"]:
        st.markdown("### 👉 What to do")
        st.info(parsed["what_to_do"])

    # Always offer the raw output behind a fold for transparency / debugging
    with st.expander("Show raw model output"):
        st.code(parsed["raw"])


# --- Main app ---

def main() -> None:
    st.set_page_config(
        page_title="NairaWise — Scam Detector",
        page_icon="🛡️",
        layout="centered",
    )

    # Header
    st.markdown(
        "<h1 style='color:#008753;margin-bottom:0;'>🛡️ NairaWise</h1>",
        unsafe_allow_html=True,
    )
    st.markdown(
        "<p style='color:#888;font-size:14px;margin-top:4px;margin-bottom:0;'>"
        "built by <a href='https://x.com/Delphine5012' target='_blank' "
        "style='color:#008753;text-decoration:none;'>@Delphine5012</a></p>",
        unsafe_allow_html=True,
    )
    st.markdown(
        "<p style='color:#555;font-size:18px;margin-top:0;'>"
        "Paste a message or upload a screenshot — we'll tell you if it's a scam.</p>",
        unsafe_allow_html=True,
    )
    st.markdown(
        "*Works for WhatsApp, SMS, email, and social media messages. "
        "Detects financial scams and physical safety threats common in Nigeria.*"
    )
    st.markdown("---")

    # Input mode toggle — paste text or upload screenshot
    input_mode = st.radio(
        "How would you like to share the message?",
        ["📝 Paste text", "📷 Upload screenshot"],
        horizontal=True,
        label_visibility="collapsed",
    )

    if input_mode == "📝 Paste text":
        # Example loader
        st.markdown("**Try an example, or paste your own message below:**")
        example_choice = st.selectbox(
            "Load an example message",
            ["(none)"] + list(EXAMPLES.keys()),
            label_visibility="collapsed",
        )

        default_text = EXAMPLES.get(example_choice, "") if example_choice != "(none)" else ""

        message = st.text_area(
            "Message to analyze",
            value=default_text,
            height=200,
            placeholder="Paste the suspicious message here...",
            label_visibility="collapsed",
        )

    else:  # Upload screenshot
        st.markdown("**Upload a screenshot of the message (PNG or JPG):**")
        uploaded = st.file_uploader(
            "Upload screenshot",
            type=["png", "jpg", "jpeg"],
            label_visibility="collapsed",
        )

        message = ""
        if uploaded is not None:
            # Show the uploaded image so the user can confirm what they sent
            col_img, col_text = st.columns([1, 1])
            with col_img:
                st.image(uploaded, caption="Your screenshot", width='stretch')

            # Run OCR
            try:
                with st.spinner("Reading the screenshot..."):
                    extracted = extract_text_from_image(uploaded)
            except Exception as e:
                st.error(f"Could not read the screenshot: {e}")
                extracted = ""

            with col_text:
                st.markdown("**Extracted text** _(edit if anything is wrong)_")
                message = st.text_area(
                    "Extracted text",
                    value=extracted,
                    height=300,
                    label_visibility="collapsed",
                )

    analyze_clicked = st.button("🔎 Analyze", type="primary", width='stretch')

    # Run detector
    if analyze_clicked:
        if not message.strip():
            st.warning("Please paste a message to analyze.")
            return

        with st.spinner(
            "Analyzing... this takes about 1-2 minutes on local hardware. "
            "Please wait."
        ):
            try:
                system_prompt = load_system_prompt()
                raw = analyze_message(message, system_prompt)
                parsed = parse_output(raw)
            except Exception as e:
                st.error(f"Could not reach the model: {e}")
                st.markdown(
                    "*Make sure Ollama is running locally and the "
                    "`gemma4:e2b` model is pulled.*"
                )
                return

        st.markdown("---")
        render_result(parsed)

    # Footer
    st.markdown("---")
    st.markdown(
        "<p style='text-align:center;color:#888;font-size:13px;'>"
        "NairaWise runs entirely on your laptop. No data leaves your device. "
        "Built for Nigerians by "
        "<a href='https://x.com/Delphine5012' target='_blank' "
        "style='color:#008753;text-decoration:none;'>@Delphine5012</a>. "
        "Powered by Gemma 4 E2B via Ollama.</p>",
        unsafe_allow_html=True,
    )


if __name__ == "__main__":
    main()
