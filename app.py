"""
Salesforce Deck Builder — Streamlit UI
"""

import os
from io import BytesIO
from typing import Optional

import streamlit as st

from ai_structurer import structure_content
from deck_builder import build_deck
from asset_manager import asset_summary, get_logo, list_assets, save_uploaded_asset


def _get_api_key() -> str:
    """Return API key: Streamlit secrets → env var → devbar helper → empty."""
    # 1. Streamlit secrets
    try:
        k = st.secrets.get("ANTHROPIC_API_KEY", "")
        if k:
            return k
    except Exception:
        pass
    # 2. Env var
    k = os.environ.get("ANTHROPIC_API_KEY", "")
    if k:
        return k
    # 3. Salesforce devbar apiKeyHelper
    try:
        import subprocess
        result = subprocess.run(
            ["/Applications/devbar.app/Contents/MacOS/devbar", "auth", "claude"],
            capture_output=True, text=True, timeout=5,
        )
        k = result.stdout.strip()
        if k:
            return k
    except Exception:
        pass
    return ""

# ── Page config ───────────────────────────────────────────────────────────────

st.set_page_config(
    page_title="Salesforce Deck Builder",
    page_icon="⚡",
    layout="wide",
)

# ── Brand CSS ─────────────────────────────────────────────────────────────────

