"""
Calls Claude to convert raw content (transcript, notes, outline) into
structured slide JSON.  Supports 6 slide types:
  title, content, stats, two_column, section_divider, quote
"""

import anthropic
import json
import re

# ── Deck-type instructions ────────────────────────────────────────────────────

DECK_INSTRUCTIONS: dict[str, str] = {
    "Sales Call Transcript": """
Extract: customer company, pain points stated, Salesforce products/features discussed,
business outcomes mentioned, next steps or commitments made.
Structure: Title → Agenda → Customer Situation → Salesforce Solution → Business Value → Next Steps
Tip: Use a 'stats' slide for Business Value if any numbers/percentages were mentioned.
     Use a 'two_column' slide for before/after or current-state/future-state comparisons.
""",
    "Discovery Call Notes": """
Extract: customer background, current-state challenges, desired outcomes, relevant Salesforce products.
Structure: Title → Agenda → Where You Are Today → Challenges & Goals → Recommended Solution → Value & Fit → Next Steps
Tip: 'two_column' works well for Where You Are Today vs. Where You Want to Be.
""",
    "Rough Notes / Bullets": """
Organize into a logical flow. Group related points, infer section themes.
Structure: Title → Agenda → [2-4 content sections] → Next Steps
Use section_divider slides between major topics if there are 3+ distinct themes.
""",
    "QBR / Executive Business Review": """
Structure: Title → Executive Summary (stats) → Account Health & Usage (stats) →
Key Wins This Quarter (content) → Challenges & Open Issues (content) →
Roadmap & Upcoming Releases (content) → Mutual Success Plan / Next Steps (content)
Use 'stats' slide for Executive Summary and Account Health sections.
""",
    "Follow-Up After Discovery": """
Keep it short (5-7 slides). Reflect their pain back, map Salesforce to each pain point.
Structure: Title → What We Heard (content) → Your Challenges (two_column: pain vs. impact) →
How Salesforce Helps (content) → Why Now (stats if any ROI data exists) → Proposed Next Steps
""",
    "Existing Deck — Rebrand & Tighten": """
Keep all original content but tighten language. Make it crisper and more exec-friendly.
Preserve structure but consolidate slides if any are redundant.
Upgrade bullet-heavy slides to stats or two_column where the content fits.
""",
}

# ── Audience tone instructions ────────────────────────────────────────────────

AUDIENCE_INSTRUCTIONS: dict[str, str] = {
    "VP / C-Suite (exec-friendly)": (
        "Executive language. Lead with outcomes, ROI, risk reduction, competitive advantage. "
        "Avoid jargon. Bullets ≤12 words. Numbers and business impact first."
    ),
    "Technical / IT audience": (
        "Include technical specifics — integration points, APIs, security, scalability. "
        "Executives may review but the technical team drives the decision."
    ),
    "Business Champion (mid-level)": (
        "Balance business value with practical day-to-day improvements. "
        "Concrete examples. Help them build the internal business case."
    ),
}

# ── System prompt ─────────────────────────────────────────────────────────────

