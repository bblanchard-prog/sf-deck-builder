"""
Builds Salesforce-branded .pptx matching the 2026 Corporate Brand Guide.

Brand reference: 2026 Salesforce Official Brand Guide (brand.salesforce.com)
  Slide:    20" × 11.25"  (16:9)
  Fonts:    Avant Garde Demi SFDC (headings) / Salesforce Sans (body) → Arial fallback

  Cloud Blue (digital-native primary):
    #EAF5FE Cloud Blue 95 · #90D0FE Cloud Blue 80 · #00B3FF Cloud Blue 68
  Electric Blue (bold/interactive):
    #066AFE Electric Blue 50 · #022AC0 Electric Blue 30 · #001E5B Electric Blue 15
  Secondary:
    #04E1CB Teal 80 · #FCC003 Yellow 80 · #FF538A Pink 60 · #D17DFE Violet 65

  Sizes:    54pt cover title · 30pt section title · 26pt subtitle
            22pt body · 18pt/14pt caption/footer
  Margins:  0.94" left/top · 18.12" content width · footer at 10.51"

Slide types:
  title          — Cover with optional logo
  content        — Bullet list (up to 5 bullets)
  stats          — 3 big-number metric cards
  two_column     — Side-by-side comparison
  section_divider — Segue / transition between topics
  quote          — Customer or analyst quote callout
"""

from io import BytesIO
from typing import Optional

from lxml import etree as _etree
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt

# Lazy imports — asset_manager lives in the same package
def _load_logo(variant: str) -> Optional[bytes]:
    try:
        from asset_manager import get_logo
        return get_logo(variant)
    except Exception:
        return None


def _get_icon(name: str) -> Optional[bytes]:
    if not name:
        return None
    try:
        from asset_manager import get_product_icon
        return get_product_icon(name)
    except Exception:
        return None

# ── Dimensions ────────────────────────────────────────────────────────────────
W  = Inches(20.0)
H  = Inches(11.25)
LM = Inches(0.94)   # left margin
TM = Inches(0.92)   # top margin
CW = Inches(18.12)  # content width
FT = Inches(10.51)  # footer top

# ── Brand colors (2026 Official Brand Guide) ──────────────────────────────────
# Cloud Blue — digital-native primary scale (use as backgrounds + hero moments)
CB_95 = RGBColor(0xEA, 0xF5, 0xFE)   # #EAF5FE — Cloud Blue 95  (lightest bg)
CB_80 = RGBColor(0x90, 0xD0, 0xFE)   # #90D0FE — Cloud Blue 80
CB_68 = RGBColor(0x00, 0xB3, 0xFF)   # #00B3FF — Cloud Blue 68  (digital primary)

# Electric Blue — bold/interactive scale
EB_50 = RGBColor(0x06, 0x6A, 0xFE)   # #066AFE — Electric Blue 50  (CTA)
EB_30 = RGBColor(0x02, 0x2A, 0xC0)   # #022AC0 — Electric Blue 30
EB_15 = RGBColor(0x00, 0x1E, 0x5B)   # #001E5B — Electric Blue 15  (deepest navy)

# Secondary palette — 80/20 rule: use max 20% of design
SF_TEAL   = RGBColor(0x04, 0xE1, 0xCB)  # #04E1CB — Teal 80
SF_YELLOW = RGBColor(0xFC, 0xC0, 0x03)  # #FCC003 — Yellow 80
SF_PINK   = RGBColor(0xFF, 0x53, 0x8A)  # #FF538A — Pink 60
SF_VIOLET = RGBColor(0xD1, 0x7D, 0xFE)  # #D17DFE — Violet 65

# Neutrals
SF_WHITE = RGBColor(0xFF, 0xFF, 0xFF)
SF_BLACK = RGBColor(0x00, 0x00, 0x00)
SF_TEXT  = RGBColor(0x59, 0x57, 0x5C)  # #59575C — body text
SF_GRAY  = RGBColor(0xB7, 0xB7, 0xB7)  # #B7B7B7 — captions/footer