st.markdown("""
<style>
/* ── Base ── */
html, body, [data-testid="stAppViewContainer"] {
    background: #EAF5FE !important;
}
.main .block-container {
    padding: 0 !important;
    max-width: 100% !important;
}

/* ── Sidebar ── */
[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #001E5B 0%, #022AC0 100%) !important;
    border-right: 1px solid #022AC0;
}
[data-testid="stSidebar"] * { color: #FFFFFF !important; }
[data-testid="stSidebar"] h2 { color: #00B3FF !important; font-size: 1.1rem !important; }
[data-testid="stSidebar"] h3 { color: #90D0FE !important; font-size: 0.85rem !important; letter-spacing: 0.08em; text-transform: uppercase; }
[data-testid="stSidebar"] label { color: #CFE9FE !important; font-size: 0.82rem !important; font-weight: 600 !important; }
[data-testid="stSidebar"] .stSelectbox > div > div,
[data-testid="stSidebar"] .stTextInput > div > div > input {
    background: rgba(255,255,255,0.1) !important;
    border: 1px solid rgba(255,255,255,0.2) !important;
    color: #FFFFFF !important;
    border-radius: 6px !important;
}
[data-testid="stSidebar"] .stRadio label { font-size: 0.82rem !important; }
[data-testid="stSidebar"] hr { border-color: rgba(255,255,255,0.15) !important; }
[data-testid="stSidebar"] [data-testid="stSlider"] div[data-baseweb="slider"] div {
    background: #066AFE !important;
}

/* ── Tabs ── */
[data-testid="stTabs"] [data-baseweb="tab-list"] {
    background: transparent !important;
    border-bottom: 2px solid #90D0FE !important;
    padding: 0 2rem;
    gap: 0;
}
[data-testid="stTabs"] [data-baseweb="tab"] {
    background: transparent !important;
    color: #59575C !important;
    font-weight: 600 !important;
    font-size: 0.9rem !important;
    padding: 0.75rem 1.5rem !important;
    border-bottom: 3px solid transparent !important;
    margin-bottom: -2px !important;
}
[data-testid="stTabs"] [aria-selected="true"] {
    color: #001E5B !important;
    border-bottom: 3px solid #066AFE !important;
    background: transparent !important;
}
[data-testid="stTabs"] [data-baseweb="tab-panel"] {
    background: transparent !important;
    padding: 0 !important;
}

/* ── Buttons ── */
.stButton > button[kind="primary"] {
    background: linear-gradient(135deg, #066AFE 0%, #022AC0 100%) !important;
    color: #FFFFFF !important;
    border: none !important;
    font-weight: 700 !important;
    font-size: 1rem !important;
    border-radius: 8px !important;
    padding: 0.65rem 2rem !important;
    box-shadow: 0 4px 14px rgba(6,106,254,0.35) !important;
    transition: all 0.2s ease !important;
    letter-spacing: 0.01em !important;
}
.stButton > button[kind="primary"]:hover {
    background: linear-gradient(135deg, #022AC0 0%, #001E5B 100%) !important;
    box-shadow: 0 6px 20px rgba(6,106,254,0.5) !important;
    transform: translateY(-1px) !important;
}
.stDownloadButton > button {
    background: linear-gradient(135deg, #066AFE 0%, #022AC0 100%) !important;
    color: #FFFFFF !important;
    border: none !important;
    font-weight: 700 !important;
    font-size: 1rem !important;
    border-radius: 8px !important;
    padding: 0.65rem 2rem !important;
    box-shadow: 0 4px 14px rgba(6,106,254,0.35) !important;
    width: 100%;
}

/* ── File uploader ── */
[data-testid="stFileUploader"] {
    background: #FFFFFF !important;
    border: 2px dashed #90D0FE !important;
    border-radius: 12px !important;
    padding: 0.5rem !important;
    transition: border-color 0.2s;
}
[data-testid="stFileUploader"]:hover {
    border-color: #066AFE !important;
}
[data-testid="stFileUploader"] label { color: #001E5B !important; font-weight: 600 !important; }

/* ── Text area ── */
.stTextArea textarea {
    background: #FFFFFF !important;
    border: 1.5px solid #90D0FE !important;
    border-radius: 10px !important;
    color: #001E5B !important;
    font-size: 0.9rem !important;
    transition: border-color 0.2s;
}
.stTextArea textarea:focus {
    border-color: #066AFE !important;
    box-shadow: 0 0 0 3px rgba(6,106,254,0.12) !important;
}
.stTextArea label { color: #001E5B !important; font-weight: 600 !important; }

/* ── Expander (slide preview cards) ── */
[data-testid="stExpander"] {
    background: #FFFFFF !important;
    border: 1px solid #EAF5FE !important;
    border-radius: 10px !important;
    box-shadow: 0 1px 6px rgba(0,30,91,0.06) !important;
    margin-bottom: 0.5rem !important;
    overflow: hidden;
}
[data-testid="stExpander"] summary {
    background: #FFFFFF !important;
    color: #001E5B !important;
    font-weight: 600 !important;
    font-size: 0.88rem !important;
    padding: 0.75rem 1rem !important;
    border-radius: 10px !important;
}
[data-testid="stExpander"] summary:hover {
    background: #EAF5FE !important;
}

/* ── Success / info ── */
[data-testid="stAlert"] { border-radius: 10px !important; }

/* ── Custom components ── */
.stat-value { font-size: 2.2rem; font-weight: 700; color: #001E5B; line-height: 1.1; }
.stat-label { font-size: 0.95rem; font-weight: 600; color: #000; margin-top: 0.25rem; }
.stat-detail { font-size: 0.8rem; color: #59575C; margin-top: 0.15rem; }
.stat-card {
    background: #EAF5FE; border-radius: 8px;
    padding: 1rem 0.75rem; text-align: center;
    border-top: 4px solid #066AFE;
}
.chip-ok {
    display: inline-block; background: #d4edda; color: #155724;
    border-radius: 12px; padding: 2px 10px; font-size: 0.82rem;
    font-weight: 600; margin-right: 6px;
}
.chip-warn {
    display: inline-block; background: #fff3cd; color: #856404;
    border-radius: 12px; padding: 2px 10px; font-size: 0.82rem;
    font-weight: 600; margin-right: 6px;
}
.icon-badge {
    display: inline-block; background: #EAF5FE; color: #066AFE;
    border-radius: 10px; padding: 1px 8px; font-size: 0.78rem;
    font-weight: 600; margin-left: 6px; vertical-align: middle;
}
.slide-type-badge {
    display: inline-block;
    font-size: 0.72rem; font-weight: 700; letter-spacing: 0.06em;
    text-transform: uppercase; padding: 2px 8px; border-radius: 4px;
    margin-right: 6px; vertical-align: middle;
}
.badge-title        { background: #001E5B; color: #fff; }
.badge-content      { background: #EAF5FE; color: #001E5B; }
.badge-stats        { background: #066AFE; color: #fff; }
.badge-two_column   { background: #022AC0; color: #fff; }
.badge-section_divider { background: #00B3FF; color: #fff; }
.badge-quote        { background: #90D0FE; color: #001E5B; }
</style>
""", unsafe_allow_html=True)

