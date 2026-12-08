"""Markdown parsers for apiary run files and the commons. Pure functions, no UI imports."""

import re

_FID = re.compile(r"^F-?(\d+)$", re.IGNORECASE)


def norm_forager(name: str | None) -> str | None:
    """``F1`` / ``f-1`` / ``F-1`` → ``F-1``; other names (``SERIAL``) pass through."""
    if not name:
        return None
    m = _FID.match(name.strip())
    return f"F-{m.group(1)}" if m else name.strip()
