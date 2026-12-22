"""An agent is told when the decisions it is given clash with each other."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

import pytest
from whypart_core.decisions.format import DECISIONS_DIR
from whypart_core.decisions.service import approve_decision, load_decisions_from_dir
from whypart_core.models.decision import DecisionOversight
from whypart_core.models.reasoning import Severity
from whypart_core.reasoning.dismissals import add_dismissal, pair_fingerprint, pair_key
from whypart_core.reasoning.verdicts import StoredVerdict, write_verdicts
from whypart_mcp.tools import call_decisions_for, call_query_decisions, call_record_decision

NOW = datetime(2026, 12, 1, tzinfo=UTC)
PATH = "src/time.py"


def _record(root: Path, decision_id: str, choice: str) -> None:
    call_record_decision(
        root,
        context="Timestamp timezone",
        choice=choice,
        alternatives_rejected=["other"],
        ai_tool="claude",
        model="m",
        justifies=[f"{PATH}:1-2"],
        decision_id=decision_id,
    )


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    (tmp_path / "src").mkdir()
    (tmp_path / PATH).write_text("a = 1\nb = 2\n", encoding="utf-8")
    _record(tmp_path, "dec_utc001", "Store UTC")
    _record(tmp_path, "dec_loc001", "Store local time")
    a, b = sorted(load_decisions_from_dir(tmp_path / DECISIONS_DIR), key=lambda r: r.frontmatter.id)
    verdict = StoredVerdict(
        same_question=True,
        compatible=False,
        question="Which timezone",
        reason="UTC and local cannot both hold",
        severity=Severity.HIGH,
        decision_a=a.frontmatter.id,
        decision_b=b.frontmatter.id,
        fingerprint=pair_fingerprint(a, b),
        model="m",
        judged_at=NOW,
    )
    write_verdicts(tmp_path, {pair_key(a.frontmatter.id, b.frontmatter.id): verdict})
    return tmp_path


def _marks(hits: list[dict[str, object]]) -> dict[object, list[str]]:
    return {
        hit["id"]: [peer["id"] for peer in hit.get("conflicts_with", [])]  # type: ignore[attr-defined]
        for hit in hits
    }


@pytest.mark.phase_5
def test_both_tools_mark_each_side_of_a_judged_conflict(repo: Path) -> None:
    expected = {"dec_utc001": ["dec_loc001"], "dec_loc001": ["dec_utc001"]}
    for_file = call_decisions_for(repo, paths=[PATH])["decisions"]
    queried = call_query_decisions(repo, query="Timestamp")["decisions"]

    assert _marks(for_file) == expected
    assert _marks(queried) == expected
    assert for_file[0]["conflicts_with"][0]["severity"] == "high"
    assert "cannot both hold" in for_file[0]["conflicts_with"][0]["explanation"]


@pytest.mark.phase_5
def test_a_dismissed_pair_is_not_marked(repo: Path) -> None:
    records = {r.frontmatter.id: r for r in load_decisions_from_dir(repo / DECISIONS_DIR)}
    add_dismissal(
        repo,
        decision_a="dec_utc001",
        decision_b="dec_loc001",
        reason="different tables",
        fingerprint=pair_fingerprint(records["dec_utc001"], records["dec_loc001"]),
    )
    hits = call_decisions_for(repo, paths=[PATH])["decisions"]
    assert all("conflicts_with" not in hit for hit in hits)


@pytest.mark.phase_5
def test_a_rejected_side_ends_the_conflict(repo: Path) -> None:
    approve_decision(
        "dec_loc001",
        root=repo,
        verdict=DecisionOversight.REJECTED,
        approved_by="p",
        approved_at=NOW,
    )
    hits = call_decisions_for(repo, paths=[PATH])["decisions"]
    assert _marks(hits) == {"dec_utc001": []}
