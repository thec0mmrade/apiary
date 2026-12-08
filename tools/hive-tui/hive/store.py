"""The single reducer: dashboard State = fold(events).

The reducer is idempotent per entity ID, so the same fact arriving twice (once
from ``events.jsonl`` and once synthesized from markdown) is counted once.
"""

from __future__ import annotations

from collections import Counter, deque
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Iterable

from .events import EPOCH, PHASES, Event
from .model import Anomaly, Deposit, Finding, Forager, Hypothesis, LogLine

RATE_WINDOW = timedelta(seconds=10)
PACING_LIMIT = 1.0  # req/s/domain, SKILL.md hard rules
LOG_MAX = 2000


def _int(value, default: int = 0) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


@dataclass
class State:
    run_id: str = ""
    objective: str = ""
    hunt: str = ""
    target: str = ""
    phase: str = "ideation"
    outcome: str = ""
    started: datetime = EPOCH
    now: datetime = EPOCH
    budget_used: int = 0
    budget_max: int = 0
    foragers: dict[str, Forager] = field(default_factory=dict)
    hypotheses: dict[str, Hypothesis] = field(default_factory=dict)
    findings: dict[str, Finding] = field(default_factory=dict)
    anomalies: dict[str, Anomaly] = field(default_factory=dict)
    deposits: list[Deposit] = field(default_factory=list)
    probes: dict[str, str | None] = field(default_factory=dict)  # eid -> forager
    probe_verdicts: Counter = field(default_factory=Counter)
    log: deque = field(default_factory=lambda: deque(maxlen=LOG_MAX))
    version: int = 0  # bumps on every applied event; UI uses it to skip redundant redraws
    log_seq: int = 0  # total log lines ever appended (the deque may have dropped old ones)
    last_event: Event | None = None

    # ------------------------------------------------------------------ derived
    def status_counts(self) -> Counter:
        return Counter(h.status for h in self.hypotheses.values())

    def rate(self, forager: str | None = None) -> float:
        """Probes per second over the trailing window, relative to the latest event time."""
        cutoff = self.now - RATE_WINDOW
        if forager is not None:
            fg = self.foragers.get(forager)
            times = fg.probe_times if fg else []
        else:
            times = [t for f in self.foragers.values() for t in f.probe_times]
        n = sum(1 for t in times if t > cutoff)
        return n / RATE_WINDOW.total_seconds()

    def pacing_violations(self) -> list[str]:
        return [fid for fid in self.foragers if self.rate(fid) > PACING_LIMIT]

    def rate_series(self, forager: str | None, buckets: int = 30, width_s: float = 2.0) -> list[float]:
        """Probe counts per bucket for a sparkline, newest bucket last."""
        if forager is not None:
            fg = self.foragers.get(forager)
            times = fg.probe_times if fg else []
        else:
            times = [t for f in self.foragers.values() for t in f.probe_times]
        out = [0.0] * buckets
        for t in times:
            age = (self.now - t).total_seconds()
            idx = buckets - 1 - int(age // width_s)
            if 0 <= idx < buckets:
                out[idx] += 1
        return out

    # ------------------------------------------------------------------ reducer
    def _forager(self, fid: str | None) -> Forager | None:
        if not fid:
            return None
        fg = self.foragers.get(fid)
        if fg is None:
            fg = self.foragers[fid] = Forager(id=fid)
        return fg

    def _log(self, ev: Event, kind: str, text: str) -> None:
        self.log.append(LogLine(ev.ts, kind, text, ev.forager))
        self.log_seq += 1

    def apply(self, ev: Event) -> None:
        if ev.ts > self.now:
            self.now = ev.ts
        self.version += 1
        self.last_event = ev
        fg = self._forager(ev.forager)
        handler = getattr(self, "_on_" + ev.type.replace(".", "_"), None)
        if handler is not None:
            handler(ev, fg)

    def apply_all(self, events: Iterable[Event]) -> None:
        for ev in events:
            self.apply(ev)

    def _on_run_start(self, ev: Event, fg: Forager | None) -> None:
        self.run_id = ev.run or self.run_id
        self.objective = ev.get("objective", self.objective)
        self.hunt = ev.get("hunt", self.hunt)
        self.target = ev.get("target", self.target)
        if ev.get("budget") is not None and fg is None:
            self.budget_max = _int(ev.get("budget"), self.budget_max)
        if self.started == EPOCH:
            self.started = ev.ts
        self._log(ev, "phase", f"run start: {self.objective or self.run_id} [{self.hunt or '?'} hunt]")

    def _on_phase(self, ev: Event, fg: Forager | None) -> None:
        name = str(ev.get("name", "")).lower()
        if name not in PHASES:
            return
        if fg is not None:
            changed = fg.phase != name
            fg.phase = name
        else:
            changed = self.phase != name
        # The global phase follows the most recent phase change from anyone.
        self.phase = name
        if changed:
            self._log(ev, "phase", f"phase -> {name}")

    def _on_claim(self, ev: Event, fg: Forager | None) -> None:
        fg = self._forager(ev.get("id") or ev.forager)
        if fg is None:
            return
        old = fg.status
        fg.lead = ev.get("lead", fg.lead)
        fg.status = ev.get("status", fg.status)
        fg.claimed_at = ev.get("claimed_at", fg.claimed_at)
        fg.notes = ev.get("notes", fg.notes)
        if ev.get("budget") is not None:
            fg.budget_max = _int(ev.get("budget"), fg.budget_max)
        if old != fg.status or not ev.synthetic:
            kind = "good" if fg.status == "resolved" else "warn" if fg.status == "contested" else "info"
            self._log(ev, kind, f"{fg.id} lease {fg.status}: {fg.lead[:60]}")

    def _on_hyp_new(self, ev: Event, fg: Forager | None) -> None:
        hid = ev.get("id")
        if not hid:
            return
        h = self.hypotheses.get(hid)
        fresh = h is None
        if fresh:
            h = self.hypotheses[hid] = Hypothesis(id=hid, forager=ev.forager)
            h.history.append((ev.ts, "proposed"))
        for attr, key in (("family", "family"), ("text", "text"), ("fragment", "fragment"),
                          ("observable", "observable"), ("impact_bar", "bar")):
            if ev.get(key):
                setattr(h, attr, ev.get(key))
        if ev.get("status"):
            self._set_status(ev, h, ev.get("status"), quiet=fresh)
        if fresh:
            self._log(ev, "info", f"{hid} proposed" + (f" ({h.family})" if h.family else ""))

    def _on_hyp_status(self, ev: Event, fg: Forager | None) -> None:
        hid = ev.get("id")
        if not hid:
            return
        h = self.hypotheses.get(hid)
        if h is None:
            h = self.hypotheses[hid] = Hypothesis(id=hid, forager=ev.forager)
        self._set_status(ev, h, ev.get("status", h.status))

    def _set_status(self, ev: Event, h: Hypothesis, status: str, quiet: bool = False) -> None:
        status = str(status).lower()
        if status == h.status:
            return
        h.status = status
        h.history.append((ev.ts, status))
        if quiet and status == "proposed":
            return
        kind = {"proven": "good", "failed": "bad", "parked": "bad", "anomaly": "warn", "flagged": "warn"}.get(status, "info")
        self._log(ev, kind, f"{h.id} -> {status}")

    def _on_probe(self, ev: Event, fg: Forager | None) -> None:
        eid = ev.get("eid")
        if eid and eid in self.probes:
            return
        if eid:
            self.probes[eid] = ev.forager
        verdict = ev.get("verdict", "clean")
        self.probe_verdicts[verdict] += 1
        if fg is not None:
            fg.probe_times.append(ev.ts)
            if len(fg.probe_times) > 5000:
                del fg.probe_times[:1000]
        hid = ev.get("hyp")
        if hid and hid in self.hypotheses and eid:
            ev_list = self.hypotheses[hid].evidence
            if eid not in ev_list:
                ev_list.append(eid)
        if verdict == "flag":
            self._log(ev, "warn", f"{eid or 'probe'} FLAG" + (f" on {hid}" if hid else ""))

    def _on_anomaly(self, ev: Event, fg: Forager | None) -> None:
        aid = ev.get("id")
        if not aid or aid in self.anomalies:
            return
        self.anomalies[aid] = Anomaly(aid, ev.get("fingerprint", ""), ev.forager, ev.ts)
        self._log(ev, "warn", f"anomaly {aid}: {ev.get('fingerprint', '')}")

    def _on_finding(self, ev: Event, fg: Forager | None) -> None:
        fid = ev.get("id")
        if not fid:
            return
        f = self.findings.get(fid)
        fresh = f is None
        if fresh:
            f = self.findings[fid] = Finding(id=fid, forager=ev.forager, ts=ev.ts)
        f.bar = ev.get("bar", f.bar)
        f.cls = ev.get("class", f.cls)
        f.status = ev.get("status", f.status)
        f.hyp = ev.get("hyp", f.hyp)
        f.novelty = ev.get("novelty", f.novelty)
        if fresh:
            self._log(ev, "good", f"FINDING {fid} [{f.bar}] {f.cls}")

    def _on_deposit(self, ev: Event, fg: Forager | None) -> None:
        d = Deposit(ev.get("target", ""), ev.get("file", ""), ev.get("ref", ""), ev.forager, ev.ts)
        key = (d.target, d.file, d.ref, d.forager)
        if any((x.target, x.file, x.ref, x.forager) == key for x in self.deposits):
            return
        self.deposits.append(d)
        self._log(ev, "info", f"deposit -> {d.target}/{d.file}" + (f" ({d.ref})" if d.ref else ""))

    def _on_budget(self, ev: Event, fg: Forager | None) -> None:
        used, mx = _int(ev.get("used")), _int(ev.get("max"))
        if fg is not None:
            fg.budget_used = used
            if mx:
                fg.budget_max = mx
            self.budget_used = sum(f.budget_used for f in self.foragers.values())
            self.budget_max = sum(f.budget_max for f in self.foragers.values()) or self.budget_max
        else:
            self.budget_used = used
            if mx:
                self.budget_max = mx

    def _on_run_end(self, ev: Event, fg: Forager | None) -> None:
        outcome = ev.get("outcome", "done")
        if fg is not None:
            fg.status = fg.status if fg.status in ("resolved", "refuted", "parked", "contested") else "resolved"
            self._log(ev, "phase", f"{fg.id} finished: {outcome}")
        else:
            self.outcome = outcome
            self._log(ev, "phase", f"run end: {outcome}")


def fold(events: Iterable[Event]) -> State:
    st = State()
    st.apply_all(events)
    return st
