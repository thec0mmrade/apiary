"""Hypothesis ledger and finding records (templates/hypothesis.md, templates/finding.md).

Two ledger shapes are understood:
- Template blocks: ``## H-0007-003  [status: proven]`` + ``- **Field**: value`` lines.
- Agent batch format: ``## HP-1 · HIGH · <family>`` (status words in the title:
  HIGH/MED → proposed, PARKED/CLOSED → parked, ANOMALY → anomaly) with
  ``- **Hypothesis**:``, plain ``- Observable:`` lines and inline scenario tables.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from ._md import field_lines, norm, plain, sections, strip_fences, tables

# Ids are typed by record: hypotheses start with H (H-0007-003, HP-1, HB-2,
# H-F3-1 per-forager, H-D0-1 setup rows); findings use the template form
# (F-0001-001) or the live-agent form (FIND-4, FIND-F2-D1). A looser token
# shape also matches section headings ("## Duplicate-observation
# reinforcement", "## L-13 shape ...") — those are not records.
_HYP_ID = re.compile(r"^(H[A-Za-z0-9]*(?:-[A-Za-z0-9]+)+)", re.I)
_FIND_ID = re.compile(r"^(FIND-[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*|F-\d{3,}[A-Za-z0-9]*(?:-[A-Za-z0-9]+)*)", re.I)
_BRACKET_STATUS = re.compile(r"\[status:\s*([\w-]+)[^\]]*\]", re.I)
# Title words that name a status (mapped) or carry confidence (→ proposed).
_TITLE_STATUS = (("parked", "parked"), ("closed", "parked"), ("anomaly", "anomaly"),
                 ("proven", "proven"), ("flagged", "flagged"))
_TITLE_CONFIDENCE = ("high", "med", "medium", "low")
_OBSERVABLE = re.compile(r"^[-*]\s*\*?Observable\*?:\s*(.+)$", re.I | re.M)
_EIDS = re.compile(r"\bE-[\w-]*\d+\b")
_BAR = re.compile(r"\b(I[1-5])\b")


@dataclass
class HypRecord:
    id: str
    status: str = "proposed"
    text: str = ""
    fragment: str = ""
    observable: str = ""
    family: str = ""
    bar: str = ""
    evidence: list[str] = field(default_factory=list)


@dataclass
class FindingRecord:
    id: str
    status: str = "impact-proven"
    bar: str = ""
    cls: str = ""
    novelty: str = ""
    hyp: str = ""


def _expand_eids(text: str) -> list[str]:
    return list(dict.fromkeys(_EIDS.findall(text)))


def _title_parts(title: str, id_match: re.Match) -> tuple[str, str]:
    """(status, family) from the remainder of a ``## ID · STATUS · family`` heading.

    ``[status: …]`` brackets win; otherwise title keywords map to statuses
    (PARKED/CLOSED → parked, ANOMALY → anomaly, PROVEN/FLAGGED as-is) and
    confidence words (HIGH/MED/LOW) are dropped from the family text."""
    hid_len = id_match.end(1)
    rest = title[hid_len:]
    status = ""
    bracket = _BRACKET_STATUS.search(rest)
    if bracket:
        status = bracket.group(1).lower()
        rest = rest[: bracket.start()] + rest[bracket.end():]
    low = rest.lower()
    if not status:
        status = next((mapped for word, mapped in _TITLE_STATUS if word in low), "")
    family = ""
    if "·" in rest:  # agent batch format: "HP-1 · HIGH · <family>"
        segments = [s.strip(" ·—:–-") for s in rest.split("·")]
        kept = [s for s in segments
                if s and not any(w in s.lower() for w, _ in _TITLE_STATUS)
                and not any(s.lower().startswith(w) for w in _TITLE_CONFIDENCE)]
        family = plain(" · ".join(kept)) if kept else ""
    return status, family


def parse_hypotheses(text: str) -> list[HypRecord]:
    text = strip_fences(text)
    out: dict[str, HypRecord] = {}
    # Block form: "## H-0007-003  [status: proven]" or "## HP-1 · HIGH · <family>".
    for title, body in sections(text, 2):
        m = _HYP_ID.match(title)
        if not m:
            continue
        title_status, title_family = _title_parts(title, m)
        f = field_lines(body)
        obs_m = _OBSERVABLE.search(body)
        rec = HypRecord(
            id=m.group(1),
            status=(title_status or "proposed"),
            text=plain(f.get("hypothesis", "")),
            fragment=plain(f.get("origin fragment", "")),
            observable=plain(f.get("observable", "")) or (plain(obs_m.group(1)) if obs_m else ""),
            evidence=_expand_eids(f.get("evaluation notes", "") + " " + f.get("evidence", "")),
        )
        bar = f.get("impact bar", "")
        b = _BAR.search(bar)
        rec.bar = b.group(1) if b else ("novelty" if "novelty" in bar.lower() else "")
        prov = f.get("provenance", "")
        fam = re.search(r"famil(?:y|ies)[:\s]+([^,;]+)", prov, re.I)
        rec.family = plain(fam.group(1)) if fam else title_family
        out[rec.id] = rec
    # Table form: | id | fragment-src | hypothesis | status | attempts | targets-hit | class | evidence |
    for header, rows in tables(text):
        cols = [norm(h) for h in header]
        if "id" not in cols or "status" not in cols:
            continue
        ix = {c: i for i, c in enumerate(cols)}
        for row in rows:
            def cell(name: str) -> str:
                i = ix.get(name)
                return plain(row[i]) if i is not None and i < len(row) else ""
            hid = cell("id")
            idm = _HYP_ID.match(hid)
            if not idm:
                continue
            hid = idm.group(1)
            rec = out.get(hid) or HypRecord(id=hid)
            rec.status = (cell("status") or rec.status).lower()
            rec.text = rec.text or cell("hypothesis")
            rec.family = rec.family or cell("fragment src") or cell("family")
            rec.evidence = rec.evidence or _expand_eids(cell("evidence"))
            out[hid] = rec
    return list(out.values())


def parse_findings(text: str) -> list[FindingRecord]:
    text = strip_fences(text)
    out: list[FindingRecord] = []
    for title, body in sections(text, 2):
        m = _FIND_ID.match(title)
        if not m:
            continue
        bracket = _BRACKET_STATUS.search(title)
        f = field_lines(body)
        low = title.lower()
        bar_txt = f.get("impact bar", "")
        # Live convention puts the bar in the heading ("## FIND-4 · I5 · ..."),
        # the template puts it in an Impact Bar field — accept both.
        b = _BAR.search(bar_txt + " " + title)
        hyp = (re.search(r"\bH-[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*", f.get("hypothesis", ""))
               or re.search(r"\bH-[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*", title)
               or re.search(r"\bH-[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*", body))
        out.append(FindingRecord(
            id=m.group(1),
            status=(bracket.group(1).lower() if bracket
                    else "refuted" if "refuted" in low or "protective" in low
                    else "parked" if "candidate" in low  # "I5-candidate": awaits confirmation
                    else "impact-proven"),
            bar=b.group(1) if b else ("novelty" if "novel" in bar_txt.lower() else ""),
            cls=plain(f.get("attack class", "")),
            novelty=plain(f.get("novelty", "")),
            hyp=hyp.group(0) if hyp else "",
        ))
    return out
