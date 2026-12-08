"""``commons/<target>/`` trace files → structured view for the Commons screen."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

from ._md import DATE, _col, bullets, norm, plain, sections, strip_fences, tables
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
        bs = bullets(body)
        for b in bs:
            out.append(Trace(title or "(top)", b))
        if not bs:  # table-shaped sections: one trace per row, cells joined
            for header, rows in tables(body):
                for row in rows:
                    cells = [plain(c) for c in row if plain(c)]
                    if cells:
                        out.append(Trace(title or "(top)", " · ".join(cells)))
    return out


# "- <family>: HIGH (2 findings)" — qualifiers tolerated: "VERY HIGH",
# "MEDIUM", "LOW-MED" ... (a live run's top seam was "VERY HIGH").
_YIELD_BULLET = re.compile(r"^(.+?):\s*\**\s*((?:VERY\s+)?HIGH|MED(?:IUM)?|LOW(?:\s*-?\s*MED)?)\b\**(.*)$", re.I)


def parse_yields(text: str) -> list[YieldRow]:
    rows_out: list[YieldRow] = []
    for title, body in sections(strip_fences(text), 2):
        # Table form: | family/approach | results | crossings | notes |
        for header, rows in tables(body):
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
        # Bullet form: "- <family>: HIGH (2 findings)"
        for b in bullets(body):
            m = _YIELD_BULLET.match(plain(b))
            if not m:
                continue
            tail = (m.group(3) or "").strip(" ()")
            crossings = len(re.findall(r"\bI[1-5]\b", b))
            rows_out.append(YieldRow(plain(m.group(1)), (m.group(2) + (" — " + tail if tail else "")),
                                     crossings, title or ""))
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


def _lead_state_from(status_text: str, section: str) -> str:
    """Status-cell first (open → active, parked/closed → closed), then section title."""
    s = status_text.lower()
    if "closed" in s or "parked" in s:
        return "closed"
    if "narrow" in s or "await" in s:
        return "narrowed"
    if "open" in s:
        return "active"
    return _lead_state(section)


def parse_leads(text: str) -> list[Lead]:
    out: list[Lead] = []
    for title, body in sections(strip_fences(text), 2):
        bs = bullets(body)
        for b in bs:
            if b.strip("() ").lower() in ("none yet", "none"):
                continue
            d = DATE.search(b[:40])
            out.append(Lead(b, title or "Active", _lead_state(title or "active"), d.group(1) if d else ""))
        if bs:
            continue
        # Table form: | id | seed | origin | date | status |
        for header, rows in tables(body):
            cols = [norm(h) for h in header]
            seed_i = _col(cols, "seed", "lead", "text")
            if seed_i is None:
                continue
            id_i = _col(cols, "id")
            date_i = _col(cols, "date")
            status_i = _col(cols, "status")
            for row in rows:
                def cell(i: int | None) -> str:
                    return plain(row[i]) if i is not None and i < len(row) else ""
                seed = cell(seed_i)
                if not seed or seed.lower() in ("none yet", "none"):
                    continue
                status = cell(status_i)
                lid = cell(id_i)
                dm = DATE.search(status) or DATE.search(seed)
                out.append(Lead(f"{lid}: {seed}" if lid else seed, title or "Active",
                                _lead_state_from(status, title or "active"),
                                dm.group(1) if dm else ""))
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
