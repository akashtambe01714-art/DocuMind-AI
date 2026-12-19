import json
import os
import re
from io import BytesIO

import streamlit as st
from dotenv import load_dotenv
from google import genai
from pypdf import PdfReader

load_dotenv()

st.set_page_config(
    page_title="DocuMind AI",
    page_icon="📄",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# Glossy 3D SVG Icons
ICON_CORRECT_3D = (
    '<svg class="icon-3d" width="22" height="22" viewBox="0 0 32 32" fill="none" xmlns="http://www.w3.org/2000/svg">'
    '<defs>'
    '<radialGradient id="gCheck" cx="32%" cy="28%" r="70%">'
    '<stop offset="0%" stop-color="#6ee7b7"/>'
    '<stop offset="45%" stop-color="#10b981"/>'
    '<stop offset="100%" stop-color="#065f46"/>'
    '</radialGradient>'
    '<linearGradient id="gGloss1" x1="0" y1="0" x2="0" y2="1">'
    '<stop offset="0%" stop-color="rgba(255,255,255,0.65)"/>'
    '<stop offset="100%" stop-color="rgba(255,255,255,0)"/>'
    '</linearGradient>'
    '</defs>'
    '<circle cx="16" cy="16" r="14" fill="url(#gCheck)" stroke="rgba(255,255,255,0.45)" stroke-width="1.2"/>'
    '<ellipse cx="16" cy="9.5" rx="8.5" ry="4.5" fill="url(#gGloss1)"/>'
    '<path d="M9.8 16.5 L14.1 20.8 L22.5 11.8" stroke="#ffffff" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round"/>'
    '</svg>'
)

ICON_WRONG_3D = (
    '<svg class="icon-3d" width="22" height="22" viewBox="0 0 32 32" fill="none" xmlns="http://www.w3.org/2000/svg">'
    '<defs>'
    '<radialGradient id="gWrong" cx="32%" cy="28%" r="70%">'
    '<stop offset="0%" stop-color="#fca5a5"/>'
    '<stop offset="45%" stop-color="#ef4444"/>'
    '<stop offset="100%" stop-color="#7f1d1d"/>'
    '</radialGradient>'
    '<linearGradient id="gGloss2" x1="0" y1="0" x2="0" y2="1">'
    '<stop offset="0%" stop-color="rgba(255,255,255,0.6)"/>'
    '<stop offset="100%" stop-color="rgba(255,255,255,0)"/>'
    '</linearGradient>'
    '</defs>'
    '<circle cx="16" cy="16" r="14" fill="url(#gWrong)" stroke="rgba(255,255,255,0.4)" stroke-width="1.2"/>'
    '<ellipse cx="16" cy="9.5" rx="8.5" ry="4.5" fill="url(#gGloss2)"/>'
    '<path d="M11.2 11.2 L20.8 20.8 M20.8 11.2 L11.2 20.8" stroke="#ffffff" stroke-width="3.2" stroke-linecap="round"/>'
    '</svg>'
)

ICON_TARGET_3D = (
    '<svg class="icon-3d" width="24" height="24" viewBox="0 0 32 32" fill="none" xmlns="http://www.w3.org/2000/svg">'
    '<defs>'
    '<radialGradient id="gTargOut" cx="35%" cy="30%" r="70%">'
    '<stop offset="0%" stop-color="#fda4af"/>'
    '<stop offset="50%" stop-color="#f43f5e"/>'
    '<stop offset="100%" stop-color="#881337"/>'
    '</radialGradient>'
    '<radialGradient id="gTargCore" cx="35%" cy="30%" r="70%">'
    '<stop offset="0%" stop-color="#fde047"/>'
    '<stop offset="100%" stop-color="#d97706"/>'
    '</radialGradient>'
    '</defs>'
    '<circle cx="16" cy="16" r="14" fill="url(#gTargOut)" stroke="rgba(255,255,255,0.4)" stroke-width="1"/>'
    '<circle cx="16" cy="16" r="9.5" fill="#f8fafc"/>'
    '<circle cx="16" cy="16" r="6" fill="url(#gTargOut)"/>'
    '<circle cx="16" cy="16" r="2.8" fill="url(#gTargCore)"/>'
    '<path d="M26 6 L17 15" stroke="#38bdf8" stroke-width="2.2" stroke-linecap="round"/>'
    '<path d="M23.5 5.5 L26 6 L26.5 8.5" stroke="#e0f2fe" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/>'
    '</svg>'
)

ICON_CLOUD_3D = (
    '<svg width="78" height="64" viewBox="0 0 96 78" fill="none" xmlns="http://www.w3.org/2000/svg" '
    'style="filter: drop-shadow(0 12px 18px rgba(14,165,233,0.35));">'
    '<defs>'
    '<linearGradient id="cGrad" x1="16" y1="10" x2="80" y2="62" gradientUnits="userSpaceOnUse">'
    '<stop offset="0%" stop-color="#2dd4bf"/>'
    '<stop offset="50%" stop-color="#38bdf8"/>'
    '<stop offset="100%" stop-color="#8b5cf6"/>'
    '</linearGradient>'
    '<linearGradient id="docMini" x1="36" y1="30" x2="60" y2="66" gradientUnits="userSpaceOnUse">'
    '<stop offset="0%" stop-color="#ffffff"/>'
    '<stop offset="100%" stop-color="#c4b5fd"/>'
    '</linearGradient>'
    '</defs>'
    '<path d="M27 56C17.6 56 10 48.6 10 39.5C10 31.3 16.2 24.5 24.2 23.2C27.5 14.3 36.1 8 46.2 8C59.2 8 69.8 18.4 70 31.2C78.4 31.9 85 38.9 85 47.4C85 52.3 82.8 56 77.5 56H27Z" fill="url(#cGrad)"/>'
    '<rect x="35" y="28" width="26" height="34" rx="6" fill="url(#docMini)" stroke="rgba(255,255,255,0.85)" stroke-width="1.5"/>'
    '<path d="M48 53 V39 M42.5 44.5 L48 39 L53.5 44.5" stroke="#6366f1" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round"/>'
    '</svg>'
)

# Custom Dark Navy + Teal-Purple Gradient Theme (Centered, No Sidebar)
st.markdown(
    """
    <style>
    /* Hide sidebar completely */
    [data-testid="stSidebar"], [data-testid="collapsedControl"] {
        display: none !important;
    }

    /* Main App Background */
    .stApp {
        background: linear-gradient(135deg, #0d1321 0%, #141b2d 50%, #0f172a 100%);
        color: #f1f5f9;
    }

    /* Centered container */
    .block-container {
        padding-top: 2.2rem;
        padding-bottom: 3rem;
        max-width: 860px;
    }

    /* Common 3D Icon Depth */
    .icon-3d {
        vertical-align: middle;
        flex-shrink: 0;
        filter: drop-shadow(0 4px 6px rgba(0, 0, 0, 0.45));
        transition: transform 0.2s ease;
    }
    .icon-3d:hover {
        transform: scale(1.12) translateY(-1px);
    }

    /* Hero Header Card */
    .hero-card {
        background: linear-gradient(135deg, rgba(20, 184, 166, 0.14) 0%, rgba(124, 58, 237, 0.22) 100%);
        border: 1px solid rgba(148, 163, 184, 0.24);
        border-radius: 18px;
        padding: 1.5rem 1.8rem;
        margin-bottom: 1.4rem;
        display: flex;
        align-items: center;
        gap: 1.25rem;
        box-shadow: 0 12px 32px rgba(15, 23, 42, 0.45);
    }

    /* Glossy 3D Hero Icon */
    .hero-icon {
        width: 68px;
        height: 68px;
        border-radius: 18px;
        background: linear-gradient(145deg, #2dd4bf 0%, #0ea5e9 45%, #7c3aed 100%);
        display: flex;
        align-items: center;
        justify-content: center;
        flex-shrink: 0;
        position: relative;
        box-shadow:
            0 14px 28px rgba(14, 165, 233, 0.35),
            0 6px 14px rgba(124, 58, 237, 0.35),
            inset 0 2px 3px rgba(255, 255, 255, 0.55),
            inset 0 -5px 8px rgba(15, 23, 42, 0.45);
        transform: perspective(600px) rotateX(8deg) rotateY(-10deg);
        transition: transform 0.25s ease, box-shadow 0.25s ease;
    }
    .hero-icon::before {
        content: "";
        position: absolute;
        inset: 2px 2px 48% 2px;
        border-radius: 15px 15px 40% 40%;
        background: linear-gradient(180deg, rgba(255, 255, 255, 0.38) 0%, rgba(255, 255, 255, 0) 100%);
        pointer-events: none;
    }
    .hero-icon:hover {
        transform: perspective(600px) rotateX(0deg) rotateY(0deg) translateY(-4px) scale(1.05);
    }

    .hero-title {
        font-size: 1.85rem;
        font-weight: 700;
        color: #f8fafc;
        margin: 0;
        line-height: 1.2;
    }
    .hero-subtitle {
        font-size: 0.94rem;
        color: #cbd5e1;
        margin: 0.25rem 0 0 0;
    }

    /* Centered Upload Dropzone Card */
    .upload-banner {
        text-align: center;
        padding: 1.6rem 1rem 0.5rem 1rem;
        margin-top: 0.5rem;
    }
    .upload-title {
        font-size: 1.35rem;
        font-weight: 700;
        color: #f8fafc;
        margin: 0.5rem 0 0.2rem 0;
    }
    .upload-sub {
        font-size: 0.88rem;
        color: #94a3b8;
        margin: 0;
    }

    /* Style Streamlit's native file_uploader to match the dashed card */
    [data-testid="stFileUploader"] {
        background: rgba(30, 41, 59, 0.45);
        border: 1.8px dashed rgba(139, 92, 246, 0.55);
        border-radius: 18px;
        padding: 1.25rem 1.4rem;
        box-shadow: 0 0 28px rgba(124, 58, 237, 0.12), inset 0 1px 0 rgba(255, 255, 255, 0.08);
    }
    [data-testid="stFileUploaderDropzone"] {
        background: transparent !important;
        border: none !important;
        justify-content: center;
    }
    [data-testid="stFileUploaderDropzone"] button {
        background: linear-gradient(90deg, #14b8a6 0%, #7c3aed 100%) !important;
        color: #ffffff !important;
        border: none !important;
        border-radius: 10px !important;
        padding: 0.5rem 1.4rem !important;
        font-weight: 600 !important;
        box-shadow: 0 6px 18px rgba(124, 58, 237, 0.35) !important;
    }

    /* Feature Chips */
    .chips-row {
        display: flex;
        justify-content: center;
        flex-wrap: wrap;
        gap: 0.75rem;
        margin-top: 1.25rem;
    }
    .chip {
        background: rgba(30, 41, 59, 0.72);
        border: 1px solid rgba(148, 163, 184, 0.22);
        border-radius: 12px;
        padding: 0.5rem 1rem;
        font-size: 0.85rem;
        font-weight: 600;
        color: #e2e8f0;
        box-shadow: 0 4px 12px rgba(15, 23, 42, 0.3);
    }

    /* Compact PDF Stats Bar (after upload) */
    .stats-bar {
        display: flex;
        align-items: center;
        justify-content: space-between;
        flex-wrap: wrap;
        gap: 0.75rem;
        background: rgba(30, 41, 59, 0.62);
        border: 1px solid rgba(148, 163, 184, 0.2);
        border-radius: 14px;
        padding: 0.7rem 1.1rem;
        margin: 0.9rem 0 1.2rem 0;
    }
    .ready-pill {
        display: inline-flex;
        align-items: center;
        gap: 0.45rem;
        color: #6ee7b7;
        font-weight: 600;
        font-size: 0.88rem;
    }
    .stat-pill {
        background: rgba(15, 23, 42, 0.55);
        border: 1px solid rgba(148, 163, 184, 0.18);
        border-radius: 999px;
        padding: 0.3rem 0.8rem;
        font-size: 0.82rem;
        color: #cbd5e1;
    }

    /* Modern Pill Tabs */
    .stTabs [data-baseweb="tab-list"] {
        gap: 0.5rem;
        background-color: rgba(30, 41, 59, 0.55);
        padding: 0.35rem;
        border-radius: 12px;
        border: 1px solid rgba(148, 163, 184, 0.15);
        width: fit-content;
    }
    .stTabs [data-baseweb="tab"] {
        border-radius: 9px;
        padding: 0.45rem 1.1rem;
        color: #cbd5e1;
        font-weight: 500;
        border: none !important;
        background-color: transparent;
    }
    .stTabs [aria-selected="true"] {
        background: linear-gradient(90deg, #14b8a6 0%, #0ea5e9 100%) !important;
        color: #0f172a !important;
        font-weight: 700;
    }
    .stTabs [data-baseweb="tab-highlight"] {
        display: none;
    }

    /* Gradient Primary Buttons */
    .stButton > button[kind="primary"] {
        background: linear-gradient(90deg, #14b8a6 0%, #7c3aed 100%);
        color: #ffffff;
        border: none;
        border-radius: 10px;
        padding: 0.55rem 1.35rem;
        font-weight: 600;
        box-shadow: 0 4px 16px rgba(124, 58, 237, 0.3), inset 0 1px 1px rgba(255, 255, 255, 0.35);
        transition: transform 0.15s ease, opacity 0.15s ease;
    }
    .stButton > button[kind="primary"]:hover {
        opacity: 0.92;
        transform: translateY(-1px);
    }

    /* Quiz Question Card */
    .quiz-card {
        background: rgba(30, 41, 59, 0.58);
        border: 1px solid rgba(148, 163, 184, 0.18);
        border-radius: 14px;
        padding: 1rem 1.2rem;
        margin-top: 0.8rem;
        margin-bottom: 0.45rem;
    }
    .quiz-question {
        font-size: 1rem;
        font-weight: 600;
        color: #f8fafc;
        margin: 0;
    }
    .score-banner {
        background: linear-gradient(135deg, rgba(20, 184, 166, 0.18) 0%, rgba(14, 165, 233, 0.14) 100%);
        border: 1px solid rgba(20, 184, 166, 0.45);
        border-radius: 12px;
        padding: 0.7rem 1.1rem;
        margin: 0.85rem 0 1rem 0;
        font-weight: 600;
        color: #5eead4;
        display: flex;
        justify-content: space-between;
        align-items: center;
        box-shadow: 0 6px 18px rgba(15, 23, 42, 0.3), inset 0 1px 0 rgba(255, 255, 255, 0.16);
    }
    .score-item {
        display: inline-flex;
        align-items: center;
        gap: 0.5rem;
    }
    .opt-correct {
        background: linear-gradient(135deg, rgba(16, 185, 129, 0.28) 0%, rgba(5, 150, 105, 0.2) 100%);
        border: 1.5px solid #10b981;
        color: #6ee7b7;
        font-weight: 600;
        border-radius: 10px;
        padding: 0.52rem 0.85rem;
        font-size: 0.9rem;
        margin-bottom: 0.5rem;
        display: flex;
        align-items: center;
        gap: 0.55rem;
        box-shadow: 0 5px 14px rgba(16, 185, 129, 0.25), inset 0 1px 1px rgba(255, 255, 255, 0.25);
    }
    .opt-wrong {
        background: linear-gradient(135deg, rgba(239, 68, 68, 0.28) 0%, rgba(185, 28, 28, 0.2) 100%);
        border: 1.5px solid #ef4444;
        color: #fca5a5;
        font-weight: 600;
        border-radius: 10px;
        padding: 0.52rem 0.85rem;
        font-size: 0.9rem;
        margin-bottom: 0.5rem;
        display: flex;
        align-items: center;
        gap: 0.55rem;
        box-shadow: 0 5px 14px rgba(239, 68, 68, 0.25), inset 0 1px 1px rgba(255, 255, 255, 0.2);
    }
    .opt-muted {
        background: rgba(15, 23, 42, 0.45);
        border: 1px solid rgba(148, 163, 184, 0.16);
        color: #94a3b8;
        border-radius: 10px;
        padding: 0.58rem 0.85rem;
        font-size: 0.9rem;
        margin-bottom: 0.5rem;
    }

    /* Expander Styling */
    [data-testid="stExpander"] {
        background: rgba(20, 184, 166, 0.08);
        border: 1px solid rgba(20, 184, 166, 0.28);
        border-radius: 12px;
        overflow: hidden;
        margin-top: 1rem;
    }

    /* Text Input styling */
    .stTextInput > div > div > input {
        background-color: rgba(30, 41, 59, 0.7);
        border: 1px solid rgba(148, 163, 184, 0.25);
        border-radius: 10px;
        color: #f8fafc;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

api_key = os.getenv("GEMINI_API_KEY")
if not api_key:
    st.error("GEMINI_API_KEY not found in .env file!")
    st.stop()

client = genai.Client(api_key=api_key)


@st.cache_data
def extract_pdf_text(file_bytes: bytes):
    reader = PdfReader(BytesIO(file_bytes))
    text = ""
    for page in reader.pages:
        text += page.extract_text() or ""
    return text, len(reader.pages)


def is_same_option(opt_a: str, opt_b: str) -> bool:
    return opt_a.strip()[:2].upper() == opt_b.strip()[:2].upper()


# Centered Hero Header with 3D SVG Icon
st.markdown(
    """
    <div class="hero-card">
        <div class="hero-icon">
            <svg width="40" height="40" viewBox="0 0 64 64" fill="none" xmlns="http://www.w3.org/2000/svg"
                 style="filter: drop-shadow(0 5px 6px rgba(15,23,42,0.5)); position:relative; z-index:2;">
                <rect x="16" y="10" width="32" height="42" rx="6" fill="rgba(255,255,255,0.35)" transform="rotate(8 32 31)"/>
                <rect x="13" y="11" width="32" height="42" rx="6" fill="url(#docGrad)" stroke="rgba(255,255,255,0.85)" stroke-width="1.5"/>
                <path d="M35 11 L45 21 L39 21 C36.8 21 35 19.2 35 17 Z" fill="rgba(14,165,233,0.45)"/>
                <rect x="19" y="25" width="18" height="3.2" rx="1.6" fill="#0f172a" opacity="0.55"/>
                <rect x="19" y="32" width="14" height="3.2" rx="1.6" fill="#0f172a" opacity="0.4"/>
                <rect x="19" y="39" width="16" height="3.2" rx="1.6" fill="#0f172a" opacity="0.35"/>
                <circle cx="46" cy="44" r="11" fill="url(#sparkBadge)" stroke="#ffffff" stroke-width="1.8"/>
                <path d="M46 37 L47.9 42.1 L53 44 L47.9 45.9 L46 51 L44.1 45.9 L39 44 L44.1 42.1 Z" fill="#ffffff"/>
                <defs>
                    <linearGradient id="docGrad" x1="13" y1="11" x2="45" y2="53" gradientUnits="userSpaceOnUse">
                        <stop stop-color="#ffffff"/>
                        <stop offset="1" stop-color="#cbd5e1"/>
                    </linearGradient>
                    <linearGradient id="sparkBadge" x1="35" y1="33" x2="57" y2="55" gradientUnits="userSpaceOnUse">
                        <stop stop-color="#fbbf24"/>
                        <stop offset="1" stop-color="#f97316"/>
                    </linearGradient>
                </defs>
            </svg>
        </div>
        <div>
            <p class="hero-title">DocuMind AI</p>
            <p class="hero-subtitle">AI Study Companion • Upload notes, ask questions &amp; take quizzes</p>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

# Centered Upload Section
st.markdown(
    f"""
    <div class="upload-banner">
        {ICON_CLOUD_3D}
        <p class="upload-title">Upload your PDF notes</p>
        <p class="upload-sub">Drag and drop your file below • PDF (up to 200MB)</p>
    </div>
    """,
    unsafe_allow_html=True,
)

uploaded_file = st.file_uploader(
    "Upload PDF",
    type="pdf",
    label_visibility="collapsed",
)

if uploaded_file is None:
    st.markdown(
        """
        <div class="chips-row">
            <div class="chip">⚡ Instant Q&amp;A</div>
            <div class="chip">📝 Auto-Quiz (5 MCQs)</div>
            <div class="chip">🎯 Live Score Tracking</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
else:
    pdf_text, total_pages = extract_pdf_text(uploaded_file.getvalue())
     
    page_label = "Page" if total_pages == 1 else "Pages"

    st.markdown(
        f"""
        <div class="stats-bar">
            <div class="ready-pill">{ICON_CORRECT_3D}<span>{uploaded_file.name} • Ready</span></div>
            <div style="display:flex; gap:0.5rem; flex-wrap:wrap;">
                <span class="stat-pill">📄 {total_pages} {page_label}</span>     
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    with st.expander("Preview Extracted Text"):
        st.text_area(
            "Preview",
            pdf_text[:3000],
            height=180,
            label_visibility="collapsed",
        )

    tab1, tab2 = st.tabs(["Ask Questions", "Auto-Quiz (5 MCQs)"])

    with tab1:
        question = st.text_input(
            "Ask a question from your PDF:",
            placeholder="e.g., What is a Tree? or Explain traversal techniques.",
        )
        if st.button("Get Answer", type="primary") and question:
            with st.spinner("Thinking..."):
                prompt = f"""
You are a helpful study assistant. Answer the question based on the PDF notes below.
You can summarize or list relevant details directly from the notes.
If the answer is not in the notes, say "This information is not in the uploaded PDF."

PDF Notes:
{pdf_text}

Question: {question}
"""
                response = client.models.generate_content(
                    model="gemini-3.5-flash-lite",
                    contents=prompt,
                )
                st.subheader("Answer")
                st.write(response.text)

    with tab2:
        st.markdown("### Auto-Generated Quiz")
        st.caption(f"Source: {uploaded_file.name}")

        col_btn1, col_btn2 = st.columns([2, 1])
        with col_btn1:
            generate_clicked = st.button("Generate 5 MCQs", type="primary")
        with col_btn2:
            if st.session_state.get("quiz_data") and st.button("Reset Quiz"):
                st.session_state["quiz_attempts"] = {}
                st.rerun()

        if generate_clicked:
            with st.spinner("Generating Quiz..."):
                quiz_prompt = f"""
Based ONLY on the PDF notes below, create exactly 5 multiple-choice questions (MCQs).
Return ONLY valid JSON (no markdown, no explanation) in this exact structure:
[
  {{
    "question": "Question text?",
    "options": ["A) ...", "B) ...", "C) ...", "D) ..."],
    "answer": "A) ..."
  }}
]

PDF Notes:
{pdf_text}
"""
                quiz_response = client.models.generate_content(
                    model="gemini-3.5-flash-lite",
                    contents=quiz_prompt,
                )
                raw_text = quiz_response.text.strip()
                raw_text = re.sub(
                    r"^```(?:json)?\s*|\s*```$", "", raw_text, flags=re.IGNORECASE
                )

                try:
                    st.session_state["quiz_data"] = json.loads(raw_text)
                    st.session_state["quiz_attempts"] = {}
                    st.session_state["quiz_error"] = None
                except json.JSONDecodeError:
                    st.session_state["quiz_data"] = None
                    st.session_state["quiz_error"] = raw_text

        if st.session_state.get("quiz_data"):
            quiz_items = st.session_state["quiz_data"]
            attempts = st.session_state.get("quiz_attempts", {})

            # Score calculation: counts questions answered correctly on the FIRST try
            total_q = len(quiz_items)
            first_try_score = 0
            solved_count = 0
            for idx, item in enumerate(quiz_items, start=1):
                q_clicks = attempts.get(idx, [])
                correct = item.get("answer", "")
                if q_clicks:
                    if is_same_option(q_clicks[0], correct):
                        first_try_score += 1
                    if any(is_same_option(c, correct) for c in q_clicks):
                        solved_count += 1

            # Always-visible live score banner with 3D icons
            st.markdown(
                f"""
                <div class="score-banner">
                    <span class="score-item">{ICON_TARGET_3D}<span>Score (1st Try): {first_try_score} / {total_q}</span></span>
                    <span class="score-item">{ICON_CORRECT_3D}<span>Solved: {solved_count} / {total_q}</span></span>
                </div>
                """,
                unsafe_allow_html=True,
            )

            # Final completion message
            if solved_count == total_q and total_q > 0:
                if first_try_score == total_q:
                    st.success(f"Perfect Score! {first_try_score}/{total_q} on your first try!")
                else:
                    st.info(f"Quiz Complete! Final Score: {first_try_score}/{total_q} (all {total_q} solved).")

            # Render each question
            for idx, item in enumerate(quiz_items, start=1):
                opts = item.get("options", [])
                correct = item.get("answer", "")
                q_clicks = attempts.get(idx, [])
                is_solved = any(is_same_option(c, correct) for c in q_clicks)

                st.markdown(
                    f"""
                    <div class="quiz-card">
                        <div class="quiz-question">
                            {idx}. {item.get("question", "")}
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

                row1_c1, row1_c2 = st.columns(2)
                row2_c1, row2_c2 = st.columns(2)
                cols = [row1_c1, row1_c2, row2_c1, row2_c2]

                for opt_idx, opt in enumerate(opts[:4]):
                    with cols[opt_idx]:
                        clicked = opt in q_clicks
                        is_correct_opt = is_same_option(opt, correct)

                        if clicked and is_correct_opt:
                            st.markdown(
                                f'<div class="opt-correct">{ICON_CORRECT_3D}<span>{opt}</span></div>',
                                unsafe_allow_html=True,
                            )
                        elif clicked and not is_correct_opt:
                            st.markdown(
                                f'<div class="opt-wrong">{ICON_WRONG_3D}<span>{opt}</span></div>',
                                unsafe_allow_html=True,
                            )
                        elif is_solved:
                            st.markdown(
                                f'<div class="opt-muted">{opt}</div>',
                                unsafe_allow_html=True,
                            )
                        else:
                            if st.button(
                                opt,
                                key=f"q_{idx}_opt_{opt_idx}",
                                use_container_width=True,
                            ):
                                st.session_state.setdefault("quiz_attempts", {}).setdefault(idx, []).append(opt)
                                st.rerun()

            with st.expander("Show / Hide Answer Key"):
                for idx, item in enumerate(quiz_items, start=1):
                    st.markdown(
                        f'<div style="display:flex; align-items:center; gap:0.5rem; margin-bottom:0.35rem;">'
                        f'{ICON_CORRECT_3D}<span><b>{idx}.</b> {item.get("answer", "")}</span></div>',
                        unsafe_allow_html=True,
                    )

        elif st.session_state.get("quiz_error"):
            st.markdown(st.session_state["quiz_error"])