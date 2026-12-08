"""Evidence log (templates/evidence-log.md): entry HEADERS only.

The dashboard never reads or renders the request/response blocks: only the ID,
hypothesis reference, timestamp, and the flag/anomaly markers.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime

from ..events import EPOCH, parse_ts

_HEAD = re.compile(r"^###\s+(E-[\w-]*\d+)\b\s*(?:\((.*)\))?\s*$")
_HYP = re.compile(r"\bH-[\w-]+")
_TS = re.compile(r"(20\d\d-\d\d-\d\d(?:[T ]\d\d:\d\d(?::\d\d(?:\.\d+)?)?)?(?:Z|[+-]\d\d:?\d\d)?)")
_FP = re.compile(r"fingerprint[^`\n]*`([^`]+)`", re.I)
_TYPE_ANOM = re.compile(r"type:\s*anomaly", re.I)
_FLAG = re.compile(r"\bFLAG\b")


@dataclass
class EvidenceEntry:
    eid: str
    hyp: str = ""
    target: str = ""
    ts: datetime = EPOCH
    flagged: bool = False
    anomaly: str = ""  # fingerprint, or "anomaly" when tagged without one


def parse_evidence(text: str) -> list[EvidenceEntry]:
    entries: list[EvidenceEntry] = []
    cur: EvidenceEntry | None = None
    in_fence = False
    for line in text.splitlines():
        if line.lstrip().startswith("```"):
            in_fence = not in_fence
        # Headers inside a fenced block are template examples, unless the file is all-fenced.
        m = _HEAD.match(line) if not in_fence else None
        if m:
            cur = EvidenceEntry(m.group(1))
            meta = m.group(2) or ""
            h = _HYP.search(meta)
            cur.hyp = h.group(0) if h else ""
            t = re.search(r"target:\s*([^/)]+)", meta)
            cur.target = t.group(1).strip() if t else ""
            ts = _TS.search(meta)
            cur.ts = parse_ts(ts.group(1).replace(" ", "T")) if ts else EPOCH
            entries.append(cur)
            continue
        if cur is None:
            continue
        if _FLAG.search(line):
            cur.flagged = True
        if _TYPE_ANOM.search(line):
            fp = _FP.search(line)
            cur.anomaly = fp.group(1) if fp else (cur.anomaly or "anomaly")
        elif cur.anomaly == "anomaly":
            fp = _FP.search(line)
            if fp:
                cur.anomaly = fp.group(1)
    return entries
