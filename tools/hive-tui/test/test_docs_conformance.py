"""Docs↔parser conformance: the formats the docs teach must be exactly what
the parsers accept. Every drift PR so far started as a doc example the parser
didn't understand — this file makes that divergence a test failure.

The templates' own markdown example blocks are parsed directly from the doc
files, so doc rot breaks the build too.
"""

import re
from pathlib import Path

from hive.parsers.claims import parse_claims
from hive.parsers.deposits import parse_deposit
from hive.parsers.ledger import parse_findings, parse_hypotheses
from hive.parsers.commons import parse_yields

TEMPLATES = Path(__file__).parent.parent.parent.parent / "templates"
REFERENCES = Path(__file__).parent.parent.parent.parent / "references"


def _first_block(path: Path) -> str:
    m = re.search(r"```markdown\n(.*?)```", path.read_text(), re.DOTALL)
    assert m, f"no markdown block in {path}"
    return m.group(1)


def test_finding_template_block_parses():
    recs = parse_findings(_first_block(TEMPLATES / "finding.md"))
    assert any(r.id == "F-0004" and r.status == "impact-proven" and r.bar == "I1"
               for r in recs)
    assert any(r.hyp == "H-0007-003" for r in recs)


def test_hypothesis_template_block_parses():
    recs = parse_hypotheses(_first_block(TEMPLATES / "hypothesis.md"))
    assert any(r.id == "H-0007-003" for r in recs)


def test_stigmergy_canon_covers_observed_agent_shapes():
    """The 'Formats the hive reads' canon must teach every shape the live
    campaign actually produced (2026-12-08 rounds A–D)."""
    text = REFERENCES.joinpath("stigmergy.md").read_text()
    canon = text.split("### Formats the hive reads")[1]
    for shape in ("H-0007-003", "HP-1", "H-F3-1",        # hypothesis ids
                  "F-NNNN", "FIND-*", "FIND-4",           # finding ids
                  "## FIND-4 · I5 ·",                     # bar-in-heading
                  "REFUTED",                              # title-status mapping
                  "VERY HIGH", "LOW-MED",                 # yields qualifiers
                  "budget sub-cap",                       # claims column rename
                  "Proposed KB rows", "Lead status updates",  # deposit paraphrases
                  "`cap` is not `max`", "`dest` is not `file`", "`note` is not `fingerprint`"):
        assert shape in canon, f"canon missing: {shape!r}"


def test_canon_examples_parse():
    """Every format line taught in the canon must parse with the real parsers."""
    hyp = parse_hypotheses(
        "## H-F3-1 · MED · L-2 presign method/path/query smuggling\n"
        "- **Hypothesis**: presigned GET replayed as POST escapes scope.\n"
        "\n"
        "## HP-1 · HIGH · svcacct-family-ops\n"
        "- **Hypothesis**: sibling svcaccts enumerable.\n")
    assert [r.id for r in hyp] == ["H-F3-1", "HP-1"]

    find = parse_findings(
        "## FIND-4 · I5 · RevokeTokens parent-fallback destroys the parent's STS fleet\n"
        "- **Hypothesis**: H-F1-2\n"
        "\n"
        "## FIND-F2-D4 · L-21 REFUTED (protective) — s3:signatureAge ordering is correct (H-F2-8)\n"
        "- **Hypothesis**: client-computed age.\n")
    assert find[0].id == "FIND-4" and find[0].bar == "I5" and find[0].hyp == "H-F1-2"
    assert find[1].status == "refuted"

    yld = parse_yields(
        "# YIELDS — t\n\n## Recorded\n\n"
        "- parentage-fallback family: VERY HIGH — two I5-class forms and one I2 form\n"
        "- console boundary: LOW-MED (5 closes)\n")
    fams = {y.family: y for y in yld}
    assert fams["parentage-fallback family"].crossings == 2
    assert fams["console boundary"].results.startswith("LOW-MED")

    claims = parse_claims(
        "# CLAIMS — t\n\n"
        "| forager | lead(s) leased | surface family | status | budget sub-cap | brief |\n"
        "|---|---|---|---|---|---|\n"
        "| F-1 | L-14 | management plane | claimed | 40 | foragers/F-1/brief.md |\n")
    assert claims[0].claimed_by == "F-1" and claims[0].budget == 40

    dep = parse_deposit(
        "# Deposits — F-3 — for orchestrator folding\n\n"
        "## Proposed KB rows (known-behaviors.md)\n- KB-F3-1: ldap shortcuts\n"
        "\n## Lead status updates\n- L-13 CLOSED: allowed-by-design\n", "F-3")
    assert dep.count("known-behaviors") == 1 and dep.count("open-leads") == 1


def test_prompt_library_invariants():
    """prompts/ grows over time — the run contract in each template's fixed
    sections must survive every fill and every new template."""
    prompts = Path(__file__).resolve().parents[3] / "prompts"
    # Contract needles per template: universal rules everywhere; merge-bearing
    # templates carry the evidence-first rule; fan-out templates additionally
    # carry the lease/explorer protocol; extension templates carry inheritance
    # + append-only rules.
    universal = ("no hosted services", "≤1 req/s",
                 "CANONICAL FIELD NAMES ONLY", "Formats the hive reads",
                 "kill reasons", "disclosure", "cleanup ledger", "watch-tui.sh",
                 "watch-tui.ps1",
                 "Open the hive (offer once, then launch)",  # launch offer pinned too
                 "hive.launch", "Relay the launcher's output line verbatim",
                 "log the offer and the user's decision")
    merge = ("evidence-first",)
    fanout = ("loopback", "EXPLORER (mandatory)", "<TARGET>", "<PIN>", "<SUBCAPS>",
              "claims before launch", "no re-derivation")
    _CONTRACT = {
        "fanout-impact-hunt.md": universal + merge + fanout,
        "fanout-novelty-hunt.md": universal + merge + fanout
            + ("related-work check", "novelty"),
        "solo-run.md": universal + ("<HUNT>", "deposition is mandatory"),
        "campaign-extension.md": universal + merge + ("append-only", "NEW information",
            "<RUN_DIR>", "inherited law", "files-only"),
    }
    for name, needles in _CONTRACT.items():
        text = (prompts / name).read_text()
        flat = " ".join(text.split())  # contract language is whitespace-insensitive
        for needle in needles:
            if needle.startswith("<"):  # placeholder slots: exact
                assert needle in text, f"{name} lost: {needle!r}"
            else:  # contract language: case- and wrap-insensitive
                assert needle.lower() in flat.lower(), f"{name} lost: {needle!r}"
    instances = sorted((prompts / "instances").glob("*.md"))
    assert instances, "prompt library needs at least one instance"
    for inst in instances:
        text = inst.read_text()
        assert "no hosted services" in text and "≤1 req/s" in text, inst.name
        assert "Instance of" in text, f"{inst.name}: missing provenance header"
