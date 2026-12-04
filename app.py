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

# ── Page config ───────────────────────────────────────────────────────────────

st.set_page_config(
    page_title="Salesforce Deck Builder",
    page_icon="⚡",
    layout="wide",
)

# ── Brand CSS ─────────────────────────────────────────────────────────────────

st.markdown(
    """
    <style>
    [data-testid="stSidebar"] {
        background-color: #001E5B !important;
    }
    [data-testid="stSidebar"] * {
        color: #FFFFFF !important;
    }
    [data-testid="stSidebar"] .stSelectbox label,
    [data-testid="stSidebar"] .stSlider label,
    [data-testid="stSidebar"] .stTextInput label {
        color: #CFE9FE !important;
        font-weight: 600;
    }
    [data-testid="stSidebar"] h2,
    [data-testid="stSidebar"] h3 {
        color: #00B3FF !important;
    }
    .main .block-container {
        background-color: #FFFFFF;
        padding-top: 1.5rem;
    }
    .stButton > button[kind="primary"] {
        background-color: #066AFE !important;
        color: #FFFFFF !important;
        border: none !important;
        font-weight: 700;
        border-radius: 4px;
    }
    .stButton > button[kind="primary"]:hover {
        background-color: #022AC0 !important;
    }
    .stat-value { font-size: 2.2rem; font-weight: 700; color: #001E5B; line-height: 1.1; }
    .stat-label { font-size: 0.95rem; font-weight: 600; color: #000000; margin-top: 0.25rem; }
    .stat-detail { font-size: 0.8rem; color: #59575C; margin-top: 0.15rem; }
    .stat-card {
        background: #EAF5FE; border-radius: 6px;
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
    </style>
    """,
    unsafe_allow_html=True,
)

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
    """Return text content from an uploaded file, or None on failure."""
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

    # API key: Streamlit secrets → env var → manual entry
    _secret_key = ""
    try:
        _secret_key = st.secrets.get("ANTHROPIC_API_KEY", "")
    except Exception:
        pass
    auto_key = _secret_key or os.environ.get("ANTHROPIC_API_KEY", "")
    if auto_key:
        api_key = auto_key
        st.markdown(
            "<span style='color:#04E1CB;font-size:0.85rem;'>API key loaded ✓</span>",
            unsafe_allow_html=True,
        )
    else:
        api_key = st.text_input(
            "Anthropic API Key",
            type="password",
            placeholder="sk-ant-...",
            help="Set ANTHROPIC_API_KEY in Streamlit secrets or as an env var.",
        )

    st.divider()

    st.markdown("### Deck Options")
    deck_type = st.selectbox(
        "Deck Type",
        options=[
            "Sales Call Transcript",
            "Discovery Call Notes",
            "Rough Notes / Bullets",
            "QBR / Executive Business Review",
            "Follow-Up After Discovery",
            "Existing Deck — Rebrand & Tighten",
        ],
    )
    audience = st.selectbox(
        "Audience",
        options=[
            "VP / C-Suite (exec-friendly)",
            "Technical / IT audience",
            "Business Champion (mid-level)",
        ],
    )
    theme = st.selectbox(
        "Theme",
        options=[
            "Classic Navy",
            "Sky Blue Accent",
            "Clean White + Accent Bar",
        ],
    )
    max_slides = st.slider("Max Slides", min_value=5, max_value=15, value=8, step=1)

    export_format = st.radio(
        "Export For",
        options=["PowerPoint", "Google Slides"],
        help=(
            "PowerPoint: full gradients, richest look.\n"
            "Google Slides: solid color backgrounds — imports cleanly with no flattening."
        ),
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

tab1, tab2 = st.tabs(["Build Deck", "Asset Library"])

# ═══════════════════════════════════════════════════════════════════════════════
# TAB 1 — BUILD DECK
# ═══════════════════════════════════════════════════════════════════════════════

with tab1:
    st.markdown(
        "<h2 style='color:#001E5B;margin-top:0;'>Build Your Deck</h2>",
        unsafe_allow_html=True,
    )

    col_input, col_logo = st.columns([3, 1])

    with col_input:
        # File upload OR text paste
        input_file = st.file_uploader(
            "Drop in a file (transcript, notes, PDF, PPTX) — or paste content below",
            type=["txt", "pdf", "pptx", "ppt", "md"],
            help="Upload a transcript, notes doc, existing deck PDF, or PPTX. Text will be extracted automatically.",
        )

    with col_logo:
        logo_file = st.file_uploader(
            "Logo (optional)",
            type=["png", "jpg", "jpeg"],
            help="Overrides the saved logo for this session. Leave blank to use the saved Salesforce logo.",
            key="logo_upload",
        )

    # Extracted content notice
    extracted_content: Optional[str] = None
    if input_file is not None:
        extracted_content = extract_content_from_file(input_file)
        if extracted_content:
            st.success(f"Extracted {len(extracted_content):,} characters from **{input_file.name}**")
            with st.expander("Preview extracted content"):
                st.text(extracted_content[:3000] + ("..." if len(extracted_content) > 3000 else ""))

    content_placeholder = (
        "Paste a sales call transcript, discovery notes, rough bullets, QBR data, or any raw content. "
        "Claude will structure it into a Salesforce-branded slide deck.\n\n"
        "Example: paste the full transcript from your Gong or Zoom recording, "
        "or drop in your pre-call notes and any ROI numbers you want to highlight."
    )
    text_content = st.text_area(
        "Or paste content here",
        height=220,
        placeholder=content_placeholder,
        disabled=(extracted_content is not None),
        value="" if extracted_content is None else "",
    )

    # Resolve final content (file wins over text box)
    final_content = extracted_content if extracted_content else text_content

    generate_clicked = st.button("Generate Deck", type="primary")

    if generate_clicked:
        if not api_key:
            st.error("API key required. Enter it in the sidebar or set ANTHROPIC_API_KEY.")
            st.stop()
        if not final_content or not final_content.strip():
            st.error("Please upload a file or paste content before generating.")
            st.stop()

        # Step 1 — Structure with Claude
        with st.spinner("Claude is reading your content and planning slides..."):
            try:
                slide_data = structure_content(
                    content=final_content,
                    deck_type=deck_type,
                    audience=audience,
                    max_slides=max_slides,
                    api_key=api_key,
                )
                st.session_state["slide_data"] = slide_data
                st.session_state["theme"] = theme
                st.session_state["compat_mode"] = compat_mode
            except Exception as e:
                st.error(f"Claude returned an error: {e}")
                st.stop()

    # Render preview + download if slide_data is in session state
    if "slide_data" in st.session_state:
        slide_data = st.session_state["slide_data"]
        saved_theme = st.session_state.get("theme", theme)
        slides = slide_data.get("slides", [])
        customer_name = slide_data.get("customer_name", "Prospect")

        st.markdown("---")
        st.markdown(
            f"<h3 style='color:#001E5B;'>{customer_name} — {len(slides)} slides</h3>",
            unsafe_allow_html=True,
        )

        for i, slide in enumerate(slides):
            slide_type = slide.get("type", "content")
            slide_title = slide.get("title", f"Slide {i + 1}")
            icon_name = slide.get("product_icon", "")

            icon_badge = (
                f'<span class="icon-badge">⬡ {icon_name}</span>' if icon_name else ""
            )

            if slide_type == "quote":
                label = f"[QUOTE] {slide.get('quote', '')[:60]}..."
            else:
                label = f"[{slide_type.upper().replace('_', ' ')}] {slide_title}"

            with st.expander(label, expanded=(i == 0)):
                if icon_name:
                    st.markdown(
                        f'<span class="icon-badge">⬡ {icon_name} icon</span>',
                        unsafe_allow_html=True,
                    )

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
                                    <div class="stat-value">{stat.get('value', '—')}</div>
                                    <div class="stat-label">{stat.get('label', '')}</div>
                                    <div class="stat-detail">{stat.get('detail', '')}</div>
                                </div>""",
                                unsafe_allow_html=True,
                            )

                elif slide_type == "two_column":
                    col_left, col_right = st.columns(2)
                    with col_left:
                        st.markdown(f"**{slide.get('left_heading', 'Left')}**")
                        for b in slide.get("left_bullets", []):
                            st.markdown(f"• {b}")
                    with col_right:
                        st.markdown(f"**{slide.get('right_heading', 'Right')}**")
                        for b in slide.get("right_bullets", []):
                            st.markdown(f"• {b}")

                elif slide_type == "quote":
                    quote_text = slide.get("quote", "")
                    attribution = slide.get("attribution", "")
                    st.info(f'"{quote_text}"\n\n— {attribution}' if attribution else f'"{quote_text}"')

                speaker_notes = slide.get("speaker_notes", "")
                if speaker_notes:
                    st.caption(f"Speaker note: {speaker_notes}")

    if generate_clicked and "slide_data" in st.session_state:
        # Step 2 — Build the .pptx
        with st.spinner("Building your PowerPoint..."):
            try:
                logo_bytes = logo_file.read() if logo_file is not None else None
                saved_compat = st.session_state.get("compat_mode", False)
                pptx_bytes = build_deck(slide_data, logo_bytes, saved_theme, compat_mode=saved_compat)
                st.session_state["pptx_bytes"] = pptx_bytes
            except Exception as e:
                st.error(f"Deck build failed: {e}")
                st.stop()

        st.success("Your deck is ready!")

    if "pptx_bytes" in st.session_state and st.session_state["pptx_bytes"]:
        customer_name = st.session_state.get("slide_data", {}).get("customer_name", "Prospect")
        filename = f"{customer_name.replace(' ', '_')}_Salesforce_Deck.pptx"
        st.download_button(
            label="Download PowerPoint",
            data=st.session_state["pptx_bytes"],
            file_name=filename,
            mime="application/vnd.openxmlformats-officedocument.presentationml.presentation",
            type="primary",
        )

# ═══════════════════════════════════════════════════════════════════════════════
# TAB 2 — ASSET LIBRARY
# ═══════════════════════════════════════════════════════════════════════════════

with tab2:
    st.markdown(
        "<h2 style='color:#001E5B;margin-top:0;'>Asset Library</h2>",
        unsafe_allow_html=True,
    )
    st.info(
        "Files committed to brand_assets/ persist on Streamlit Cloud. "
        "Session uploads are written to disk but will be lost on the next restart. "
        "For permanent assets, commit the file to git after uploading."
    )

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