# Semantic aliases used throughout slide builders
SF_NAVY       = EB_15   # Electric Blue 15 — primary dark navy
SF_BLUE_DARK  = EB_30   # Electric Blue 30
SF_BLUE_LINK  = EB_50   # Electric Blue 50 — CTA/interactive
SF_BLUE_SKY   = CB_68   # Cloud Blue 68 — digital-native Cloud Blue
SF_BLUE_LIGHT = CB_95   # Cloud Blue 95 — slide/content backgrounds

# ── Official gradient stops (vertical, top→bottom) ────────────────────────────
# Source: 2026 Salesforce Brand Guide SVG gradient definitions
GRAD_EVENING = [(0.0, '001E5B'), (0.352, '022AC0'), (0.75, '066AFE'), (1.0, '00B3FF')]
GRAD_DUSK    = [(0.0, '066AFE'), (0.4,   '00B3FF'), (0.75, '90D0FE'), (1.0, 'EAF5FE')]
GRAD_MIDDAY  = [(0.0, '00B3FF'), (0.5,   '90D0FE'), (1.0,  'EAF5FE')]
GRAD_MORNING = [(0.0, '90D0FE'), (0.75,  'EAF5FE'), (1.0,  'EAF5FE')]

# ── Themes ────────────────────────────────────────────────────────────────────
THEMES: dict[str, dict] = {
    "Classic Navy": {
        "cover_bg":         SF_NAVY,
        "cover_gradient":   GRAD_EVENING,   # EB15→EB30→EB50→CB68 (corporate template)
        "logo_variant":     "salesforce_white",
        "cover_title":      SF_WHITE,
        "cover_subtitle":   SF_BLUE_SKY,
        "cover_meta":       SF_BLUE_LIGHT,
        "content_bg":       SF_BLUE_LIGHT,
        "title_color":      SF_NAVY,
        "accent":           SF_BLUE_LINK,
        "divider_bg":       SF_NAVY,
        "divider_gradient": GRAD_EVENING,
        "divider_text":     SF_WHITE,
        "divider_sub":      SF_BLUE_SKY,
        "stat_value":       SF_NAVY,
        "stat_label":       SF_BLACK,
        "stat_detail":      SF_TEXT,
        "col_left_bg":      SF_NAVY,
        "col_right_bg":     SF_BLUE_LINK,
        "col_text":         SF_WHITE,
        "quote_bg":         SF_BLUE_LIGHT,
        "quote_text":       SF_NAVY,
        "quote_mark":       SF_BLUE_LINK,
    },
    "Sky Blue Accent": {
        "cover_bg":         SF_BLUE_DARK,
        "cover_gradient":   GRAD_DUSK,      # EB50→CB68→CB80→CB95
        "logo_variant":     "salesforce_white",
        "cover_title":      SF_WHITE,
        "cover_subtitle":   SF_BLUE_LIGHT,
        "cover_meta":       SF_BLUE_LIGHT,
        "content_bg":       SF_WHITE,
        "title_color":      SF_NAVY,
        "accent":           SF_BLUE_SKY,
        "divider_bg":       SF_BLUE_DARK,
        "divider_gradient": GRAD_DUSK,
        "divider_text":     SF_WHITE,
        "divider_sub":      SF_BLUE_SKY,
        "stat_value":       SF_BLUE_DARK,
        "stat_label":       SF_BLACK,
        "stat_detail":      SF_TEXT,
        "col_left_bg":      SF_BLUE_DARK,
        "col_right_bg":     SF_BLUE_SKY,
        "col_text":         SF_WHITE,
        "quote_bg":         SF_BLUE_LIGHT,
        "quote_text":       SF_NAVY,
        "quote_mark":       SF_BLUE_SKY,
    },
    "Clean White + Accent Bar": {
        "cover_bg":         SF_WHITE,
        "cover_gradient":   GRAD_MORNING,   # CB80→CB95 (subtle light gradient)
        "logo_variant":     "salesforce",
        "cover_title":      SF_NAVY,
        "cover_subtitle":   SF_BLUE_LINK,
        "cover_meta":       SF_TEXT,
        "content_bg":       SF_WHITE,
        "title_color":      SF_NAVY,
        "accent":           SF_BLUE_LINK,
        "divider_bg":       SF_NAVY,
        "divider_gradient": GRAD_MIDDAY,    # CB68→CB80→CB95 for lighter dividers
        "divider_text":     SF_NAVY,
        "divider_sub":      SF_BLUE_DARK,
        "stat_value":       SF_NAVY,
        "stat_label":       SF_BLACK,
        "stat_detail":      SF_TEXT,
        "col_left_bg":      SF_NAVY,
        "col_right_bg":     SF_BLUE_LINK,
        "col_text":         SF_WHITE,
        "quote_bg":         SF_BLUE_LIGHT,
        "quote_text":       SF_NAVY,
        "quote_mark":       SF_NAVY,
    },
}

