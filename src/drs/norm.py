import re

def nd(s) -> str:
    """Drug-name key: lowercase alphanumerics only (same rule as src/13)."""
    return re.sub(r"[^a-z0-9]", "", str(s).lower())

def nc(s) -> str:
    """Cell-line key: uppercase alphanumerics only (same rule as src/13)."""
    return re.sub(r"[^A-Z0-9]", "", str(s).upper())
