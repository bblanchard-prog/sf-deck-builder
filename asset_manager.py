"""
Brand asset loader.

Persistent assets live in brand_assets/ and are committed to git — they survive
Streamlit Cloud restarts. Session uploads are for one-off logos during a session.

Directory layout:
  brand_assets/
    logos/          Salesforce logo, customer logos
    product_icons/  Cloud product icons (Sales, Service, Agentforce, etc.)
    backgrounds/    Background images for slides
    images/         General slide images

Naming convention for product icons (place any of these in product_icons/):
  sales_cloud.png / service_cloud.png / marketing_cloud.png
  commerce_cloud.png / platform.png / agentforce.png / einstein.png
  mulesoft.png / slack.png / tableau.png / data_cloud.png
  field_service.png / cpq.png / revenue_cloud.png / industries.png
"""

from io import BytesIO
from pathlib import Path
from typing import Optional

ASSETS_DIR = Path(__file__).parent / "brand_assets"

# Map friendly names → filename stems (official 3D icons from brand.salesforce.com)
# All icons are right-facing 3D PNGs from the official Salesforce Icons collection
PRODUCT_ICON_ALIASES: dict[str, list[str]] = {
    # Core platform
    "Agentforce":           ["agentforce"],
    "Sales Cloud":          ["sales_cloud", "sales"],
    "Service Cloud":        ["service_cloud", "service"],
    "Marketing Cloud":      ["marketing_cloud", "marketing", "mc"],
    "Commerce Cloud":       ["commerce_cloud", "commerce"],
    "Platform":             ["platform"],
    "Data Cloud":           ["data_cloud", "data_360"],
    "MuleSoft":             ["mulesoft"],
    "Slack":                ["slack"],
    "Tableau":              ["tableau"],
    "Field Service":        ["field_service", "fsl"],
    "AgentExchange":        ["agent_exchange", "agentexchange"],
    "Heroku":               ["heroku"],
    "Trailhead":            ["trailhead"],
    # Industries
    "Financial Services":   ["financial_services", "fsc"],
    "Healthcare":           ["healthcare"],
    "Life Sciences":        ["life_sciences"],
    "Manufacturing":        ["manufacturing"],
    "Automotive":           ["automotive"],
    "Communications":       ["communications"],
    "Media":                ["media"],
    "Energy & Utilities":   ["energy_utilities"],
    "Retail":               ["retail"],
    "Education":            ["education"],
    "Nonprofit":            ["nonprofit"],
    "Public Sector":        ["public_sector"],
    "Government":           ["government"],
    "Industries":           ["industries"],
    "Contact Center":       ["contact_center"],
    "Engineering & RE":     ["engineering_re"],
    "TTH":                  ["tth"],
    # Partner / other
    "Professional Services": ["professional_services"],
    "Partner":              ["partner"],
    "Partner Apps":         ["partner_apps"],
    "Partner Consulting":   ["partner_consulting"],
    "Sales Partner Cloud":  ["sales_partner_cloud"],
    "Sales Revenue":        ["sales_revenue"],
    "SMB":                  ["smb"],
    "Technology":           ["technology"],
    "IT & HR":              ["it_hr"],
    "Net Zero":             ["net_zero"],
    "Sustainability":       ["sustainability"],
    "Customer Success":     ["customer_success"],
    # Core value icons
    "Trust":                ["trust"],
    "Equality":             ["equality"],
    "Innovation":           ["innovation"],
    # 2D-only products (no 3D equivalent in our library)
    "Experience Cloud":     ["experience_cloud_2d"],
    "Hyperforce":           ["hyperforce_2d"],
    "Shield":               ["shield_2d"],
    "Security Center":      ["security_center_2d"],
    "Sales Enablement":     ["sales_enablement_2d"],
    "Sales Maps":           ["sales_maps_2d"],
    "Loyalty Management":   ["loyalty_management_2d"],
    "Consumer Goods":       ["consumer_goods_2d"],
    "Customer 360":         ["customer_360_2d"],
    "Customer Identity":    ["customer_identity_2d"],
    "Segments":             ["segments_2d"],
    "Workflow Automation":  ["workflow_automation_2d"],
    "Admin":                ["admin_2d"],
    "Apex":                 ["apex_2d"],
    "Authenticator":        ["authenticator_2d"],
    "CMS":                  ["cms_2d"],
    "Channels":             ["channels_2d"],
    "Connected Experiences": ["connected_experiences_2d"],
    "Data Mask":            ["data_mask_2d"],
    "Employee Services":    ["employee_services_2d"],
    "Platform Builder":     ["platform_builder_2d"],
    "Privacy Center":       ["privacy_center_2d"],
    "Referral Marketing":   ["referral_marketing_2d"],
    "Salesforce Backup":    ["salesforce_backup_2d"],
    "Salesforce Starter":   ["salesforce_starter_2d"],
    "Service Delivery":     ["service_delivery_2d"],
    "Agent Fabric":         ["agent_fabric_2d"],
    "Partner ISV":          ["partner_isv_2d"],
}

_IMG_EXTS = {".png", ".jpg", ".jpeg", ".svg", ".gif", ".webp"}


# ── Internal helpers ──────────────────────────────────────────────────────────

def _find_file(directory: Path, stems: list[str]) -> Optional[Path]:
    """Return the first file in `directory` whose stem matches one of `stems`."""
    if not directory.exists():
        return None
    for stem in stems:
        for ext in [".png", ".jpg", ".jpeg", ".svg"]:
            path = directory / f"{stem}{ext}"
            if path.exists():
                return path
    return None


def _bytes_from_path(path: Optional[Path]) -> Optional[bytes]:
    if path is None:
        return None
    try:
        return path.read_bytes()
    except Exception:
        return None


# ── Public API ────────────────────────────────────────────────────────────────

def get_logo(name: str = "salesforce") -> Optional[bytes]:
    """Return bytes for a logo file, or None if not found."""
    stems = [name.lower().replace(" ", "_"), name.lower()]
    return _bytes_from_path(_find_file(ASSETS_DIR / "logos", stems))


def get_product_icon(product_name: str) -> Optional[bytes]:
    """Return bytes for a product icon by friendly name or filename stem."""
    aliases = PRODUCT_ICON_ALIASES.get(product_name, [product_name.lower().replace(" ", "_")])
    return _bytes_from_path(_find_file(ASSETS_DIR / "product_icons", aliases))


def get_background(name: str) -> Optional[bytes]:
    """Return bytes for a background image by stem name."""
    stems = [name.lower().replace(" ", "_"), name.lower()]
    return _bytes_from_path(_find_file(ASSETS_DIR / "backgrounds", stems))


def list_assets(category: str) -> list[str]:
    """Return filenames available in a given category directory."""
    d = ASSETS_DIR / category
    if not d.exists():
        return []
    return sorted(f.name for f in d.iterdir() if f.suffix.lower() in _IMG_EXTS)


def save_uploaded_asset(file_bytes: bytes, category: str, filename: str) -> Path:
    """
    Persist an uploaded file into brand_assets/<category>/.
    On Streamlit Cloud this only lasts until the next dyno restart —
    for permanent assets, commit the file to git instead.
    """
    target = ASSETS_DIR / category
    target.mkdir(parents=True, exist_ok=True)
    path = target / filename
    path.write_bytes(file_bytes)
    return path


def asset_summary() -> dict[str, list[str]]:
    """Return a dict of category → list of available filenames."""
    return {
        cat: list_assets(cat)
        for cat in ("logos", "product_icons", "backgrounds", "images")
    }
