"""The apiary run event stream (``events.jsonl``).

One JSON object per line, append-only. Schema: ``templates/events.md`` in the
skill repo. Events carry IDs, statuses and counts only, never payload bytes.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

EVENT_TYPES = {
    "run.start",
    "phase",
    "claim",
    "hyp.new",
    "hyp.status",
    "probe",
    "anomaly",
    "finding",
    "deposit",
    "budget",
    "run.end",
}

PHASES = ("ideation", "evaluation", "weaponization", "cascade")

EPOCH = datetime(1970, 1, 1, tzinfo=timezone.utc)


def parse_ts(value: Any) -> datetime:
    """Parse an ISO-8601 timestamp (or bare date). Naive values are taken as UTC."""
    if isinstance(value, datetime):
        dt = value
    elif not value:
        return EPOCH
    else:
        text = str(value).strip().replace("Z", "+00:00")
        try:
            dt = datetime.fromisoformat(text)
        except ValueError:
            return EPOCH
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt


@dataclass
class Event:
    type: str
    ts: datetime = EPOCH
    forager: str | None = None
    run: str | None = None
    data: dict[str, Any] = field(default_factory=dict)
    synthetic: bool = False  # derived from markdown rather than read from events.jsonl

    def get(self, key: str, default: Any = None) -> Any:
        return self.data.get(key, default)

    @classmethod
    def from_dict(cls, raw: dict[str, Any], forager: str | None = None) -> "Event":
        raw = dict(raw)
        etype = str(raw.pop("type", ""))
        ts = parse_ts(raw.pop("ts", None))
        fg = raw.pop("forager", None) or forager
        run = raw.pop("run", None)
        return cls(type=etype, ts=ts, forager=fg, run=run, data=raw)

    def to_dict(self) -> dict[str, Any]:
        out: dict[str, Any] = {"ts": self.ts.isoformat().replace("+00:00", "Z"), "type": self.type}
        if self.run:
            out["run"] = self.run
        out["forager"] = self.forager
        out.update(self.data)
        return out


def parse_line(line: str, forager: str | None = None) -> Event | None:
    """Parse one JSONL line; returns None for blank, malformed or unknown-type lines."""
    line = line.strip()
    if not line:
        return None
    try:
        raw = json.loads(line)
    except json.JSONDecodeError:
        return None
    if not isinstance(raw, dict) or raw.get("type") not in EVENT_TYPES:
        return None
    return Event.from_dict(raw, forager=forager)


def forager_from_filename(path: Path) -> str | None:
    """``events-F-1.jsonl`` → ``F-1``; ``events.jsonl`` → None.

    The stem suffix is normalized (``F1`` → ``F-1``): foragers that omit the
    ``forager`` field inside their lines are attributed by filename, and the
    raw stem must not fork the forager's identity (observed live: claims said
    ``F-1`` while ``events-F1.jsonl`` attributed to ``F1`` — two bees, a
    split budget, an inflated envelope)."""
    stem = path.stem
    if stem.startswith("events-") and len(stem) > len("events-"):
        from .parsers import norm_forager  # deferred: parsers import events
        return norm_forager(stem[len("events-"):])
    return None


def read_events(path: Path) -> list[Event]:
    forager = forager_from_filename(path)
    text = path.read_text(encoding="utf-8", errors="replace")
    return [e for e in (parse_line(l, forager) for l in text.splitlines()) if e]


class JsonlTail:
    """Incremental reader for an append-only JSONL file.

    Holds back a trailing partial line (a writer mid-append) until it is completed.
    Restarts from zero if the file shrinks (truncated or replaced).
    """

    def __init__(self, path: Path):
        self.path = path
        self.offset = 0
        self.forager = forager_from_filename(path)

    def read_new(self) -> list[Event]:
        try:
            size = self.path.stat().st_size
        except FileNotFoundError:
            return []
        if size < self.offset:
            self.offset = 0
        if size == self.offset:
            return []
        with self.path.open("rb") as fh:
            fh.seek(self.offset)
            chunk = fh.read()
        last_nl = chunk.rfind(b"\n")
        if last_nl < 0:
            return []
        complete = chunk[: last_nl + 1]
        self.offset += len(complete)
        lines = complete.decode("utf-8", errors="replace").splitlines()
        return [e for e in (parse_line(l, self.forager) for l in lines) if e]


def sort_events(events: Iterable[Event]) -> list[Event]:
    """Stable sort by timestamp (events at the same instant keep file order)."""
    return sorted(events, key=lambda e: e.ts)
