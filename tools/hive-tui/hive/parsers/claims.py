"""``commons/<target>/claims.md`` lease ledger → claim rows."""

from __future__ import annotations

import re
from dataclasses import dataclass

from . import norm_forager
from ._md import norm, plain, strip_fences, tables


@dataclass
class Claim:
    lead: str
    claimed_by: str
    claimed_at: str
    status: str
    budget: int
    notes: str


def parse_claims(text: str) -> list[Claim]:
    out: list[Claim] = []
    for header, rows in tables(strip_fences(text)):
        cols = [norm(h) for h in header]
        if "claimed by" not in cols:
            continue
        idx = {c: i for i, c in enumerate(cols)}

        def cell(row: list[str], name: str) -> str:
            i = idx.get(name)
            return plain(row[i]) if i is not None and i < len(row) else ""

        for row in rows:
            who = cell(row, "claimed by")
            if not who:
                continue
            m = re.search(r"\d+", cell(row, "budget"))
            out.append(Claim(
                lead=cell(row, "lead"),
                claimed_by=norm_forager(who) or who,
                claimed_at=cell(row, "claimed at"),
                status=cell(row, "status").lower() or "claimed",
                budget=int(m.group()) if m else 0,
                notes=cell(row, "notes"),
            ))
    return out
