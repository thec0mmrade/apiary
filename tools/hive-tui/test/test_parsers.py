from conftest import COMMONS, FIXTURE_RUN, TEMPLATES

from hive.parsers.claims import parse_claims
from hive.parsers.commons import _traces, load_commons, parse_leads, parse_yields
from hive.parsers.deposits import load_deposits
from hive.parsers.evidence import parse_evidence
from hive.parsers.journal import parse_journal
from hive.parsers.ledger import parse_findings, parse_hypotheses


def read(p):
    return p.read_text(encoding="utf-8")


def test_real_memcached_claims():
    claims = parse_claims(read(COMMONS / "memcached" / "claims.md"))
    assert [c.claimed_by for c in claims] == ["F-1", "F-2", "F-3"]
    assert all(c.status == "resolved" and c.budget == 150 for c in claims)


def test_real_deposits_typed_sections():
    deps = {d.id: d for d in load_deposits(COMMONS / "_deposits")}
    f1 = deps["F-1"]
    for kind in ("avoid", "known-behaviors", "yields", "open-leads", "claims-update"):
        assert f1.count(kind) > 0, kind
    assert f1.final_status == "resolved"
    # F3 writes claims-update as a table, not bullets.
    assert deps["F-3"].final_status == "resolved"


def test_real_commons_targets():
    targets = {t.name: t for t in load_commons(COMMONS)}
    assert {"memcached", "redis", "nats", "http-desync", "generic"} <= set(targets)
    mc = targets["memcached"]
    assert mc.known and mc.avoid and mc.yields and mc.leads and len(mc.claims) == 3
    assert any(y.crossings > 0 for y in mc.yields)
    assert {l.state for l in mc.leads} >= {"active", "closed"}


def test_yields_without_crossings_column_counts_impact_classes():
    text = "| Fragment family | Results | Notes |\n|---|---|---|\n| a | F-1 bar-crossing (I5) | n |\n| b | 0 crossings | n |\n"
    rows = parse_yields(text)
    assert [r.crossings for r in rows] == [1, 0]


def test_templates_examples_are_not_parsed_as_data():
    # Template examples live in fenced blocks; they must not show up as live entries.
    assert parse_hypotheses(read(TEMPLATES / "hypothesis.md")) == []
    assert parse_findings(read(TEMPLATES / "finding.md")) == []
    assert parse_evidence(read(TEMPLATES / "evidence-log.md")) == []
    assert parse_claims(read(TEMPLATES / "claims.md")) == []


def test_fixture_hypotheses_blocks_and_table():
    hyps = {h.id: h for h in parse_hypotheses(read(FIXTURE_RUN / "hypotheses.md"))}
    assert set(hyps) == {"H-0001-001", "H-0001-002", "H-0001-003"}
    h1 = hyps["H-0001-001"]
    assert h1.status == "failed" and h1.bar == "I5" and h1.family == "fixture parsing"
    assert h1.evidence == ["E-000001", "E-000002"]
    assert hyps["H-0001-003"].status == "proposed"


def test_fixture_evidence_headers_only():
    entries = parse_evidence(read(FIXTURE_RUN / "evidence-log.md"))
    assert [e.eid for e in entries] == ["E-000001", "E-000002", "E-000003"]
    assert entries[2].flagged and entries[2].anomaly == "varying-status-on-repeat"
    assert entries[0].hyp == "H-0001-001" and entries[0].target == "fixture-lab"
    assert entries[0].ts.isoformat().startswith("2026-12-07T14:00:01")


def test_fixture_journal_and_findings():
    j = parse_journal(read(FIXTURE_RUN / "journal.md"))
    assert j.title == "Fixture lab hunt" and j.hunt == "impact" and j.phase == "evaluation"
    assert j.anomalies[0][0] == "A-0001"
    f = parse_findings(read(FIXTURE_RUN / "findings.md"))
    assert len(f) == 1 and f[0].bar == "I5" and f[0].hyp == "H-0001-002"


