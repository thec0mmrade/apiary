"""``commons/_deposits/<id>.md`` forager deposits → typed sections."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

from . import norm_forager
from ._md import DATE, bullets, norm, plain, sections, strip_fences, tables

TRACE_TYPES = ("avoid", "known-behaviors", "yields", "open-leads", "claims-update")


@dataclass
class DepositFile:
    id: str
    title: str = ""
    date: str = ""
    sections: dict[str, list[str]] = field(default_factory=dict)
    final_status: str = ""

    def count(self, kind: str) -> int:
        return len(self.sections.get(kind, []))


def _kind(title: str) -> str | None:
    t = norm(title)
    for kind in TRACE_TYPES:
        if t.startswith(kind.replace("-", " ")):
            return kind
    # Agents paraphrase the prescribed section titles ("Proposed KB rows
    # (known-behaviors.md)", "Lead status updates") — fall back to keyword
    # containment, ordered so unambiguous kinds win.
    for needle, kind in (("known-behavior", "known-behaviors"), ("kb row", "known-behaviors"),
                         ("avoid", "avoid"), ("yields", "yields"),
                         ("claim", "claims-update"), ("lead", "open-leads")):
        if needle in t:
            return kind
    return None


def parse_deposit(text: str, name: str) -> DepositFile:
    text = strip_fences(text)
    dep = DepositFile(id=norm_forager(name) or name)
    m = re.search(r"^#\s+(.+)$", text, re.MULTILINE)
    if m:
        dep.title = m.group(1).strip()
        d = DATE.search(dep.title)
        dep.date = d.group(1) if d else ""
    for title, body in sections(text, 2):
        kind = _kind(title)
        if not kind:
            continue
        items = bullets(body)
        # Some deposits write claims-update (or other traces) as a table instead of bullets.
        for header, rows in tables(body):
            cols = [norm(h) for h in header]
            for row in rows:
                cells = dict(zip(cols, (plain(c) for c in row)))
                if "status" in cells:
                    items.append(f"{cells.get('lead', row[0])}: status {cells['status']}")
                else:
                    items.append(" | ".join(plain(c) for c in row))
        dep.sections.setdefault(kind, []).extend(items)
    for item in dep.sections.get("claims-update", []):
        s = re.search(r"status[:\s]*`?(resolved|refuted|parked|contested|in-progress|claimed)`?", item, re.I)
        if s:
            dep.final_status = s.group(1).lower()
            break
    return dep


def load_deposits(directory: Path) -> list[DepositFile]:
    if not directory.is_dir():
        return []
    return [parse_deposit(p.read_text(encoding="utf-8", errors="replace"), p.stem)
            for p in sorted(directory.glob("*.md"))]
