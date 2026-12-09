import json
from datetime import datetime, timedelta, timezone

from hive import demo
from hive.events import Event, JsonlTail, parse_line
from hive.snapshot import load_run
from hive.sources import LiveSource, ReplaySource
from hive.store import State, canon_status, fold

T0 = datetime(2026, 12, 7, 14, 0, tzinfo=timezone.utc)


def ev(etype, s=0.0, fg=None, **data):
    return Event(etype, T0 + timedelta(seconds=s), fg, None, data)


def test_parse_line_rejects_garbage_and_unknown_types():
    assert parse_line("") is None
    assert parse_line("{not json") is None
    assert parse_line('{"type":"nope"}') is None
    e = parse_line('{"ts":"2026-12-07T14:00:00Z","type":"phase","name":"cascade","forager":"F-2"}')
    assert e.type == "phase" and e.forager == "F-2" and e.get("name") == "cascade"


def test_jsonl_tail_holds_partial_line_and_survives_truncation(tmp_path):
    p = tmp_path / "events-F-3.jsonl"
    p.write_text('{"type":"phase","name":"evaluation"}\n{"type":"pha', encoding="utf-8")
    tail = JsonlTail(p)
    first = tail.read_new()
    assert len(first) == 1 and first[0].forager == "F-3"  # forager from the filename
    with p.open("a", encoding="utf-8") as fh:
        fh.write('se","name":"cascade"}\n')
    assert [e.get("name") for e in tail.read_new()] == ["cascade"]
    p.write_text('{"type":"phase","name":"ideation"}\n', encoding="utf-8")  # truncated + rewritten
    assert [e.get("name") for e in tail.read_new()] == ["ideation"]


def test_reducer_is_idempotent_per_id():
    st = State()
    for _ in range(2):
        st.apply(ev("hyp.new", 1, "F-1", id="H-1", family="fam"))
        st.apply(ev("probe", 2, "F-1", eid="E-1", hyp="H-1"))
        st.apply(ev("finding", 3, "F-1", id="F-0001", bar="I5"))
        st.apply(ev("deposit", 4, "F-1", target="t", file="avoid", ref="H-1"))
    assert len(st.hypotheses) == 1 and len(st.probes) == 1 and len(st.findings) == 1 and len(st.deposits) == 1
    assert st.hypotheses["H-1"].evidence == ["E-1"]
    assert len(st.foragers["F-1"].probe_times) == 1


def test_status_history_and_phase():
    st = fold([ev("hyp.new", 0, id="H-1"), ev("hyp.status", 1, id="H-1", status="flagged"),
               ev("hyp.status", 2, id="H-1", status="proven"), ev("phase", 2, name="weaponization")])
    assert [s for _, s in st.hypotheses["H-1"].history] == ["proposed", "flagged", "proven"]
    assert st.phase == "weaponization"


def test_pacing_violation_detected():
    fast = [ev("probe", i * 0.5, "F-9", eid=f"E-{i}") for i in range(30)]  # 2 req/s
    st = fold(fast)
    assert st.pacing_violations() == ["F-9"]
    slow = fold([ev("probe", i * 1.5, "F-8", eid=f"E-{i}") for i in range(30)])
    assert slow.pacing_violations() == []


def test_demo_campaign_folds_to_expected_shape():
    events = demo.build()
    st = fold(events)
    assert len(st.findings) == 3 and len(st.foragers) == 3
    assert all(fg.status == "resolved" for fg in st.foragers.values())
    assert st.outcome and st.phase == "cascade"
    assert st.pacing_violations() == []  # the demo respects the 1 req/s rule per forager
    assert events == demo.build()  # deterministic


def test_load_run_fixture(run_dir):
    st = fold(load_run(run_dir))
    assert st.objective == "Impact hunt against a fixture lab service"
    assert st.target == "fixture-lab" and st.budget_max == 50
    assert set(st.hypotheses) == {"H-0001-001", "H-0001-002", "H-0001-003"}
    assert "E-F1-001" in st.probes and st.probes["E-F1-001"] == "F-1"  # forager from subdirectory
    assert st.probes["E-000003"] is None
    assert "F-0001" in st.findings and st.phase == "evaluation"
    assert any(a.fingerprint == "varying-status-on-repeat" for a in st.anomalies.values())


def test_replay_advance_seek_and_gap_compression():
    events = [ev("probe", 0, "F-1", eid="E-1"), ev("probe", 3600, "F-1", eid="E-2"), ev("probe", 3601, "F-1", eid="E-3")]
    r = ReplaySource(events, speed=1.0, max_gap=1.0)
    assert len(r.advance(0.01)) == 1
    assert r.advance(0.5) == []
    assert len(r.advance(0.6)) == 1  # an hour-long gap is compressed to 1s
    r.paused = True
    assert r.advance(10) == []
    assert len(r.seek(1)) == 1 and r.index == 1
    r.paused = False
    assert len(r.advance(5)) == 2 and r.done