# ── Low-level helpers ─────────────────────────────────────────────────────────

def _rect(slide, left, top, width, height, color: RGBColor):
    s = slide.shapes.add_shape(1, left, top, width, height)
    s.fill.solid()
    s.fill.fore_color.rgb = color
    s.line.fill.background()
    return s


_DML = 'http://schemas.openxmlformats.org/drawingml/2006/main'

def _grad_rect(slide, left, top, width, height, stops):
    """Add a rectangle with a vertical linear gradient fill.
    stops: list of (pos_0_to_1, hex_string_no_hash)
    """
    s = slide.shapes.add_shape(1, left, top, width, height)
    s.line.fill.background()

    sp_pr = s._element.spPr
    # Remove any existing fill child elements
    for child in list(sp_pr):
        local = child.tag.split('}')[-1] if '}' in child.tag else child.tag
        if local in ('solidFill', 'gradFill', 'noFill', 'blipFill', 'pattFill'):
            sp_pr.remove(child)

    grad = _etree.SubElement(sp_pr, f'{{{_DML}}}gradFill')
    gs_lst = _etree.SubElement(grad, f'{{{_DML}}}gsLst')
    for pos, hex_color in stops:
        gs = _etree.SubElement(gs_lst, f'{{{_DML}}}gs')
        gs.set('pos', str(int(round(pos * 100000))))
        clr = _etree.SubElement(gs, f'{{{_DML}}}srgbClr')
        clr.set('val', hex_color)
    lin = _etree.SubElement(grad, f'{{{_DML}}}lin')
    lin.set('ang', '5400000')   # 90° = top to bottom
    lin.set('scaled', '0')
    return s


def _tb(slide, text: str, left, top, width, height,
        size=22, bold=False, color=SF_TEXT,
        align=PP_ALIGN.LEFT, italic=False, font="Arial") -> None:
    box = slide.shapes.add_textbox(left, top, width, height)
    tf = box.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.alignment = align
    run = p.add_run()
    run.text = text
    run.font.size  = Pt(size)
    run.font.bold  = bold
    run.font.italic = italic
    run.font.color.rgb = color
    run.font.name  = font


def _logo(slide, logo_bytes: Optional[bytes], left, top, width):
    if not logo_bytes:
        return
    try:
        slide.shapes.add_picture(BytesIO(logo_bytes), left=left, top=top, width=width)
    except Exception:
        pass


def _footer_rule(slide, t: dict):
    _rect(slide, 0, FT, W, Inches(0.03), SF_GRAY)


def _bg(slide, color: RGBColor):
    _rect(slide, 0, 0, W, H, color)


# ── Slide type: title ─────────────────────────────────────────────────────────

