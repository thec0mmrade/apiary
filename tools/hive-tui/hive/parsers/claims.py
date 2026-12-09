"""``commons/<target>/claims.md`` lease ledger → claim rows."""

from __future__ import annotations

import re
from dataclasses import dataclass

from . import norm_forager
from ._md import _col, norm, plain, strip_fences, tables


@dataclass
class Claim:
    lead: str
    claimed_by: str
    claimed_at: str
    status: str
    budget: int
    notes: str


def _col(cols: list[str], *names: str) -> int | None:
    """Tolerant column lookup: exact normalized name first, then prefix."""
    for n in names:
        if n in cols:
            return cols.index(n)
    for i, c in enumerate(cols):
        if any(c.startswith(n) for n in names):
            return i
    return None


def parse_claims(text: str) -> list[Claim]:
    out: list[Claim] = []
    for header, rows in tables(strip_fences(text)):
        cols = [norm(h) for h in header]
        # Template: "claimed by". Agent/organizer variant: "forager".
        by_i = _col(cols, "claimed by", "forager")
        if by_i is None:
            continue
        lead_i = _col(cols, "lead")
        status_i = _col(cols, "status")
        budget_i = _col(cols, "budget")
        at_i = _col(cols, "claimed at", "date")
        notes_i = _col(cols, "notes")

        def cell(row: list[str], i: int | None) -> str:
            return plain(row[i]) if i is not None and i < len(row) else ""

        for row in rows:
            who = cell(row, by_i)
            if not who:
                continue
            # The cell may carry a role descriptor ("F-4 (EXPLORER)") — the
            # forager id is its leading token, not the whole cell.
            token = re.search(r"\bF-?\d+\b", who)
            m = re.search(r"\d+", cell(row, budget_i))
            out.append(Claim(
                lead=cell(row, lead_i),
                claimed_by=norm_forager(token.group(0)) if token else norm_forager(who) or who,
                claimed_at=cell(row, at_i),
                status=cell(row, status_i).lower() or "claimed",
                budget=int(m.group()) if m else 0,
                notes=cell(row, notes_i),
            ))
    return out
