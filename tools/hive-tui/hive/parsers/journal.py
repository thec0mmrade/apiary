"""Research journal (templates/journal.md): header, anomalies, cascade decisions, phase hint."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from ..events import PHASES
from ._md import bullets, field_lines, norm, plain, sections, strip_fences

_ANOM = re.compile(r"^(A-[\w-]+)\s*:\s*(.*)$")


@dataclass
class Journal:
    title: str = ""
    objective: str = ""
    hunt: str = ""
    authorization: str = ""
    primitive: str = ""
    phase: str = ""  # explicit "**Phase**:" line or latest "## Phase: X" heading, if any
    anomalies: list[tuple[str, str]] = field(default_factory=list)
    cascade: list[str] = field(default_factory=list)
    next_actions: list[str] = field(default_factory=list)


def parse_journal(text: str) -> Journal:
    text = strip_fences(text)
    j = Journal()
    m = re.search(r"^#\s+Journal:\s*(.+)$", text, re.MULTILINE)
    if m:
        j.title = m.group(1).strip()
    f = field_lines(text)
    j.objective = plain(f.get("objective", ""))
    j.authorization = plain(f.get("authorization", ""))
    j.primitive = plain(f.get("evaluation primitive", ""))
    hunt = (f.get("hunt", "") or f.get("hunt type", "") or j.objective).lower()
    j.hunt = "impact" if "impact" in hunt else "novelty" if "novelty" in hunt else ""
    phase = f.get("phase", "").lower()
    for title, body in sections(text, 2):
        t = norm(title)
        if t.startswith("phase"):
            phase = t
        if "open anomalies" in t:
            for b in bullets(body):
                a = _ANOM.match(plain(b))
                if a:
                    j.anomalies.append((a.group(1), a.group(2)))
        elif "cascade decisions" in t:
            j.cascade = [plain(b) for b in bullets(body)]
        elif "next actions" in t:
            j.next_actions = [plain(b) for b in bullets(body)]
    j.phase = next((p for p in PHASES if p in phase), "")
    return j