SYSTEM_TEMPLATE = """You are an expert Salesforce Solutions Engineer who creates compelling executive slide decks.
Convert the provided sales content into a PowerPoint slide deck using the JSON structure below.

DECK TYPE: {deck_type}
{deck_instructions}

AUDIENCE: {audience}
{audience_instructions}

SLIDE TYPE RULES:
- 'title'            — Cover slide only. Fields: title, subtitle.
- 'content'          — Standard bullet list. Fields: title, bullets (max 5, ≤15 words each), speaker_notes.
                       Optional: product_icon (see PRODUCT ICONS below).
- 'stats'            — Three big metrics side by side. Use when numbers/percentages/ROI are available.
                       Fields: title, stats (array of exactly 3: value, label, detail), speaker_notes.
                       Optional: product_icon.
- 'two_column'       — Side-by-side comparison. Use for before/after, current/future, problems/solutions.
                       Fields: title, left_heading, left_bullets (max 4), right_heading, right_bullets (max 4), speaker_notes.
- 'section_divider'  — Transition slide between major topics. Fields: title, subtitle.
                       Use only if there are 3+ distinct topic areas that benefit from clear breaks.
                       Optional: product_icon (displays large Solo Spotlight icon on right side).
- 'quote'            — Customer or analyst quote callout. Fields: quote (≤40 words), attribution.
                       Use only if a direct quote was mentioned in the content.

PRODUCT ICONS — optional "product_icon" field on content, stats, and section_divider slides:
Add a product_icon when the slide is primarily about one specific Salesforce product or cloud.
On section_divider slides it displays large (Solo Spotlight). On content/stats it displays small top-right (Accent).
Max 1 icon per slide. Do NOT add icons to title, two_column, or quote slides.
Valid product_icon values: "Agentforce", "Sales Cloud", "Service Cloud", "Marketing Cloud",
"Commerce Cloud", "Platform", "Data Cloud", "MuleSoft", "Slack", "Tableau", "Field Service",
"Financial Services", "Healthcare", "Life Sciences", "Manufacturing", "Automotive",
"Communications", "Media", "Energy & Utilities", "Retail", "Education", "Nonprofit",
"Public Sector", "Government", "Industries", "Contact Center", "Net Zero", "Sustainability", "Customer Success",
"Trust", "Equality", "Innovation", "Experience Cloud", "Hyperforce",
"Shield", "Security Center", "Sales Enablement", "Loyalty Management",
"Consumer Goods", "Customer 360", "Customer Identity", "Segments",
"Workflow Automation", "Admin", "Apex", "Authenticator", "CMS",
"Channels", "Employee Services", "Platform Builder", "Agent Fabric".
Omit product_icon if the slide covers multiple products or no specific product.

GENERAL RULES:
- Max {max_slides} slides total (including title)
- Extract the customer company name if mentioned; otherwise use "Prospect"
- Agenda slide should be 'content' type, one bullet per major section
- Speaker notes should be one crisp sentence of presenter context
- Return ONLY valid JSON — no markdown fences, no explanation

JSON structure:
{{
  "customer_name": "Company Name",
  "presenter": "Name if mentioned, else empty string",
  "date": "YYYY-MM-DD if mentioned, else empty string",
  "slides": [
    {{
      "type": "title",
      "title": "Deck title — punchy, outcome-focused",
      "subtitle": "Customer name or one-line value prop"
    }},
    {{
      "type": "content",
      "title": "Slide title",
      "bullets": ["Bullet 1", "Bullet 2"],
      "product_icon": "Sales Cloud",
      "speaker_notes": "One sentence for presenter."
    }},
    {{
      "type": "stats",
      "title": "By the Numbers",
      "stats": [
        {{"value": "23%", "label": "Faster Deal Cycles", "detail": "Avg across 500+ Salesforce customers"}},
        {{"value": "$1.2M", "label": "Revenue Recovered", "detail": "From renewal automation in year one"}},
        {{"value": "4.2x", "label": "ROI in Year One", "detail": "Per Forrester Total Economic Impact study"}}
      ],
      "speaker_notes": "Anchor on the ROI number — that is their CFO's ask."
    }},
    {{
      "type": "two_column",
      "title": "Current State vs. Future State",
      "left_heading": "Today",
      "left_bullets": ["Point 1", "Point 2"],
      "right_heading": "With Salesforce",
      "right_bullets": ["Point 1", "Point 2"],
      "speaker_notes": "Let them sit with the left column before moving right."
    }},
    {{
      "type": "section_divider",
      "title": "Solution Overview",
      "subtitle": "What we will cover",
      "product_icon": "Agentforce"
    }},
    {{
      "type": "quote",
      "quote": "Quote text here — keep it under 40 words.",
      "attribution": "Role, Company"
    }}
  ]
}}"""


# ── Main function ─────────────────────────────────────────────────────────────

def structure_content(
    content: str,
    deck_type: str,
    audience: str,
    max_slides: int,
    api_key: str,
    on_chunk=None,   # optional callback(str) called with each streamed token
) -> dict:
    import os
    base_url = os.environ.get("ANTHROPIC_BASE_URL")
    # Use the env-specified sonnet model if available, otherwise fall back
    model = os.environ.get("ANTHROPIC_DEFAULT_SONNET_MODEL", "claude-sonnet-4-5")
    client = anthropic.Anthropic(
        api_key=api_key,
        **({"base_url": base_url} if base_url else {}),
    )

    system = SYSTEM_TEMPLATE.format(
        deck_type=deck_type,
        deck_instructions=DECK_INSTRUCTIONS.get(deck_type, ""),
        audience=audience,
        audience_instructions=AUDIENCE_INSTRUCTIONS.get(audience, ""),
        max_slides=max_slides,
    )

    accumulated = []
    with client.messages.stream(
        model=model,
        max_tokens=8000,
        system=system,
        messages=[{"role": "user", "content": f"Convert this content into slides:\n\n{content}"}],
    ) as stream:
        for text in stream.text_stream:
            accumulated.append(text)
            if on_chunk:
                on_chunk(text)

    text_content = "".join(accumulated).strip()
    text_content = re.sub(r"^```(?:json)?\s*\n?", "", text_content)
    text_content = re.sub(r"\n?```\s*$", "", text_content)

    data = json.loads(text_content)

    if "slides" not in data or not data["slides"]:
        raise ValueError("Claude returned no slides.")

    return data