def test_live_source_picks_up_appends(run_dir):
    live = LiveSource(run_dir)
    st = fold(live.initial())
    assert "H-0001-002" in st.hypotheses
    with (run_dir / "events.jsonl").open("a", encoding="utf-8") as fh:
        fh.write(json.dumps({"ts": "2026-12-07T14:00:09Z", "type": "hyp.new", "id": "H-NEW", "family": "x"}) + "\n")
    new = live.events_for_change(run_dir / "events.jsonl")
    assert [e.get("id") for e in new] == ["H-NEW"]  # only the appended line, not a re-read
    # Markdown edits re-parse the file; the idempotent reducer counts only what changed.
    hyp_md = run_dir / "hypotheses.md"
    hyp_md.write_text(hyp_md.read_text(encoding="utf-8").replace("[status: flagged]", "[status: proven]"), encoding="utf-8")
    st.apply_all(live.events_for_change(hyp_md))
    assert st.hypotheses["H-0001-002"].status == "proven"
    assert len(st.hypotheses) == 3


def test_status_canonicalization():
    """Agents emit verbose statuses ('PASS (D0-…, 200)', 'CLOSED below-bar
    (masked)', 'BAR-CROSSER I5') — fold onto the canonical vocabulary so
    counts and filters stay meaningful."""
    from hive.store import canon_status
    assert canon_status("PASS (D0-ldap-login-u1/u2/u3, 200)") == "confirmed"
    assert canon_status("confirmed (d0-alice-own-bkt 403; code iam-store.go)") == "confirmed"
    assert canon_status("CLOSED below-bar (allowed-by-design boundary)") == "parked"
    assert canon_status("closed") == "parked"
    assert canon_status("BAR-CROSSER I5") == "proven"
    assert canon_status("impact-proven") == "proven"
    assert canon_status("WRONG-INFORMATIVE: openid sets enabled=true unconditionally") == "failed"
    assert canon_status("proposed") == "proposed"
    st = fold([ev("hyp.status", id="H-9", status="CLOSED below-bar (masked)")])
    assert st.hypotheses["H-9"].status == "parked"


def test_anomaly_fingerprint_from_note():
    """The heartbeat convention carries the fingerprint in 'note'."""
    st = fold([ev("anomaly", id="AN-X-1", note="budget overrun +2 (37/35): arithmetic error")])
    assert st.anomalies["AN-X-1"].fingerprint.startswith("budget overrun +2")


def test_deposit_note_shaped_events():
    """Note-shaped deposit events carry the destination in 'dest' and the
    summary in 'note'; fully-empty ones are not displayable."""
    st = fold([ev("deposit", fg="F-2", dest="foragers/F-2/deposits.md",
                  note="round-D drafts: KB-F2-1..4, A-F2-6"),
               ev("deposit", fg="ORCH-C", note="note-only deposit announcement")])
    assert st.deposits[0].file == "foragers/F-2/deposits.md"
    assert st.deposits[0].ref.startswith("round-D drafts")
    # A note-only event keeps its note as the ref (count stays accurate);
    # one with no displayable fields at all is skipped.
    assert st.deposits[1].file == "" and "note-only" in st.deposits[1].ref
    st2 = fold([ev("deposit", fg="ORCH-C")])
    assert st2.deposits == []


def test_budget_orchestrator_total_not_double_counted():
    """The orchestrator's budget event restates the foragers' round total;
    summing both inflates the envelope (live: '184/115')."""
    evs = [
        ev("claim", id="F-1", budget=45), ev("claim", id="F-2", budget=45),
        ev("claim", id="F-3", budget=30),
        ev("budget", fg="F-1", used=29), ev("budget", fg="F-2", used=41),
        ev("budget", fg="F-3", used=30),
        ev("budget", fg="ORCH-C", used=100),  # round total, no max
        # round D: new sub-caps, a max-only global event (must not zero 'used'),
        ev("claim", id="F-1", budget=40), ev("claim", id="F-2", budget=40),
        ev("claim", id="F-3", budget=35),
        ev("budget", used=99, max=120),  # global note-shaped, no used key impact
        ev("budget", fg="F-2", used=39), ev("budget", fg="F-3", used=37),
        ev("budget", fg="F-1", used=31),
    ]
    st = fold(evs)
    assert st.budget_used == 107 and st.budget_max == 115
    assert st.foragers["ORCH-C"].budget_used == 100 and st.foragers["ORCH-C"].budget_max == 0


