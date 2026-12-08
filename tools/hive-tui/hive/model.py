"""Plain data model for a run as the dashboard sees it."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime

from .events import EPOCH

# Hypothesis status vocabulary from templates/hypothesis.md.
HYP_STATUSES = ("proposed", "flagged", "classified", "proven", "failed", "anomaly", "parked")
IMPACT_BARS = ("I1", "I2", "I3", "I4", "I5", "novelty")
IMPACT_NAMES = {
    "I1": "authorization breach",
    "I2": "disclosure",
    "I3": "memory corruption",
    "I4": "persistent exhaustion",
    "I5": "cross-client integrity",
    "novelty": "new knowledge",
}
CLAIM_STATUSES = ("claimed", "in-progress", "resolved", "refuted", "parked", "contested")


@dataclass
class Forager:
    id: str
    lead: str = ""
    status: str = "claimed"
    budget_used: int = 0
    budget_max: int = 0
    phase: str = "ideation"
    probe_times: list[datetime] = field(default_factory=list)
    claimed_at: str = ""
    notes: str = ""

    @property
    def budget_fraction(self) -> float:
        if self.budget_max <= 0:
            return 0.0
        return min(1.0, self.budget_used / self.budget_max)


@dataclass
class Hypothesis:
    id: str
    status: str = "proposed"
    family: str = ""
    forager: str | None = None
    text: str = ""
    fragment: str = ""
    observable: str = ""
    impact_bar: str = ""
    evidence: list[str] = field(default_factory=list)
    history: list[tuple[datetime, str]] = field(default_factory=list)


@dataclass
class Finding:
    id: str
    bar: str = ""
    cls: str = ""
    status: str = "impact-proven"
    forager: str | None = None
    hyp: str = ""
    novelty: str = ""
    ts: datetime = EPOCH


@dataclass
class Anomaly:
    id: str
    fingerprint: str = ""
    forager: str | None = None
    ts: datetime = EPOCH


@dataclass
class Deposit:
    target: str
    file: str
    ref: str = ""
    forager: str | None = None
    ts: datetime = EPOCH


@dataclass
class LogLine:
    ts: datetime
    kind: str  # phase | good | bad | info | warn
    text: str
    forager: str | None = None