def _slide_title(prs, global_data: dict, info: dict, logo_bytes: Optional[bytes], t: dict):
    slide = prs.slides.add_slide(prs.slide_layouts[6])

    if t.get("cover_gradient"):
        _grad_rect(slide, 0, 0, W, H, t["cover_gradient"])
    else:
        _bg(slide, t["cover_bg"])
    _rect(slide, 0, 0, Inches(0.35), H, SF_BLUE_SKY)
    _rect(slide, Inches(0.35), Inches(7.2), W - Inches(0.35), Inches(0.04), SF_BLUE_SKY)

    # Prefer session-uploaded logo; fall back to theme-appropriate saved logo
    effective_logo = logo_bytes or t.get("_logo_bytes")
    _logo(slide, effective_logo, left=Inches(16.5), top=Inches(0.5), width=Inches(2.8))

    _tb(slide,
        info.get("title", "Salesforce Presentation"),
        left=Inches(1.2), top=Inches(2.5), width=Inches(14.5), height=Inches(3.5),
        size=54, bold=True, color=t["cover_title"])

    subtitle = info.get("subtitle", global_data.get("customer_name", ""))
    if subtitle:
        _tb(slide, subtitle,
            left=Inches(1.2), top=Inches(7.5), width=Inches(14.0), height=Inches(1.2),
            size=30, color=t["cover_subtitle"])

    meta = []
    if global_data.get("presenter"):
        meta.append(global_data["presenter"])
    if global_data.get("date"):
        meta.append(global_data["date"])
    if meta:
        _tb(slide, "  |  ".join(meta),
            left=Inches(1.2), top=Inches(9.0), width=Inches(14.0), height=Inches(0.7),
            size=18, color=t["cover_meta"])


# ── Slide type: content ───────────────────────────────────────────────────────

def _slide_content(prs, info: dict, t: dict):
    slide = prs.slides.add_slide(prs.slide_layouts[6])

    _bg(slide, t["content_bg"])
    _footer_rule(slide, t)

    # Product icon — Accent pattern (small, top-right corner)
    icon_bytes = _get_icon(info.get("product_icon", ""))
    if icon_bytes:
        _logo(slide, icon_bytes, left=Inches(18.3), top=Inches(0.3), width=Inches(1.1))

    _tb(slide, info.get("title", ""),
        left=LM, top=TM, width=Inches(16.56), height=Inches(0.94),
        size=30, bold=True, color=t["title_color"])

    _rect(slide, LM, Inches(1.90), CW, Inches(0.04), t["accent"])

    bullets = info.get("bullets", [])[:5]
    if bullets:
        box = slide.shapes.add_textbox(LM, Inches(2.1), CW, Inches(8.0))
        tf = box.text_frame
        tf.word_wrap = True
        for i, b in enumerate(bullets):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            p.space_before = Pt(16)
            p.space_after  = Pt(6)
            run = p.add_run()
            run.text = f"•  {b}"
            run.font.size  = Pt(22)
            run.font.color.rgb = SF_BLACK
            run.font.name  = "Arial"

    if info.get("speaker_notes"):
        slide.notes_slide.notes_text_frame.text = info["speaker_notes"]


# ── Slide type: stats ─────────────────────────────────────────────────────────

def _slide_stats(prs, info: dict, t: dict):
    slide = prs.slides.add_slide(prs.slide_layouts[6])

    _bg(slide, t["content_bg"])
    _footer_rule(slide, t)

    # Product icon — Accent pattern (small, top-right corner)
    icon_bytes = _get_icon(info.get("product_icon", ""))
    if icon_bytes:
        _logo(slide, icon_bytes, left=Inches(18.3), top=Inches(0.3), width=Inches(1.1))

    _tb(slide, info.get("title", "By the Numbers"),
        left=LM, top=TM, width=Inches(16.56), height=Inches(0.94),
        size=30, bold=True, color=t["title_color"])

    _rect(slide, LM, Inches(1.90), CW, Inches(0.04), t["accent"])

    stats = (info.get("stats") or [])[:3]
    # Pad to 3 if fewer provided
    while len(stats) < 3:
        stats.append({"value": "—", "label": "", "detail": ""})

    card_w = Inches(5.5)
    card_h = Inches(6.8)
    gap    = Inches(0.76)
    card_top = Inches(2.1)

    for i, stat in enumerate(stats):
        x = LM + i * (card_w + gap)

        # Card background (white card on light-blue bg, or light-blue on white)
        card_bg = SF_WHITE if t["content_bg"] == SF_BLUE_LIGHT else SF_BLUE_LIGHT
        _rect(slide, x, card_top, card_w, card_h, card_bg)

        # Thin accent top bar on each card
        _rect(slide, x, card_top, card_w, Inches(0.07), t["accent"])

        # Big value
        _tb(slide, stat.get("value", "—"),
            left=x + Inches(0.2), top=card_top + Inches(0.5),
            width=card_w - Inches(0.4), height=Inches(2.0),
            size=54, bold=True, color=t["stat_value"], align=PP_ALIGN.CENTER)

        # Label
        _tb(slide, stat.get("label", ""),
            left=x + Inches(0.2), top=card_top + Inches(2.6),
            width=card_w - Inches(0.4), height=Inches(1.0),
            size=22, bold=True, color=t["stat_label"], align=PP_ALIGN.CENTER)

        # Detail
        _tb(slide, stat.get("detail", ""),
            left=x + Inches(0.2), top=card_top + Inches(3.7),
            width=card_w - Inches(0.4), height=Inches(2.5),
            size=16, color=t["stat_detail"], align=PP_ALIGN.CENTER)

    if info.get("speaker_notes"):
        slide.notes_slide.notes_text_frame.text = info["speaker_notes"]