def test_finding_empty_fields_do_not_clobber():
    """A later re-report ('FIND-x extension' heading re-parse) with empty
    bar/hyp must not erase the heartbeat's values."""
    st = fold([ev("finding", id="FIND-2", bar="I2", hyp="HP-5", **{"class": "ak-existence-oracle"}),
               ev("finding", id="FIND-2", bar="", hyp="", **{"class": ""})])
    f = st.findings["FIND-2"]
    assert f.bar == "I2" and f.hyp == "HP-5" and f.cls == "ak-existence-oracle"


def test_forager_filename_attribution_is_normalized():
    """Foragers that omit the 'forager' field in their lines are attributed by
    filename — the raw stem must not fork the identity (events-F1.jsonl →
    F-1, not 'F1'; observed live: two bees, split budget, 180/120 envelope)."""
    from hive.events import forager_from_filename, read_events
    from pathlib import Path
    import json as _json
    assert forager_from_filename(Path("events-F1.jsonl")) == "F-1"
    assert forager_from_filename(Path("events-F4.jsonl")) == "F-4"
    assert forager_from_filename(Path("events-F-3.jsonl")) == "F-3"
    p = Path("/tmp/opencode/events-F2.jsonl")
    p.write_text('{"ts":"2026-12-09T04:00:00Z","type":"probe","eid":"E-1"}\n', encoding="utf-8")
    evs = read_events(p)
    assert evs[0].forager == "F-2"  # attributed despite 'forager' absent in the line


def test_claims_forager_cell_with_role_descriptor():
    """claims.md cells may carry role descriptors — 'F-4 (EXPLORER)' is the
    forager F-4, not a fifth bee."""
    from hive.parsers.claims import parse_claims
    claims = parse_claims(
        "# CLAIMS — t\n\n"
        "| forager | lead(s) leased | status | budget sub-cap |\n"
        "|---|---|---|---|\n"
        "| F-1 | token lifecycle | claimed | 30 |\n"
        "| F-4 (EXPLORER) | unmarked territory | claimed | 30 |\n")
    assert [c.claimed_by for c in claims] == ["F-1", "F-4"]
    assert claims[1].budget == 30


def test_forager_phase_boot_does_not_regress_run_phase():
    """Foragers boot-announce their own session stage ('ideation') after the
    orchestrator moved the run to evaluation — the run phase must not go
    backward on a forager's word; a forager may still advance it."""
    st = fold([ev("phase", name="evaluation"),
               ev("phase", s=1, fg="F-2", name="ideation"),
               ev("phase", s=2, fg="F-3", name="ideation")])
    assert st.phase == "evaluation"          # run phase held
    assert st.foragers["F-2"].phase == "ideation"  # forager's own stage recorded
    st2 = fold([ev("phase", name="evaluation"),
                ev("phase", s=1, fg="F-2", name="cascade")])
    assert st2.phase == "cascade"            # a forager may advance the run
    # run-level events always speak for the run, even backward (round restarts)
    st3 = fold([ev("phase", name="cascade"), ev("phase", s=1, name="ideation")])
    assert st3.phase == "ideation"


def test_forager_identity_does_not_inflate_envelope():
    """End-to-end from the live failure: filename 'F1' + claims 'F-1' +
    'F-4 (EXPLORER)' must fold to four foragers and a 120-probe envelope."""
    from hive.events import Event, read_events
    from pathlib import Path
    p = Path("/tmp/opencode/events-F1.jsonl")
    p.write_text('{"ts":"2026-12-09T03:53:48Z","type":"budget","used":"10","max":"30"}\n'
                 '{"ts":"2026-12-09T03:54:00Z","type":"probe","eid":"E-F1-012"}\n', encoding="utf-8")
    st = State()
    st.apply(Event("claim", data={"id": "F-1", "budget": 30}))
    st.apply(Event("claim", data={"id": "F-4", "budget": 30}))
    for e in read_events(p):
        st.apply(e)
    assert set(st.foragers) == {"F-1", "F-4"}
    assert st.budget_used == 10 and st.budget_max == 60


def test_lease_vocabulary_statuses_and_candidate_findings():
    """Forgejo round-1 drift: foragers used lease vocabulary for hypothesis
    statuses ('resolved', 'resolved-below-bar') and filed FIND-2 as
    'I5-candidate' — both must land in honest canonical buckets."""
    assert canon_status("resolved") == "parked"
    assert canon_status("resolved-below-bar") == "parked"
    st = fold([ev("finding", id="FIND-2", bar="I5"),
               Event("hyp.status", data={"id": "H-9", "status": "resolved-below-bar"})])
    assert st.hypotheses["H-9"].status == "parked"
