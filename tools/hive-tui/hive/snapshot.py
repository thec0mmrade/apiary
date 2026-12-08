"""Run directory → events.

A run directory holds the working files from ``templates/`` (journal, hypothesis
ledger, evidence log, findings) and optionally ``events*.jsonl``. Fan-out runs may
keep one subdirectory per forager (``foragers/F1/journal.md`` …); a file's forager
is the name of its subdirectory.

Markdown is converted into *synthetic* events. Because the store reducer is
idempotent per ID, re-parsing a changed file and re-applying its events is how
live markdown updates are picked up.
"""

from __future__ import annotations

import re
from datetime import datetime, timezone
from pathlib import Path

from .events import EPOCH, Event, read_events
from .parsers import forager_id, norm_forager
from .parsers.claims import parse_claims
from .parsers.deposits import parse_deposit
from .parsers.evidence import parse_evidence
from .parsers.journal import parse_journal
from .parsers.ledger import parse_findings, parse_hypotheses

MAX_DEPTH = 3
KINDS = (
    ("journal", re.compile(r"^journal.*\.md$", re.I)),
    ("evidence", re.compile(r"^evidence.*\.md$", re.I)),
    ("hypotheses", re.compile(r"^(hypothes[ie]s|ledger).*\.md$", re.I)),
    ("findings", re.compile(r"^findings?.*\.md$", re.I)),
    ("claims", re.compile(r"^claims\.md$", re.I)),
    ("events", re.compile(r"^events.*\.jsonl$", re.I)),
)
SKIP_DIRS = {".git", ".venv", "node_modules", "__pycache__", "source", "src"}


def classify(path: Path) -> str | None:
    for kind, rx in KINDS:
        if rx.match(path.name):
            return kind
    return None


def forager_for(path: Path, root: Path) -> str | None:
    try:
        rel = path.relative_to(root)
    except ValueError:
        return None
    if len(rel.parts) <= 1:
        return None
    # Only a subdirectory that *names a forager* (F1, f-2 …) attributes the
    # file: category subdirectories (journal/, evidence/ …) don't.
    return forager_id(rel.parts[-2])


def discover(root: Path) -> list[Path]:
    found: list[Path] = []

    def walk(d: Path, depth: int) -> None:
        try:
            entries = sorted(d.iterdir())
        except OSError:
            return
        for p in entries:
            if p.is_dir():
                if depth < MAX_DEPTH and p.name not in SKIP_DIRS and not p.name.startswith("."):
                    walk(p, depth + 1)
            elif classify(p):
                found.append(p)

    if root.is_file():
        return [root] if classify(root) else []
    walk(root, 0)
    return found


def _mtime(path: Path) -> datetime:
    try:
        return datetime.fromtimestamp(path.stat().st_mtime, tz=timezone.utc)
    except OSError:
        return EPOCH