# ── Slide type: two_column ────────────────────────────────────────────────────

def _slide_two_column(prs, info: dict, t: dict):
    slide = prs.slides.add_slide(prs.slide_layouts[6])

    _bg(slide, t["content_bg"])
    _footer_rule(slide, t)

    _tb(slide, info.get("title", ""),
        left=LM, top=TM, width=Inches(16.56), height=Inches(0.94),
        size=30, bold=True, color=t["title_color"])

    _rect(slide, LM, Inches(1.90), CW, Inches(0.04), t["accent"])

    col_w   = Inches(8.5)
    col_top = Inches(2.05)
    col_h   = Inches(8.8)
    gap     = Inches(0.56)
    lx      = LM
    rx      = LM + col_w + gap

    # Column header bands
    hdr_h = Inches(0.72)
    _rect(slide, lx, col_top, col_w, hdr_h, t["col_left_bg"])
    _rect(slide, rx, col_top, col_w, hdr_h, t["col_right_bg"])

    _tb(slide, info.get("left_heading", "Today"),
        left=lx + Inches(0.2), top=col_top + Inches(0.1),
        width=col_w - Inches(0.4), height=Inches(0.55),
        size=22, bold=True, color=t["col_text"], align=PP_ALIGN.CENTER)

    _tb(slide, info.get("right_heading", "With Salesforce"),
        left=rx + Inches(0.2), top=col_top + Inches(0.1),
        width=col_w - Inches(0.4), height=Inches(0.55),
        size=22, bold=True, color=t["col_text"], align=PP_ALIGN.CENTER)

    # Column bullet content
    bul_top = col_top + hdr_h + Inches(0.2)
    bul_h   = col_h - hdr_h - Inches(0.2)

    for side, bullets, x in [
        ("left",  info.get("left_bullets",  [])[:4], lx),
        ("right", info.get("right_bullets", [])[:4], rx),
    ]:
        if not bullets:
            continue
        box = slide.shapes.add_textbox(x + Inches(0.15), bul_top, col_w - Inches(0.3), bul_h)
        tf = box.text_frame
        tf.word_wrap = True
        for i, b in enumerate(bullets):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            p.space_before = Pt(14)
            p.space_after  = Pt(6)
            run = p.add_run()
            run.text = f"•  {b}"
            run.font.size  = Pt(20)
            run.font.color.rgb = SF_BLACK
            run.font.name  = "Arial"

    if info.get("speaker_notes"):
        slide.notes_slide.notes_text_frame.text = info["speaker_notes"]


# ── Slide type: section_divider ───────────────────────────────────────────────

