"""Shared pure helper functions used across models, services, and templates."""

from __future__ import annotations

import re
from datetime import datetime, timezone


def utc_now() -> datetime:
    """Return the current timezone-aware UTC timestamp."""
    return datetime.now(timezone.utc)


def slugify(value: str) -> str:
    """Convert an arbitrary string into a URL-safe lowercase slug."""
    cleaned = re.sub(r"[^a-zA-Z0-9\s-]", "", value.strip().lower())
    collapsed = re.sub(r"[\s_-]+", "-", cleaned).strip("-")
    return collapsed or "item"


def format_cents(cents: int) -> str:
    """Format integer cents into a USD currency display string."""
    return f"${cents / 100:,.2f}"
