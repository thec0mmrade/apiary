import json
from datetime import datetime, timedelta, timezone

from hive import demo
from hive.events import Event, JsonlTail, parse_line
from hive.snapshot import load_run
from hive.sources import LiveSource, ReplaySource
from hive.store import State, fold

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