def _slide_section_divider(prs, info: dict, t: dict):
    slide = prs.slides.add_slide(prs.slide_layouts[6])

    if t.get("divider_gradient"):
        _grad_rect(slide, 0, 0, W, H, t["divider_gradient"])
    else:
        _bg(slide, t["divider_bg"])
    _rect(slide, 0, 0, Inches(0.35), H, SF_BLUE_SKY)

    # Horizontal rule at golden-ratio point
    _rect(slide, Inches(0.35), Inches(6.7), W - Inches(0.35), Inches(0.05), SF_BLUE_SKY)

    # Product icon — Solo Spotlight pattern (dominant right-side visual)
    icon_bytes = _get_icon(info.get("product_icon", ""))
    text_w = Inches(10.5) if icon_bytes else Inches(16.0)

    _tb(slide, info.get("title", ""),
        left=Inches(1.2), top=Inches(3.0), width=text_w, height=Inches(3.0),
        size=48, bold=True, color=t["divider_text"])

    sub = info.get("subtitle", "")
    if sub:
        _tb(slide, sub,
            left=Inches(1.2), top=Inches(7.0), width=text_w, height=Inches(1.2),
            size=26, color=t["divider_sub"])

    if icon_bytes:
        icon_size = Inches(6.5)
        icon_y = (H - icon_size) // 2
        _logo(slide, icon_bytes, left=Inches(13.0), top=icon_y, width=icon_size)


# ── Slide type: quote ─────────────────────────────────────────────────────────

def _slide_quote(prs, info: dict, t: dict):
    slide = prs.slides.add_slide(prs.slide_layouts[6])

    _bg(slide, t["quote_bg"])
    _footer_rule(slide, t)

    # Large decorative opening quote mark
    _tb(slide, "“",
        left=Inches(0.5), top=Inches(1.0), width=Inches(3.0), height=Inches(3.0),
        size=144, bold=True, color=t["quote_mark"])

    # Quote text
    _tb(slide, info.get("quote", ""),
        left=Inches(2.5), top=Inches(2.2), width=Inches(15.0), height=Inches(5.5),
        size=28, italic=True, color=t["quote_text"])

    # Attribution
    attr = info.get("attribution", "")
    if attr:
        _tb(slide, f"— {attr}",
            left=Inches(2.5), top=Inches(8.3), width=Inches(15.0), height=Inches(0.8),
            size=20, color=SF_TEXT)

    if info.get("speaker_notes"):
        slide.notes_slide.notes_text_frame.text = info["speaker_notes"]


# ── Router ────────────────────────────────────────────────────────────────────

_BUILDERS = {
    "content":          _slide_content,
    "stats":            _slide_stats,
    "two_column":       _slide_two_column,
    "section_divider":  _slide_section_divider,
    "quote":            _slide_quote,
}


# ── Public entry point ────────────────────────────────────────────────────────

def build_deck(
    slide_data: dict,
    logo_bytes: Optional[bytes],
    theme: str,
    compat_mode: bool = False,
) -> bytes:
    """Build a branded .pptx.

    compat_mode=True strips gradients to solid fills so Google Slides imports
    cleanly without flattening or misrendering the gradient backgrounds.
    Every text box, icon, and shape remains a fully editable native object
    in both modes — nothing is ever rendered as a locked screenshot.
    """
    prs = Presentation()
    prs.slide_width  = W
    prs.slide_height = H

    t = dict(THEMES.get(theme, THEMES["Classic Navy"]))  # shallow copy so we can mutate

    # In Google Slides compat mode, replace gradient keys with solid-color fallbacks
    # so the deck imports with clean, editable shapes instead of flattened gradients.
    if compat_mode:
        t["cover_gradient"]   = None   # falls through to cover_bg solid fill
        t["divider_gradient"] = None   # falls through to divider_bg solid fill

    # Pre-load the saved logo for this theme (white vs. color), used when no session logo uploaded
    if not logo_bytes:
        t["_logo_bytes"] = _load_logo(t.get("logo_variant", "salesforce"))

    for info in slide_data.get("slides", []):
        slide_type = info.get("type", "content")
        if slide_type == "title":
            _slide_title(prs, slide_data, info, logo_bytes, t)
        else:
            builder = _BUILDERS.get(slide_type, _slide_content)
            builder(prs, info, t)

    buf = BytesIO()
    prs.save(buf)
    buf.seek(0)
    return buf.read()