# ── File extraction helpers ───────────────────────────────────────────────────

def _extract_text_from_pdf(file_bytes: bytes) -> str:
    try:
        from pypdf import PdfReader
        reader = PdfReader(BytesIO(file_bytes))
        pages = []
        for page in reader.pages:
            text = page.extract_text()
            if text:
                pages.append(text.strip())
        return "\n\n".join(pages)
    except Exception as e:
        return f"[PDF extraction error: {e}]"


def _extract_text_from_pptx(file_bytes: bytes) -> str:
    try:
        from pptx import Presentation
        prs = Presentation(BytesIO(file_bytes))
        slides_text = []
        for i, slide in enumerate(prs.slides, 1):
            parts = [f"--- Slide {i} ---"]
            for shape in slide.shapes:
                if shape.has_text_frame:
                    for para in shape.text_frame.paragraphs:
                        text = para.text.strip()
                        if text:
                            parts.append(text)
            if len(parts) > 1:
                slides_text.append("\n".join(parts))
        return "\n\n".join(slides_text)
    except Exception as e:
        return f"[PPTX extraction error: {e}]"


def extract_content_from_file(uploaded_file) -> Optional[str]:
    name = uploaded_file.name.lower()
    file_bytes = uploaded_file.read()
    if name.endswith(".pdf"):
        return _extract_text_from_pdf(file_bytes)
    elif name.endswith((".pptx", ".ppt")):
        return _extract_text_from_pptx(file_bytes)
    else:
        try:
            return file_bytes.decode("utf-8", errors="replace")
        except Exception:
            return None


# ── Sidebar ───────────────────────────────────────────────────────────────────

with st.sidebar:
    st.markdown("## ⚡ Deck Builder")

    api_key = _get_api_key()
    if api_key:
        st.markdown(
            "<span style='color:#04E1CB;font-size:0.82rem;'>API key loaded ✓</span>",
            unsafe_allow_html=True,
        )
    else:
        api_key = st.text_input(
            "Anthropic API Key",
            type="password",
            placeholder="sk-...",
            help="Paste your key if auto-detection failed.",
        )

    st.divider()
    st.markdown("### Deck Options")

    deck_type = st.selectbox("Deck Type", options=[
        "Sales Call Transcript",
        "Discovery Call Notes",
        "Rough Notes / Bullets",
        "QBR / Executive Business Review",
        "Follow-Up After Discovery",
        "Existing Deck — Rebrand & Tighten",
    ])
    audience = st.selectbox("Audience", options=[
        "VP / C-Suite (exec-friendly)",
        "Technical / IT audience",
        "Business Champion (mid-level)",
    ])
    theme = st.selectbox("Theme", options=[
        "Classic Navy",
        "Sky Blue Accent",
        "Clean White + Accent Bar",
    ])
    max_slides = st.slider("Max Slides", min_value=5, max_value=15, value=8, step=1)

    export_format = st.radio(
        "Export For",
        options=["PowerPoint", "Google Slides"],
        help="Google Slides mode uses solid fills so gradients import cleanly.",
    )
    compat_mode = export_format == "Google Slides"

    st.divider()
    st.markdown("### Brand Assets")
    try:
        summary = asset_summary()
        for category, files in summary.items():
            count = len(files)
            label = category.replace("_", " ")
            chip_class = "chip-ok" if count > 0 else "chip-warn"
            chip_text = f"{count} {label} ✓" if count > 0 else f"0 {label}"
            st.markdown(f'<span class="{chip_class}">{chip_text}</span>', unsafe_allow_html=True)
    except Exception as e:
        st.caption(f"Could not load asset summary: {e}")

