"""Input validation helpers for form fields (letters vs digits, years, phone)."""

from __future__ import annotations

import re
from typing import Optional, Tuple


def _has_letter(s: str) -> bool:
    return any(c.isalpha() for c in s)


def validate_person_name(name: str) -> Optional[str]:
    """Names: letters (any script), spaces, hyphens, apostrophes, periods — no digits-only."""
    s = (name or "").strip()
    if not s:
        return "Full name is required."
    if s.isdigit() or all(not c.isalpha() for c in s if not c.isspace()):
        return "Full name must contain letters (not numbers-only)."
    allowed_extra = " -'’.·"
    for ch in s:
        if ch.isalpha() or ch.isspace() or ch in allowed_extra:
            continue
        if ch.isdigit():
            return "Full name cannot contain digits."
        return "Full name contains invalid characters. Use letters, spaces, hyphens, and apostrophes only."
    if not _has_letter(s):
        return "Full name must include at least one letter."
    return None


def validate_location(loc: str) -> Optional[str]:
    """Location: text with at least one letter; digits allowed (e.g. zip)."""
    s = (loc or "").strip()
    if not s:
        return "Location is required."
    if not _has_letter(s):
        return "Location must include letters (city / country), not only numbers."
    return None


def validate_phone(phone: str) -> Optional[str]:
    """Phone: digits and common separators only; at least 8 digits."""
    s = (phone or "").strip()
    if not s:
        return "Phone number is required."
    if not re.fullmatch(r"[\d\s\-\+\(\)\.]+", s):
        return "Phone may only contain digits, spaces, +, -, (, ), and dots."
    digits = re.sub(r"\D", "", s)
    if len(digits) < 8:
        return "Phone must contain at least 8 digits."
    if len(digits) > 15:
        return "Phone has too many digits."
    return None


def validate_year_field(value: str, label: str = "Year") -> Optional[str]:
    """
    Accept: empty, a 4-digit year (1950–2035), or a range like 2020-2024 or 2020–2024.
    """
    s = (value or "").strip()
    if not s:
        return None
    s = s.replace("–", "-")
    if re.fullmatch(r"\d{4}", s):
        y = int(s)
        if 1950 <= y <= 2035:
            return None
        return f"{label} must be a year between 1950 and 2035."
    m = re.fullmatch(r"(\d{4})\s*-\s*(\d{4})", s)
    if m:
        y1, y2 = int(m.group(1)), int(m.group(2))
        if 1950 <= y1 <= 2035 and 1950 <= y2 <= 2035 and y1 <= y2:
            return None
        return f"{label}: use years between 1950 and 2035 (start ≤ end)."
    return f"{label}: use a 4-digit year (e.g. 2024) or range (e.g. 2020-2024)."


def validate_text_with_letters(value: str, field_label: str, *, required: bool = True) -> Optional[str]:
    """Non-empty text fields (company, role, etc.): must include at least one letter when filled."""
    s = (value or "").strip()
    if not s:
        return f"{field_label} is required." if required else None
    if s.isdigit():
        return f"{field_label} cannot be numbers only — use letters."
    if not _has_letter(s):
        return f"{field_label} must contain letters."
    return None


def normalize_year_input(value: str) -> str:
    """Normalize year string for storage."""
    s = (value or "").strip().replace("–", "-")
    return s
