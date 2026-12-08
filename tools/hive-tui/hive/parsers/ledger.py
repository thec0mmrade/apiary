"""Hypothesis ledger and finding records (templates/hypothesis.md, templates/finding.md)."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from ._md import field_lines, norm, plain, sections, strip_fences, tables

_HYP_HEAD = re.compile(r"^(H-[\w-]+)\s*(?:\[status:\s*([\w-]+)[^\]]*\])?", re.I)
_FIND_HEAD = re.compile(r"^(F-[\w-]+)\s*(?:\[status:\s*([\w-]+)[^\]]*\])?", re.I)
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


def parse_hypotheses(text: str) -> list[HypRecord]:
    text = strip_fences(text)
    out: dict[str, HypRecord] = {}
    # Block form: "## H-0007-003  [status: proven]" + "- **Field**: value" lines.
    for title, body in sections(text, 2):
        m = _HYP_HEAD.match(title)
        if not m:
            continue
        f = field_lines(body)
        rec = HypRecord(
            id=m.group(1),
            status=(m.group(2) or "proposed").lower(),
            text=plain(f.get("hypothesis", "")),
            fragment=plain(f.get("origin fragment", "")),
            observable=plain(f.get("observable", "")),
            evidence=_expand_eids(f.get("evaluation notes", "") + " " + f.get("evidence", "")),
        )
        bar = f.get("impact bar", "")
        b = _BAR.search(bar)
        rec.bar = b.group(1) if b else ("novelty" if "novelty" in bar.lower() else "")
        prov = f.get("provenance", "")
        fam = re.search(r"famil(?:y|ies)[:\s]+([^,;]+)", prov, re.I)
        rec.family = plain(fam.group(1)) if fam else ""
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
            if not _HYP_HEAD.match(hid):
                continue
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
        m = _FIND_HEAD.match(title)
        if not m:
            continue
        f = field_lines(body)
        bar_txt = f.get("impact bar", "")
        b = _BAR.search(bar_txt)
        hyp = re.search(r"\bH-[\w-]+", f.get("hypothesis", "") + " " + body)
        out.append(FindingRecord(
            id=m.group(1),
            status=(m.group(2) or "impact-proven").lower(),
            bar=b.group(1) if b else ("novelty" if "novel" in bar_txt.lower() else ""),
            cls=plain(f.get("attack class", "")),
            novelty=plain(f.get("novelty", "")),
            hyp=hyp.group(0) if hyp else "",
        ))
    return out
