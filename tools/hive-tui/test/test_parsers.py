from conftest import COMMONS, FIXTURE_RUN, TEMPLATES

from hive.parsers.claims import parse_claims
from hive.parsers.commons import _traces, load_commons, parse_leads, parse_yields
from hive.parsers.deposits import load_deposits, parse_deposit
from hive.parsers.evidence import parse_evidence
from hive.parsers.journal import parse_journal
from hive.parsers.ledger import parse_findings, parse_hypotheses
from hive.snapshot import deposit_events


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


def test_findings_reject_section_headings_accept_both_conventions():
    """Live drift: agents write FIND-*; the template says F-NNNN. Section
    headings ('Duplicate-observation reinforcement', 'L-13 shape ...',
    'Below-bar / boundary notes', 'Round-C closes', hypothesis-closure
    'H-F3-1 ... CLOSED') are not findings and must not become records."""
    text = (
        "## FIND-4 · I5 · RevokeTokens parent-fallback destroys the parent's STS fleet\n"
        "- **Hypothesis**: H-F1-2\n"
        "\n"
        "## FIND-F2-D1 · I1 · user-policy condition keys are client-overridable (L-19 → H-F2-6)\n"
        "- **Hypothesis**: session-restricted keys.\n"
        "\n"
        "## F-0001-001  [status: impact-proven]\n"
        "- **Impact bar**: I2\n"
        "- **Hypothesis**: H-0001-002\n"
        "\n"
        "## FIND-F2-D4 · L-21 REFUTED (protective) — s3:signatureAge ordering is correct (H-F2-8)\n"
        "- **Hypothesis**: client-computed age.\n"
        "\n"
        "## Duplicate-observation reinforcement (merge rule applied)\n"
        "body\n"
        "## L-13 shape on the LDAP family (by-design confirm; secondary)\n"
        "body\n"
        "## Below-bar / boundary notes (recorded, not filed)\n"
        "body\n"
        "## Round-C closes without finding (kill reasons)\n"
        "body\n"
        "## H-F3-1 · L-13 family self-widening — CLOSED, allowed-by-design boundary (below bar)\n"
        "body\n"
    )
    recs = {f.id: f for f in parse_findings(text)}
    assert set(recs) == {"FIND-4", "FIND-F2-D1", "F-0001-001", "FIND-F2-D4"}
    assert recs["FIND-4"].bar == "I5"  # bar lives in the heading, not a body field
    assert recs["FIND-F2-D1"].bar == "I1" and recs["FIND-F2-D1"].hyp == "H-F2-6"
    assert recs["FIND-F2-D4"].status == "refuted" and recs["FIND-F2-D4"].hyp == "H-F2-8"


def test_hypotheses_reject_forager_and_section_headings():
    """Batch-4 section headings ('## F-1 (federated enumeration)',
    '## Round-D ...') must not become hypotheses; hypothesis ids are
    H-prefixed (H-0007-003, HP-1, HB-2, H-F3-1, H-D0-4)."""
    text = (
        "## F-1 (federated enumeration/revocation)\n"
        "(pending — assembled at merge)\n"
        "\n"
        "## Round-D setup (orchestrator)\n"
        "(pending)\n"
        "\n"
        "## HP-1 · HIGH · svcacct-family-ops\n"
        "- **Hypothesis**: sibling svcaccts enumerable.\n"
        "\n"
        "## H-D0-4 [status: confirmed]\n"
        "- **Hypothesis**: baseline sanity row.\n"
    )
    recs = {h.id: h for h in parse_hypotheses(text)}
    assert set(recs) == {"HP-1", "H-D0-4"}


def test_yields_qualified_scores_and_crossings():
    """A live run's highest-yield seam was scored 'VERY HIGH' — dropped by the
    old regex, which also fed the '0✶' crossings count."""
    yields = parse_yields(
        "# YIELDS — minio\n"
        "\n"
        "## Yields recorded 2026-12-08 (round C, fan-out)\n"
        "\n"
        "- parentage-fallback family (ParentUser standing in for authz): VERY HIGH — two I5-class"
        " destructive forms and three I2 disclosure forms\n"
        "- DenyOnly self-check shape: HIGH — FIND-5 (implied-policy enumeration)\n"
        "- console boundary: LOW-MED for findings (5 closes)\n"
    )
    fams = {y.family: y for y in yields}
    assert "parentage-fallback family (ParentUser standing in for authz)" in fams
    assert fams["parentage-fallback family (ParentUser standing in for authz)"].results.startswith("VERY HIGH")
    assert fams["parentage-fallback family (ParentUser standing in for authz)"].crossings == 2
    assert fams["DenyOnly self-check shape"].crossings == 0  # no I-token named
    assert fams["console boundary"].results.startswith("LOW-MED")


def test_deposit_events_target_hint_names_nonbuiltin_targets():
    """The hardcoded builtin list missed minio — every deposit grouped under a
    blank target. The commons directory's target name wins."""
    from pathlib import Path
    p = Path("/tmp/opencode/dep-test-minio.md")
    p.write_text(
        "# DEPOSIT — minio — round C\n\n"
        "## Known-behaviors\n\n"
        "- KB-12: empty-user family enumeration\n",
        encoding="utf-8")
    evs = deposit_events(p, "minio")
    deps = [e for e in evs if e.type == "deposit"]
    assert deps and all(e.get("target") == "minio" for e in deps)
    evs2 = deposit_events(p)  # no hint: falls back to the builtin regex (no match → '')
    deps2 = [e for e in evs2 if e.type == "deposit"]
    assert deps2 and all(e.get("target") == "" for e in deps2)


def test_deposit_paraphrased_section_titles():
    """stigmergy.md prescribes typed sections ('## avoid', '## known-behaviors',
    …) but agents paraphrase the titles — round D's F-3 wrote 'Proposed KB rows
    (known-behaviors.md)' and the parser caught only 1 of 4 trace kinds."""
    text = (
        "# Deposits — Forager F-3 (round D) — for orchestrator verification/folding\n"
        "\n"
        "## Proposed KB rows (known-behaviors.md)\n"
        "- KB-F3-1: ldap login name shortcuts resolve before policy eval\n"
        "\n"
        "## Proposed avoid.md rows (A-…)\n"
        "- A-F3-6: WS objectManager anonymous upgrade is nil-principal only\n"
        "\n"
        "## Lead status updates\n"
        "- L-13 CLOSED: family self-widening is allowed-by-design\n"
        "\n"
        "## New leads (draft-F3-D)\n"
        "- L-F3-1: OIDC lookupconfig enabled=true unconditionally\n"
        "\n"
        "## Disclosure status\n"
        "not disclosed (upstream archived)\n"
    )
    dep = parse_deposit(text, "F-3")
    counts = {k: dep.count(k) for k in ("known-behaviors", "avoid", "open-leads", "claims-update")}
    assert counts == {"known-behaviors": 1, "avoid": 1, "open-leads": 2, "claims-update": 0}
    assert dep.count("yields") == 0  # 'Disclosure status' must not leak into a trace kind


def test_findings_candidate_title_status():
    """'## FIND-2 · I5-candidate · ...' — a candidate awaits confirmation and
    must not display impact-proven (Forgejo round-1 drift)."""
    recs = parse_findings(
        "## FIND-2 · I5-candidate · repo↔team detach policy asymmetry\n"
        "- **Hypothesis**: H-D0-4\n")
    assert recs[0].status == "parked" and recs[0].bar == "I5"