def events_for_file(path: Path, root: Path) -> list[Event]:
    """Events for one run file: real events for JSONL, synthetic for markdown."""
    kind = classify(path)
    if kind is None or not path.is_file():
        return []
    if kind == "events":
        return read_events(path)
    text = path.read_text(encoding="utf-8", errors="replace")
    fg = forager_for(path, root)
    ts = _mtime(path)

    def ev(etype: str, at: datetime = ts, **data) -> Event:
        return Event(type=etype, ts=at, forager=fg, data=data, synthetic=True)

    out: list[Event] = []
    if kind == "journal":
        j = parse_journal(text)
        if fg is None and (j.objective or j.title):
            out.append(ev("run.start", objective=j.objective or j.title, hunt=j.hunt))
        for aid, desc in j.anomalies:
            out.append(ev("anomaly", id=aid, fingerprint=desc[:80]))
        if j.phase:
            out.append(ev("phase", name=j.phase))
    elif kind == "hypotheses":
        for h in parse_hypotheses(text):
            out.append(ev("hyp.new", id=h.id, status=h.status, family=h.family, text=h.text,
                          fragment=h.fragment, observable=h.observable, bar=h.bar))
            for eid in h.evidence:
                out.append(ev("probe", eid=eid, hyp=h.id, verdict="clean"))
    elif kind == "evidence":
        for e in parse_evidence(text):
            at = e.ts if e.ts != EPOCH else ts
            out.append(ev("probe", at, eid=e.eid, hyp=e.hyp, verdict="flag" if e.flagged else "clean"))
            if e.anomaly:
                out.append(ev("anomaly", at, id=f"A:{e.eid}", fingerprint=e.anomaly))
    elif kind == "findings":
        for f in parse_findings(text):
            out.append(ev("finding", id=f.id, bar=f.bar, **{"class": f.cls}, status=f.status,
                          hyp=f.hyp, novelty=f.novelty))
    elif kind == "claims":
        for c in parse_claims(text):
            out.append(Event("claim", ts, c.claimed_by, None, dict(
                id=c.claimed_by, lead=c.lead, status=c.status, budget=c.budget,
                claimed_at=c.claimed_at, notes=c.notes), synthetic=True))
    return out


def deposit_events(path: Path, target_hint: str = "") -> list[Event]:
    """A forager deposit file → deposit events (one per trace) + its final claim status."""
    dep = parse_deposit(path.read_text(encoding="utf-8", errors="replace"), path.stem)
    ts = _mtime(path)
    out: list[Event] = []
    m = re.search(r"\b(memcached|redis|nats|http|generic)\b", dep.title, re.I)
    # The commons directory names the target (minio, …) — not every target is a
    # builtin the title regex knows, so the caller's hint wins when present.
    target = (target_hint or (m.group(1).lower() if m else "")).lower()
    for kind, items in dep.sections.items():
        if kind == "claims-update":
            continue
        for i, _ in enumerate(items, 1):
            out.append(Event("deposit", ts, dep.id, None, dict(target=target, file=kind, ref=f"{dep.id}#{kind}-{i}"),
                             synthetic=True))
    # Without a parsable claims-update status, say only what is known: the forager deposited.
    out.append(Event("claim", ts, dep.id, None, dict(id=dep.id, status=dep.final_status or "deposited"),
                     synthetic=True))
    return out


def infer_phase(events: list[Event]) -> str:
    """Best-guess phase when no explicit phase event exists."""
    types = {e.type for e in events}
    statuses = {e.get("status") for e in events if e.type.startswith("hyp")}
    if "deposit" in types or ("finding" in types and "claim" in types):
        return "cascade"
    if "finding" in types or "proven" in statuses:
        return "weaponization"
    if "probe" in types:
        return "evaluation"
    return "ideation"


def load_run(root: Path, commons: Path | None = None, target: str | None = None,
             jsonl_reader=None) -> list[Event]:
    """All events for a run directory, time-ordered, with an inferred phase if none is explicit.

    ``jsonl_reader(path) -> list[Event]`` lets the live source read JSONL through its tailers
    so no line appended between the initial load and the first watch tick is lost.
    """
    events: list[Event] = []
    for p in discover(root):
        if jsonl_reader is not None and classify(p) == "events":
            events.extend(jsonl_reader(p))
        else:
            events.extend(events_for_file(p, root))
    if commons is not None and target:
        claims = commons / target / "claims.md"
        if claims.is_file():
            events.extend(events_for_file(claims, commons))
        dep_dir = commons / "_deposits"
        if dep_dir.is_dir():
            for p in sorted(dep_dir.glob("*.md")):
                if target.lower() in p.read_text(encoding="utf-8", errors="replace")[:400].lower():
                    events.extend(deposit_events(p, target))
    events.sort(key=lambda e: e.ts)
    if events and not any(e.type == "phase" for e in events):
        last = events[-1].ts
        events.append(Event("phase", last, None, None, {"name": infer_phase(events)}, synthetic=True))
    return events