def test_journal_agent_shaped_header():
    """Agents paraphrase the template: h1 'Research Journal — X', keys with
    parentheticals. The parser must still extract objective, hunt and title."""
    text = (
        "# Research Journal — MinIO Multi-Principal Machinery\n"
        "\n"
        "## Session metadata\n"
        "\n"
        "- **Date started**: 2026-12-08\n"
        "- **Objective (impact hunt)**: Find and demonstrate authorization-breach\n"
        "  (I1), disclosure (I2), or cross-principal integrity (I5) results in\n"
        "  MinIO's multi-principal machinery.\n"
        "- **Probe budget**: ~120 evaluation probes.\n"
        "\n"
        "## Target pin\n"
        "\n"
        "- **Pinned release tag**: `RELEASE.2025-10-15T17-29-55Z`\n"
    )
    j = parse_journal(text)
    assert j.title == "MinIO Multi-Principal Machinery"
    assert j.objective.startswith("Find and demonstrate authorization-breach")
    assert j.hunt == "impact"  # from the key, even though the value omits it
    assert j.phase == ""


def test_journal_template_shaped_header_still_parses():
    text = (
        "# Journal: demo run\n"
        "- **Objective**: find novel desync triggers\n"
        "- **Hunt**: novelty\n"
        "- **Phase**: evaluation\n"
    )
    j = parse_journal(text)
    assert j.title == "demo run"
    assert j.objective == "find novel desync triggers"
    assert j.hunt == "novelty"
    assert j.phase == "evaluation"


def test_forager_attribution_category_vs_forager_dirs():
    """Category subdirectories (journal/, evidence/) must not become phantom
    foragers; only subdirectories naming one (F1, f-2) attribute the file."""
    from pathlib import Path
    from hive.snapshot import events_for_file, forager_for

    root = Path("/tmp/fake-run")
    assert forager_for(root / "journal.md", root) is None
    assert forager_for(root / "journal" / "journal.md", root) is None  # category dir
    assert forager_for(root / "evidence" / "evidence-log.md", root) is None
    assert forager_for(root / "foragers" / "F1" / "journal.md", root) == "F-1"
    assert forager_for(root / "foragers" / "f2" / "evidence-log.md", root) == "F-2"

    text = "# Journal: MinIO Multi-Principal Machinery\n- **Objective (impact hunt)**: find I1/I2/I5\n"
    evs = events_for_file(root / "journal" / "journal.md", root)
    # write through the real code path with a real file
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        (Path(td) / "journal").mkdir()
        p = Path(td) / "journal" / "journal.md"
        p.write_text(text, encoding="utf-8")
        evs = events_for_file(p, Path(td))
    assert evs and evs[0].type == "run.start" and evs[0].forager is None
    assert evs[0].get("objective", "").startswith("find I1/I2/I5")


def test_hypotheses_agent_batch_format():
    """Agent batch ledgers: '## HP-1 · HIGH · <family>' with PARKED/CLOSED/ANOMALY
    status words in the title and plain '- Observable:' lines."""
    text = (
        "# Hypothesis Ledger — MinIO Multi-Principal Machinery (batch 1)\n"
        "\n"
        "Impact hunt bars: I1 authz breach · I2 disclosure · I5 cross-principal integrity.\n"
        "\n"
        "## HP-1 · HIGH · Credential-kind differential matrix (S3 API)\n"
        "- **Hypothesis**: enforcement differs by credential kind (user / svcacct / STS-temp).\n"
        "- Observable: access-matrix rows for same identity differ across kinds.\n"
        "- Probes: ~25 (M1).\n"
        "\n"
        "## HP-6 · PARKED (design boundary) · Temp-to-perm credential minting\n"
        "- **Hypothesis**: unrestricted STS cred can mint a permanent svcacct for its parent.\n"
        "\n"
        "## HP-4 · CLOSED by code · Post-policy session-policy enforcement\n"
        "- **Hypothesis**: session policy enforced in PutBucketHandler IAM eval.\n"
        "\n"
        "## HP-8 · ANOMALY (below bar) · ?Action= anonymous downgrade\n"
        "- **Hypothesis**: Action query param classifies as STS, signature never verified.\n"
    )
    recs = {r.id: r for r in parse_hypotheses(text)}
    assert set(recs) == {"HP-1", "HP-6", "HP-4", "HP-8"}
    assert recs["HP-1"].status == "proposed"
    assert recs["HP-1"].family == "Credential-kind differential matrix (S3 API)"
    assert recs["HP-1"].text.startswith("enforcement differs by credential kind")
    assert recs["HP-1"].observable == "access-matrix rows for same identity differ across kinds."
    assert recs["HP-6"].status == "parked"
    assert recs["HP-6"].family == "Temp-to-perm credential minting"
    assert recs["HP-4"].status == "parked"
    assert recs["HP-8"].status == "anomaly"


