"""A deterministic, clearly synthetic fan-out campaign for demo and replay.

No real target, evidence or finding is represented here: the target is a fictional
``demo-kv`` lab service, and every ID is generated.
"""

from __future__ import annotations

import random
from datetime import datetime, timedelta, timezone

from .events import Event

RUN = "demo-fanout-001"
TARGET = "demo-kv 1.0 (synthetic lab)"
FORAGERS = [
    ("F-1", "Text-protocol parser edges (tokenizer, framing)", 120),
    ("F-2", "Monitoring / side-channel flow-through sweep", 120),
    ("F-3", "Explorer: unmarked territory (expiry, lifecycle)", 120),
]
FAMILIES = {
    "F-1": ["tokenizer byte-classes", "length-prefix arithmetic", "error-path fatality"],
    "F-2": ["key-rendering channels", "telemetry streams", "dump/export formats"],
    "F-3": ["expiry semantics", "connection lifecycle", "size boundaries"],
}
# Per-forager "luck": which hypothesis numbers prove out, and with what bar.
WINNERS = {
    "F-1": {4: ("I3", "length-prefix wraparound → bounded over-read (lab)")},
    "F-2": {3: ("I5", "unescaped key in export stream → replayed command (lab)"),
            7: ("I2", "telemetry stream leaks peer keys (lab)")},
    "F-3": {},
}
FINGERPRINTS = ["text/binary-blend", "double-response", "varying-status-on-repeat", "inline-headers"]


def build(seed: int = 7) -> list[Event]:
    rnd = random.Random(seed)
    t0 = datetime(2026, 12, 7, 14, 0, tzinfo=timezone.utc)
    out: list[Event] = []

    def ev(etype: str, at: datetime, fg: str | None = None, **data) -> None:
        out.append(Event(etype, at, fg, RUN, data))

    ev("run.start", t0, objective="Fan-out impact hunt on a synthetic KV service", hunt="impact",
       target=TARGET, budget=sum(b for _, _, b in FORAGERS))
    ev("phase", t0, name="ideation")
    for fid, lead, budget in FORAGERS:
        ev("claim", t0 + timedelta(seconds=2), fid, id=fid, lead=lead, status="claimed", budget=budget)

    finding_n = 0
    for k, (fid, lead, budget) in enumerate(FORAGERS):
        t = t0 + timedelta(seconds=5 + k * 3)
        ev("claim", t, fid, id=fid, lead=lead, status="in-progress", budget=budget)
        ev("phase", t, fid, name="ideation")
        used, hyps = 0, []
        for n in range(1, 10):
            t += timedelta(seconds=rnd.uniform(3, 8))
            hid = f"H-{fid[2:]}-{n:03d}"
            fam = rnd.choice(FAMILIES[fid])
            bar = WINNERS[fid][n][0] if n in WINNERS[fid] else rnd.choice(["I2", "I3", "I4", "I5"])
            ev("hyp.new", t, fid, id=hid, family=fam, bar=bar,
               text=f"Synthetic hypothesis {n} in the {fam} family",
               fragment=f"(synthetic fragment #{rnd.randint(100, 999)} from the {fam} corpus region)",
               observable="response differs from baseline across N repeats (code-checked)")
            hyps.append((n, hid))
        t += timedelta(seconds=4)
        ev("phase", t, fid, name="evaluation")
        for n, hid in hyps:
            probes = rnd.randint(5, 14)
            flagged = n in WINNERS[fid] or rnd.random() < 0.25
            for p in range(probes):
                t += timedelta(seconds=rnd.uniform(1.1, 2.4))  # stays under 1 req/s
                used += 1
                eid = f"E-{fid[2:]}-{used:03d}"
                verdict = "baseline" if p == 0 else ("flag" if flagged and p == probes - 2 else "clean")
                ev("probe", t, fid, eid=eid, hyp=hid, verdict=verdict)
                if used % 5 == 0:
                    ev("budget", t, fid, used=used, max=budget)
            if flagged:
                ev("hyp.status", t, fid, id=hid, status="flagged")
            if rnd.random() < 0.18:
                ev("anomaly", t, fid, id=f"A-{fid[2:]}-{n:02d}", fingerprint=rnd.choice(FINGERPRINTS))
            if n in WINNERS[fid]:
                bar, cls = WINNERS[fid][n]
                t += timedelta(seconds=3)
                ev("hyp.status", t, fid, id=hid, status="classified")
                ev("phase", t, fid, name="weaponization")
                for _ in range(4):
                    t += timedelta(seconds=rnd.uniform(1.2, 2.0))
                    used += 1
                    ev("probe", t, fid, eid=f"E-{fid[2:]}-{used:03d}", hyp=hid, verdict="flag")
                ev("hyp.status", t, fid, id=hid, status="proven")
                finding_n += 1
                ev("finding", t, fid, id=f"F-DEMO-{finding_n:02d}", bar=bar, hyp=hid, **{"class": cls},
                   novelty="novel trigger (synthetic)")
                ev("phase", t, fid, name="cascade")
                ev("deposit", t, fid, target="demo-kv", file="known-behaviors", ref=f"{fid}.{finding_n}")
                ev("deposit", t, fid, target="demo-kv", file="yields", ref=f"{fid}:{bar}")
                ev("phase", t + timedelta(seconds=1), fid, name="evaluation")
            elif flagged:
                ev("hyp.status", t, fid, id=hid, status=rnd.choice(["parked", "failed"]))
                ev("deposit", t, fid, target="demo-kv", file="avoid", ref=hid)
            else:
                ev("hyp.status", t, fid, id=hid, status="failed")
        ev("budget", t, fid, used=used, max=budget)
        t += timedelta(seconds=3)
        ev("phase", t, fid, name="cascade")
        ev("deposit", t, fid, target="demo-kv", file="open-leads", ref=f"{fid}-seed")
        status = "resolved" if WINNERS[fid] or fid == "F-3" else "refuted"
        ev("claim", t, fid, id=fid, lead=lead, status=status, budget=budget)
        ev("run.end", t, fid, outcome=f"{len(WINNERS[fid])} bar crossing(s)")
    last = max(e.ts for e in out)
    ev("run.end", last + timedelta(seconds=2), outcome=f"{finding_n} findings across {len(FORAGERS)} foragers")
    out.sort(key=lambda e: e.ts)
    return out