# ── Main tabs ─────────────────────────────────────────────────────────────────

tab1, tab2 = st.tabs(["  ⚡  Build Deck  ", "  🗂  Asset Library  "])

# ═══════════════════════════════════════════════════════════════════════════════
# TAB 1 — BUILD DECK
# ═══════════════════════════════════════════════════════════════════════════════

with tab1:

    # ── Hero banner ───────────────────────────────────────────────────────────
    st.markdown("""
    <div style="
        background: linear-gradient(135deg, #001E5B 0%, #022AC0 45%, #066AFE 80%, #00B3FF 100%);
        padding: 2.5rem 2.5rem 2rem;
        margin: 0 0 0 0;
    ">
        <div style="display:flex; align-items:center; gap: 0.75rem; margin-bottom: 0.5rem;">
            <span style="font-size:1.8rem;">⚡</span>
            <span style="
                font-size: 1.75rem; font-weight: 800;
                color: #FFFFFF; letter-spacing: -0.02em; line-height: 1;
            ">Salesforce Deck Builder</span>
        </div>
        <p style="
            color: #90D0FE; font-size: 1rem; margin: 0;
            font-weight: 400; max-width: 560px;
        ">Drop in a transcript, notes, PDF, or PPTX — Claude structures it into
        a fully editable, Salesforce-branded PowerPoint in seconds.</p>
    </div>
    """, unsafe_allow_html=True)

    # ── Input card ────────────────────────────────────────────────────────────
    st.markdown("""
    <div style="
        background: #FFFFFF;
        border-radius: 0 0 16px 16px;
        padding: 2rem 2.5rem 1.5rem;
        margin-bottom: 1.5rem;
        box-shadow: 0 4px 24px rgba(0,30,91,0.08);
    ">
    """, unsafe_allow_html=True)

    col_file, col_logo = st.columns([3, 1])
    with col_file:
        input_file = st.file_uploader(
            "Drop a file or click to upload",
            type=["txt", "pdf", "pptx", "ppt", "md"],
            help="Transcripts, notes, existing decks — text extracted automatically.",
            label_visibility="visible",
        )
    with col_logo:
        logo_file = st.file_uploader(
            "Logo override (optional)",
            type=["png", "jpg", "jpeg"],
            key="logo_upload",
            help="Replaces the saved Salesforce logo for this session.",
        )

    extracted_content: Optional[str] = None
    if input_file is not None:
        extracted_content = extract_content_from_file(input_file)
        if extracted_content:
            st.success(f"Extracted **{len(extracted_content):,} characters** from `{input_file.name}`")
            with st.expander("Preview extracted text"):
                st.text(extracted_content[:3000] + ("…" if len(extracted_content) > 3000 else ""))

    text_content = st.text_area(
        "Or paste your content here",
        height=200,
        placeholder=(
            "Paste a transcript, discovery notes, bullets, QBR data, or anything. "
            "Claude figures out the structure.\n\n"
            "Example: paste the full Gong/Zoom transcript and any ROI numbers you want on a stats slide."
        ),
        disabled=(extracted_content is not None),
    )

    final_content = extracted_content if extracted_content else text_content

    st.markdown("</div>", unsafe_allow_html=True)

    # ── Generate button ───────────────────────────────────────────────────────
    col_btn, col_space = st.columns([1, 3])
    with col_btn:
        generate_clicked = st.button("Generate Deck", type="primary", use_container_width=True)

    if generate_clicked:
        if not api_key:
            st.error("API key required. Enter it in the sidebar or set ANTHROPIC_API_KEY.")
            st.stop()
        if not final_content or not final_content.strip():
            st.error("Upload a file or paste content before generating.")
            st.stop()

        # ── Live streaming progress ───────────────────────────────────────────
        with st.status("Building your deck…", expanded=True) as build_status:
            st.write("**Analyzing context** — reading your content and identifying key themes…")

            char_counter = st.empty()
            chars = [0]

            def _on_chunk(text: str):
                chars[0] += len(text)
                # Phase labels based on how much has been written
                if chars[0] < 200:
                    phase = "Developing slide structure…"
                elif chars[0] < 800:
                    phase = "Writing slide titles and bullets…"
                elif chars[0] < 2000:
                    phase = "Adding speaker notes and icons…"
                else:
                    phase = "Finalizing deck content…"
                bar_pct = min(int(chars[0] / 40), 100)
                bar_filled = "█" * (bar_pct // 5)
                bar_empty  = "░" * (20 - bar_pct // 5)
                char_counter.markdown(
                    f"**{phase}**  \n"
                    f"`{bar_filled}{bar_empty}` {bar_pct}%",
                )

            try:
                slide_data = structure_content(
                    content=final_content,
                    deck_type=deck_type,
                    audience=audience,
                    max_slides=max_slides,
                    api_key=api_key,
                    on_chunk=_on_chunk,
                )
                char_counter.empty()
                st.write("**Building PowerPoint** — placing icons, gradients, and layouts…")
                logo_bytes = logo_file.read() if logo_file is not None else None
                pptx_bytes = build_deck(slide_data, logo_bytes, theme, compat_mode=compat_mode)

                st.session_state["slide_data"] = slide_data
                st.session_state["theme"] = theme
                st.session_state["compat_mode"] = compat_mode
                st.session_state["pptx_bytes"] = pptx_bytes
                build_status.update(label="Deck ready!", state="complete", expanded=False)
            except Exception as e:
                build_status.update(label="Error", state="error", expanded=True)
                st.error(f"{e}")
                st.stop()

    # ── Preview + download ────────────────────────────────────────────────────
    if "slide_data" in st.session_state:
        slide_data = st.session_state["slide_data"]
        saved_theme = st.session_state.get("theme", theme)
        slides = slide_data.get("slides", [])
        customer_name = slide_data.get("customer_name", "Prospect")

        BADGE_COLORS = {
            "title":           ("badge-title",           "Cover"),
            "content":         ("badge-content",         "Bullets"),
            "stats":           ("badge-stats",           "Stats"),
            "two_column":      ("badge-two_column",      "2-Col"),
            "section_divider": ("badge-section_divider", "Divider"),
            "quote":           ("badge-quote",           "Quote"),
        }

        st.markdown(f"""
        <div style="
            display: flex; align-items: center; justify-content: space-between;
            padding: 1rem 0 0.5rem;
            border-top: 2px solid #EAF5FE;
            margin-top: 0.5rem;
        ">
            <div>
                <span style="font-size:1.1rem; font-weight:800; color:#001E5B;">{customer_name}</span>
                <span style="color:#59575C; font-size:0.9rem; margin-left:0.5rem;">— {len(slides)} slides · {saved_theme}</span>
            </div>
        </div>
        """, unsafe_allow_html=True)

        for i, slide in enumerate(slides):
            slide_type = slide.get("type", "content")
            slide_title = slide.get("title", f"Slide {i + 1}")
            icon_name = slide.get("product_icon", "")
            badge_class, badge_label = BADGE_COLORS.get(slide_type, ("badge-content", slide_type))

            icon_html = f'<span class="icon-badge">⬡ {icon_name}</span>' if icon_name else ""
            label_html = (
                f'<span class="slide-type-badge {badge_class}">{badge_label}</span>'
                f'<span style="color:#001E5B; font-weight:600;">{slide_title}</span>'
                f'{icon_html}'
            )

            with st.expander(f"Slide {i+1}  —  {badge_label}  {slide_title}", expanded=(i == 0)):
                if icon_name:
                    st.markdown(f'<span class="icon-badge">⬡ {icon_name}</span>', unsafe_allow_html=True)

                if slide_type in ("title", "section_divider"):
                    subtitle = slide.get("subtitle", "")
                    if subtitle:
                        st.caption(subtitle)

                elif slide_type == "content":
                    for b in slide.get("bullets", []):
                        st.markdown(f"• {b}")

                elif slide_type == "stats":
                    stats = slide.get("stats", [])
                    cols = st.columns(3)
                    for j, stat in enumerate(stats[:3]):
                        with cols[j]:
                            st.markdown(
                                f"""<div class="stat-card">
                                    <div class="stat-value">{stat.get('value','—')}</div>
                                    <div class="stat-label">{stat.get('label','')}</div>
                                    <div class="stat-detail">{stat.get('detail','')}</div>
                                </div>""",
                                unsafe_allow_html=True,
                            )

                elif slide_type == "two_column":
                    col_l, col_r = st.columns(2)
                    with col_l:
                        st.markdown(f"**{slide.get('left_heading','Left')}**")
                        for b in slide.get("left_bullets", []):
                            st.markdown(f"• {b}")
                    with col_r:
                        st.markdown(f"**{slide.get('right_heading','Right')}**")
                        for b in slide.get("right_bullets", []):
                            st.markdown(f"• {b}")

                elif slide_type == "quote":
                    st.info(f'"{slide.get("quote","")}"  \n— {slide.get("attribution","")}')

                if slide.get("speaker_notes"):
                    st.caption(f"🎙 {slide['speaker_notes']}")

        if "pptx_bytes" in st.session_state and st.session_state["pptx_bytes"]:
            fname = f"{customer_name.replace(' ','_')}_Salesforce_Deck.pptx"
            st.markdown("<div style='margin-top:0.75rem;'>", unsafe_allow_html=True)
            st.download_button(
                label="⬇  Download PowerPoint",
                data=st.session_state["pptx_bytes"],
                file_name=fname,
                mime="application/vnd.openxmlformats-officedocument.presentationml.presentation",
                type="primary",
                use_container_width=False,
            )
            st.markdown("</div>", unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════════════════════════════
# TAB 2 — ASSET LIBRARY
# ═══════════════════════════════════════════════════════════════════════════════

with tab2:
    st.markdown("""
    <div style="
        background: linear-gradient(135deg, #001E5B 0%, #022AC0 60%, #066AFE 100%);
        padding: 2rem 2.5rem 1.5rem; margin-bottom: 1.5rem;
    ">
        <span style="font-size:1.3rem; font-weight:800; color:#FFFFFF;">🗂 Asset Library</span>
        <p style="color:#90D0FE; font-size:0.9rem; margin:0.4rem 0 0;">
        Files committed to <code style="color:#EAF5FE;">brand_assets/</code> persist on Streamlit Cloud.
        Session uploads are lost on restart — commit to git for permanent storage.
        </p>
    </div>
    """, unsafe_allow_html=True)

    CATEGORIES = ["logos", "product_icons", "backgrounds", "images"]
    for category in CATEGORIES:
        st.subheader(category.replace("_", " ").title())
        existing = list_assets(category)
        if existing:
            st.code("  ".join(existing), language=None)
        else:
            st.caption("None yet.")
        uploaded = st.file_uploader(
            f"Add a file to {category}/",
            type=["png", "jpg", "jpeg", "svg"],
            key=f"upload_{category}",
        )
        if uploaded is not None:
            try:
                save_uploaded_asset(uploaded.read(), category, uploaded.name)
                st.success(f"Saved {uploaded.name} to brand_assets/{category}/")
            except Exception as e:
                st.error(f"Upload failed: {e}")
        st.markdown("---")
