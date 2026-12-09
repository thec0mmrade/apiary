"""Event sources: live (file watching) and replay (timed playback with seek)."""

from __future__ import annotations

import asyncio
from datetime import timedelta
from pathlib import Path
from typing import Awaitable, Callable

from .events import Event, JsonlTail
from .snapshot import classify, deposit_events, events_for_file, load_run

Sink = Callable[[list[Event]], None]


class LiveSource:
    """Watches a run directory (and optionally commons/<target>) and emits new events."""

    def __init__(self, root: Path, commons: Path | None = None, target: str | None = None):
        self.root = root
        self.commons = commons
        self.target = target
        self._tails: dict[Path, JsonlTail] = {}

    def _tail(self, path: Path) -> list[Event]:
        tail = self._tails.get(path)
        if tail is None:
            tail = self._tails[path] = JsonlTail(path)
        return tail.read_new()

    def initial(self) -> list[Event]:
        return load_run(self.root, self.commons, self.target, jsonl_reader=self._tail)

    def events_for_change(self, path: Path) -> list[Event]:
        path = Path(path)
        if not path.is_file():
            return []
        kind = classify(path)
        if kind == "events":
            return self._tail(path)
        if self.commons is not None and self._under(path, self.commons / "_deposits"):
            return deposit_events(path, self.target or "")
        if self.commons is not None and self._under(path, self.commons):
            return events_for_file(path, self.commons) if kind == "claims" else []
        if kind is not None:
            return events_for_file(path, self.root)
        return []

    @staticmethod
    def _under(path: Path, parent: Path) -> bool:
        try:
            path.resolve().relative_to(parent.resolve())
            return True
        except ValueError:
            return False

    def watch_paths(self) -> list[Path]:
        paths = [self.root]
        if self.commons is not None and self.target:
            for p in (self.commons / self.target, self.commons / "_deposits"):
                if p.is_dir():
                    paths.append(p)
        return paths

    async def run(self, sink: Sink, stop: asyncio.Event | None = None) -> None:
        from watchfiles import awatch

        async for changes in awatch(*self.watch_paths(), stop_event=stop, debounce=200, step=50):
            batch: list[Event] = []
            for _change, p in sorted(changes, key=lambda c: c[1]):
                batch.extend(self.events_for_change(Path(p)))
            if batch:
                batch.sort(key=lambda e: e.ts)
                sink(batch)


class ReplaySource:
    """Plays a fixed, time-ordered event list against a virtual clock.

    ``max_gap`` compresses idle stretches: no wait between two events ever exceeds it
    (in virtual seconds), so a six-hour run with long pauses still replays briskly.
    """

    def __init__(self, events: list[Event], speed: float = 1.0, max_gap: float = 1.5, min_gap: float = 0.12):
        self.events = sorted(events, key=lambda e: e.ts)
        self.speed = speed
        self.max_gap = max_gap
        self.min_gap = min_gap
        self.paused = False
        self.index = 0
        self._wait = 0.0  # virtual seconds until the next event is due

    @property
    def done(self) -> bool:
        return self.index >= len(self.events)

    @property
    def progress(self) -> float:
        return self.index / len(self.events) if self.events else 1.0

    def _gap_after(self, i: int) -> float:
        if i + 1 >= len(self.events):
            return 0.0
        real = (self.events[i + 1].ts - self.events[i].ts) / timedelta(seconds=1)
        return max(self.min_gap if real > 0 else 0.0, min(self.max_gap, real))

    def advance(self, dt: float) -> list[Event]:
        """Advance by ``dt`` wall seconds; return the events that became due."""
        if self.paused or self.done:
            return []
        self._wait -= dt * self.speed
        out: list[Event] = []
        while not self.done and self._wait <= 0:
            out.append(self.events[self.index])
            self._wait += self._gap_after(self.index)
            self.index += 1
        return out

    def seek(self, index: int) -> list[Event]:
        """Jump to ``index``; returns the prefix the caller should fold into a fresh state."""
        self.index = max(0, min(len(self.events), index))
        self._wait = 0.0
        return self.events[: self.index]

    def step(self, n: int) -> list[Event]:
        return self.seek(self.index + n)
