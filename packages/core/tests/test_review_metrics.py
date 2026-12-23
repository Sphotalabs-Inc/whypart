"""Opt-in local counts of what a person was asked about, and what they answered."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

import pytest
from whypart_core.decisions.format import DECISIONS_DIR, decision_filename, write_decision_file
from whypart_core.decisions.service import ApproveError
from whypart_core.metrics import METRICS_PATH, MetricEvent, MetricValue, emit, load_metrics
from whypart_core.models.decision import (
    AiTool,
    DecisionFrontmatter,
    DecisionOversight,
    DecisionRecord,
)
from whypart_core.models.review import ReviewKind
from whypart_core.review_level import ReviewLevel, write_review_level
from whypart_core.views import build_ledger_view
from whypart_core.views.review_metrics import give_verdict

pytestmark = pytest.mark.phase_5


@pytest.fixture
def metrics_on(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("WHYPART_METRICS", "1")


def _write(root: Path, decision_id: str, *loci: str) -> None:
    record = DecisionRecord(
        frontmatter=DecisionFrontmatter(
            id=decision_id,
            ai_tool=AiTool.NONE,
            oversight=DecisionOversight.PENDING,
            context=f"question {decision_id}",
            choice=f"choice {decision_id}",
            justifies=list(loci),
        ),
        body="",
    )
    write_decision_file(root / DECISIONS_DIR / decision_filename(decision_id), record)


def _approve(root: Path, decision_id: str, verdict: DecisionOversight) -> DecisionRecord:
    return give_verdict(
        decision_id,
        root=root,
        verdict=verdict,
        approved_by="alice",
        approved_at=datetime.now(UTC),
    )


def _events(root: Path, event: MetricEvent) -> list[dict[str, MetricValue]]:
    return [e for e in load_metrics(root) if e["event"] == event.value]


def test_unknown_values_are_dropped(tmp_path: Path, metrics_on: None) -> None:
    emit(
        tmp_path,
        MetricEvent.VERDICT_GIVEN,
        decision="rename the billing table",
        reason="because",
        verdict="pending",
        level="loud",
        note="free text",
    )

    assert load_metrics(tmp_path) == [{"event": "verdict_given"}]
    assert "billing" not in (tmp_path / METRICS_PATH).read_text(encoding="utf-8")


@pytest.mark.parametrize(
    ("field", "value"),
    [("reason", kind.value) for kind in ReviewKind]
    + [("level", level.value) for level in ReviewLevel]
    + [("verdict", "reviewed"), ("verdict", "modified"), ("verdict", "rejected")]
    + [("decision", "dec_a1_b2")],
)
def test_the_fixed_values_are_kept(
    tmp_path: Path, metrics_on: None, field: str, value: str
) -> None:
    emit(tmp_path, MetricEvent.REVIEW_FLAGGED, **{field: value})

    assert load_metrics(tmp_path) == [{"event": "review_flagged", field: value}]


def test_a_flagged_record_is_counted_once_for_each_reason(tmp_path: Path, metrics_on: None) -> None:
    _write(tmp_path, "dec_both", "app/auth.py:1-2")
    _write(tmp_path, "dec_plain", "app/ui.py:1-2")
    (tmp_path / ".whypart" / "policy.yml").write_text(
        "rules:\n  - id: app\n    when: { paths: ['app/auth.py'] }\n"
        "    require: { oversight: reviewed }\n",
        encoding="utf-8",
    )

    build_ledger_view(tmp_path)
    build_ledger_view(tmp_path)

    flagged = _events(tmp_path, MetricEvent.REVIEW_FLAGGED)
    assert sorted((e["decision"], e["reason"], e["level"]) for e in flagged) == [
        ("dec_both", "policy_path", "standard"),
        ("dec_both", "sensitive_path", "standard"),
    ]
    written = (tmp_path / METRICS_PATH).read_text(encoding="utf-8")
    assert "auth" not in written and "question" not in written


def test_a_record_the_level_leaves_out_is_still_counted_with_that_level(
    tmp_path: Path, metrics_on: None
) -> None:
    _write(tmp_path, "dec_secret", "app/auth.py:1-2")
    write_review_level(tmp_path, ReviewLevel.MINIMAL)

    build_ledger_view(tmp_path)

    assert [e["level"] for e in _events(tmp_path, MetricEvent.REVIEW_FLAGGED)] == ["minimal"]


@pytest.mark.parametrize(
    "verdict",
    [DecisionOversight.REVIEWED, DecisionOversight.MODIFIED, DecisionOversight.REJECTED],
)
def test_a_verdict_is_counted_with_what_the_record_was_flagged_for(
    tmp_path: Path, metrics_on: None, verdict: DecisionOversight
) -> None:
    _write(tmp_path, "dec_secret", "app/auth.py:1-2")

    record = _approve(tmp_path, "dec_secret", verdict)

    assert record.frontmatter.oversight is verdict
    assert _events(tmp_path, MetricEvent.VERDICT_GIVEN) == [
        {
            "event": "verdict_given",
            "decision": "dec_secret",
            "level": "standard",
            "verdict": verdict.value,
        }
    ]
    # No view was built first: the verdict still says why this one was asked about.
    assert [e["reason"] for e in _events(tmp_path, MetricEvent.REVIEW_FLAGGED)] == [
        "sensitive_path"
    ]


def test_a_verdict_on_an_unflagged_record_has_no_flag(tmp_path: Path, metrics_on: None) -> None:
    _write(tmp_path, "dec_plain", "app/ui.py:1-2")

    _approve(tmp_path, "dec_plain", DecisionOversight.REVIEWED)

    assert len(_events(tmp_path, MetricEvent.VERDICT_GIVEN)) == 1
    assert _events(tmp_path, MetricEvent.REVIEW_FLAGGED) == []


def test_a_refused_verdict_counts_nothing(tmp_path: Path, metrics_on: None) -> None:
    _write(tmp_path, "dec_secret", "app/auth.py:1-2")

    with pytest.raises(ApproveError):
        _approve(tmp_path, "dec_missing", DecisionOversight.REVIEWED)

    assert load_metrics(tmp_path) == []


def test_measuring_never_stops_a_verdict(tmp_path: Path, metrics_on: None) -> None:
    _write(tmp_path, "dec_secret", "app/auth.py:1-2")
    (tmp_path / DECISIONS_DIR / "dec_broken.md").write_text("not a record", encoding="utf-8")
    (tmp_path / METRICS_PATH).write_bytes(b"\xff\xfe not text\n")

    record = _approve(tmp_path, "dec_secret", DecisionOversight.REVIEWED)

    assert record.frontmatter.oversight is DecisionOversight.REVIEWED
    assert len(_events(tmp_path, MetricEvent.VERDICT_GIVEN)) == 1


def test_nothing_is_written_when_metrics_are_off(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("WHYPART_METRICS", raising=False)
    _write(tmp_path, "dec_secret", "app/auth.py:1-2")

    build_ledger_view(tmp_path)
    _approve(tmp_path, "dec_secret", DecisionOversight.REVIEWED)

    assert not (tmp_path / METRICS_PATH).exists()