def test_findings_template_ids_still_parse():
    text = (
        "## F-0001-001 [status: impact-proven]\n"
        "- **Impact bar**: I2\n"
        "- **Attack class**: disclosure\n"
        "- **Hypothesis**: H-0001-002\n"
    )
    recs = parse_findings(text)
    assert recs[0].id == "F-0001-001" and recs[0].bar == "I2" and recs[0].hyp == "H-0001-002"


def test_claims_orchestrator_columns():
    """Fan-out orchestrators write the lease table with 'forager' as the holder
    column and 'budget sub-cap' — the template's 'claimed by' vocabulary must
    not be the only accepted shape."""
    text = (
        "# CLAIMS — minio — fan-out round C (2026-12-08)\n"
        "\n"
        "| forager | lead(s) leased | surface family (disjoint) | status | budget sub-cap | brief |\n"
        "|----|------|--------|--------|------|------|\n"
        "| F-1 | L-9, L-10, L-8 + svcacct-fallback sweep | management plane | claimed | 45 | foragers/F-1/brief.md |\n"
        "| F-2 | L-3, L-1 | console/web boundary | claimed | 45 | foragers/F-2/brief.md |\n"
    )
    claims = parse_claims(text)
    assert [c.claimed_by for c in claims] == ["F-1", "F-2"]
    assert all(c.status == "claimed" for c in claims)
    assert claims[0].budget == 45 and claims[1].budget == 45
    assert claims[0].lead.startswith("L-9, L-10")


def test_commons_agent_table_and_scored_bullets():
    avoid = _traces(
        "# AVOID — minio — closed paths + kill reasons\n"
        "\n"
        "## Prior\n"
        "\n"
        "| id | path | status | kill reason | date |\n"
        "|----|------|--------|-------------|------|\n"
        "| A-1 | CVE-x: admin API env-var disclosure | fixed in < pinned | published/fixed | 2026-12-08 |\n"
        "| A-5 | S3 data-plane enforcement is kind-consistent | closed | consistent enforcement | 2026-12-08 |\n"
    )
    assert any("A-1" in t.text and "CVE-x" in t.text for t in avoid)
    assert any("A-5" in t.text for t in avoid)

    yields = parse_yields(
        "# YIELDS — minio\n"
        "\n"
        "## Yields recorded 2026-12-08\n"
        "\n"
        "- svcacct lifecycle seam: HIGH (2 findings)\n"
        "- presign replay path: LOW (enforced)\n"
    )
    fams = {y.family: y for y in yields}
    assert "svcacct lifecycle seam" in fams and "presign replay path" in fams
    assert fams["svcacct lifecycle seam"].results.startswith("HIGH")

    leads = parse_leads(
        "# OPEN-LEADS — minio — dated unworked seeds\n"
        "\n"
        "| id | seed | origin | date | status |\n"
        "|----|------|--------|------|--------|\n"
        "| L-1 | Test narrower-session-policy replay | brief | 2026-12-08 | open |\n"
        "| L-5 | mc admin user info oracle | FIND-2 sibling | 2026-12-08 | **CLOSED 2026-12-08**: resolved post-authz |"
    )
    assert len(leads) == 2
    assert leads[0].state == "active" and leads[0].text.startswith("L-1:")
    assert leads[1].state == "closed" and leads[1].date == "2026-12-08"


def test_hypotheses_forager_prefixed_ids():
    """Per-forager ledgers use forager-prefixed ids (H-F3-1) — the original
    regex accepted them; the batch-format tolerance must not regress that."""
    text = (
        "## H-F3-1 · MED · L-2 presign method/path/query smuggling\n"
        "- **Hypothesis**: presigned GET replayed as POST escapes the session scope.\n"
        "\n"
        "## H-F3-2 · HIGH · L-4 policy wildcard evaluation\n"
        "- **Hypothesis**: condition keys are client-overridable.\n"
    )
    recs = {r.id: r for r in parse_hypotheses(text)}
    assert set(recs) == {"H-F3-1", "H-F3-2"}
    assert recs["H-F3-1"].family == "L-2 presign method/path/query smuggling"
    assert recs["H-F3-1"].status == "proposed"
    assert recs["H-F3-2"].text.startswith("condition keys are client-overridable")
