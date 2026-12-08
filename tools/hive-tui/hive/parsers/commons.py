"""``commons/<target>/`` trace files → structured view for the Commons screen."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

from ._md import DATE, bullets, norm, plain, sections, strip_fences, tables
from .claims import Claim, parse_claims

STALE_DAYS = 183  # references/stigmergy.md: six months unworked → decayed


@dataclass
class Trace:
    section: str
    text: str


@dataclass
class YieldRow:
    family: str
    results: str
    crossings: int
    notes: str


@dataclass
class Lead:
    text: str
    group: str
    state: str  # active | narrowed | closed | decayed
    date: str = ""

    def age_days(self, today: date) -> int | None:
        if not self.date:
            return None
        try:
            return (today - date.fromisoformat(self.date)).days
        except ValueError:
            return None

    def is_stale(self, today: date) -> bool:
        age = self.age_days(today)
        return self.state == "decayed" or (age is not None and age > STALE_DAYS)


@dataclass
class CommonsTarget:
    name: str
    known: list[Trace] = field(default_factory=list)
    avoid: list[Trace] = field(default_factory=list)
    yields: list[YieldRow] = field(default_factory=list)
    leads: list[Lead] = field(default_factory=list)
    claims: list[Claim] = field(default_factory=list)


def _traces(text: str) -> list[Trace]:
    out: list[Trace] = []
    for title, body in sections(strip_fences(text), 2):
        for b in bullets(body):
            out.append(Trace(title or "(top)", b))
    return out


def parse_yields(text: str) -> list[YieldRow]:
    rows_out: list[YieldRow] = []
    for header, rows in tables(strip_fences(text)):
        cols = [norm(h) for h in header]
        if not cols or not any(k in cols[0] for k in ("family", "approach")):
            continue
        cross_i = next((i for i, c in enumerate(cols) if "crossing" in c), None)
        res_i = 1 if len(cols) > 1 else None
        notes_i = next((i for i, c in enumerate(cols) if c in ("notes", "directive")), len(cols) - 1)
        for row in rows:
            if not row or not row[0]:
                continue
            res = row[res_i] if res_i is not None and res_i < len(row) else ""
            crossings = 0
            if cross_i is not None and cross_i < len(row):
                m = re.search(r"\d+", row[cross_i])
                crossings = int(m.group()) if m else 0
            elif not re.match(r"\s*\**0\b", res):
                # No crossings column: count impact-class mentions (I1..I5) in the results cell.
                crossings = len(re.findall(r"\bI[1-5]\b", res))
            rows_out.append(YieldRow(plain(row[0]), plain(res), crossings,
                                     plain(row[notes_i]) if notes_i < len(row) else ""))
    return rows_out


def _lead_state(group: str) -> str:
    g = norm(group)
    if "decay" in g:
        return "decayed"
    if "resolved" in g or "closed" in g:
        return "closed"
    if "narrow" in g or "await" in g:
        return "narrowed"
    return "active"


def parse_leads(text: str) -> list[Lead]:
    out: list[Lead] = []
    for title, body in sections(strip_fences(text), 2):
        for b in bullets(body):
            if b.strip("() ").lower() in ("none yet", "none"):
                continue
            d = DATE.search(b[:40])
            out.append(Lead(b, title or "Active", _lead_state(title or "active"), d.group(1) if d else ""))
    return out


def load_target(directory: Path) -> CommonsTarget:
    def read(name: str) -> str:
        p = directory / name
        return p.read_text(encoding="utf-8", errors="replace") if p.is_file() else ""

    return CommonsTarget(
        name=directory.name,
        known=_traces(read("known-behaviors.md")),
        avoid=_traces(read("avoid.md")),
        yields=parse_yields(read("yields.md")),
        leads=parse_leads(read("open-leads.md")),
        claims=parse_claims(read("claims.md")),
    )


def load_commons(root: Path) -> list[CommonsTarget]:
    if not root.is_dir():
        return []
    return [load_target(p) for p in sorted(root.iterdir())
            if p.is_dir() and not p.name.startswith(("_", "."))]
