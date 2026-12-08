"""Markdown parsers for apiary run files and the commons. Pure functions, no UI imports."""

import re

_FID = re.compile(r"^F-?(\d+)$", re.IGNORECASE)


def norm_forager(name: str | None) -> str | None:
    """``F1`` / ``f-1`` / ``F-1`` → ``F-1``; other names (``SERIAL``) pass through."""
    if not name:
        return None
    m = _FID.match(name.strip())
    return f"F-{m.group(1)}" if m else name.strip()


def forager_id(name: str | None) -> str | None:
    """``F1`` / ``f-1`` / ``F-1`` → ``F-1``; anything else → ``None``.

    Use this to decide whether a subdirectory *names a forager* — category
    directories like ``journal/`` or ``evidence/`` must not be mistaken for
    one (they would attribute run-level events to a phantom forager)."""
    if not name:
        return None
    m = _FID.match(name.strip())
    return f"F-{m.group(1)}" if m else None
