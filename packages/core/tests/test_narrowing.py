"""A later decision can change part of an older one without taking it out of force."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

import pytest
from whypart_core.decisions import load_decisions_from_dir, record_decision_to_path
from whypart_core.decisions.format import DECISIONS_DIR, read_decision_file
from whypart_core.decisions.lifecycle import RetireError, retire_decision
from whypart_core.decisions.narrowing import (
    LinkError,
    link_decision,
    narrowed_by_map,
    same_code,
)
from whypart_core.decisions.service import approve_decision
from whypart_core.models.decision import DecisionOversight, DecisionRecord, RecordDecisionInput
from whypart_core.reasoning.related import is_replacement_pair

pytestmark = pytest.mark.phase_5

WHEN = datetime(2027, 1, 1, tzinfo=UTC)


def _record(
    root: Path,
    decision_id: str,
    *,
    narrows: list[str] | None = None,
    supersedes: str | None = None,
    justifies: str = "src/a.py::f",
) -> DecisionRecord:
    inp = RecordDecisionInput(
        context="Question",
        choice=f"Choice {decision_id}",
        ai_tool="none",
        justifies=[justifies],
        decision_id=decision_id,
        narrows=narrows or [],
        supersedes=supersedes,
    )
    record, _ = record_decision_to_path(inp, root=root, recorded_at=WHEN)
    return record


def _load(root: Path) -> list[DecisionRecord]:
    return load_decisions_from_dir(root / DECISIONS_DIR)


def test_narrowing_leaves_the_older_decision_in_force_and_unwritten(tmp_path: Path) -> None:
    _record(tmp_path, "dec_old001")
    before = (tmp_path / DECISIONS_DIR / "dec_old001.md").read_bytes()
    new = _record(tmp_path, "dec_new001", narrows=["dec_old001"])

    narrowers = narrowed_by_map(_load(tmp_path))

    assert [r.frontmatter.id for r in narrowers["dec_old001"]] == ["dec_new001"]
    assert (tmp_path / DECISIONS_DIR / "dec_old001.md").read_bytes() == before
    assert is_replacement_pair(new, _load(tmp_path)[1])


def test_a_record_without_the_link_is_written_without_the_field(tmp_path: Path) -> None:
    _record(tmp_path, "dec_old001")
    assert "narrows" not in (tmp_path / DECISIONS_DIR / "dec_old001.md").read_text()


def test_a_rejected_or_retired_narrowing_no_longer_counts(tmp_path: Path) -> None:
    _record(tmp_path, "dec_old001")
    _record(tmp_path, "dec_new001", narrows=["dec_old001"])
    _record(tmp_path, "dec_new002", narrows=["dec_old001"])
    approve_decision(
        "dec_new001",
        root=tmp_path,
        verdict=DecisionOversight.REJECTED,
        approved_by="Reviewer",
        approved_at=WHEN,
    )
    retire_decision(
        "dec_new002", root=tmp_path, retired_by="Reviewer", reason="gone", retired_at=WHEN
    )

    assert narrowed_by_map(_load(tmp_path)) == {}


@pytest.mark.parametrize(
    ("narrows", "supersedes", "error"),
    [
        (["dec_new001"], None, LinkError),
        (["dec_old001"], "dec_old001", LinkError),
        (["dec_absent"], None, RetireError),
    ],
)
def test_a_bad_link_writes_nothing(
    tmp_path: Path, narrows: list[str], supersedes: str | None, error: type[Exception]
) -> None:
    _record(tmp_path, "dec_old001")
    with pytest.raises(error):
        _record(tmp_path, "dec_new001", narrows=narrows, supersedes=supersedes)
    assert not (tmp_path / DECISIONS_DIR / "dec_new001.md").exists()


def test_linking_after_recording_adds_to_the_pending_record(tmp_path: Path) -> None:
    _record(tmp_path, "dec_old001")
    _record(tmp_path, "dec_old002")
    _record(tmp_path, "dec_new001", narrows=["dec_old001"])

    link_decision("dec_new001", root=tmp_path, narrows=["dec_old002", "dec_old001"])

    written = read_decision_file(tmp_path / DECISIONS_DIR / "dec_new001.md")
    assert written.frontmatter.narrows == ["dec_old001", "dec_old002"]


def test_a_judged_record_cannot_be_linked(tmp_path: Path) -> None:
    _record(tmp_path, "dec_old001")
    _record(tmp_path, "dec_new001")
    approve_decision(
        "dec_new001",
        root=tmp_path,
        verdict=DecisionOversight.REVIEWED,
        approved_by="Reviewer",
        approved_at=WHEN,
    )
    with pytest.raises(LinkError, match="not pending"):
        link_decision("dec_new001", root=tmp_path, narrows=["dec_old001"])


@pytest.mark.parametrize(
    ("narrows", "supersedes"), [([], None), ([], "dec_new001"), (["dec_new001"], None)]
)
def test_a_link_must_name_another_decision(
    tmp_path: Path, narrows: list[str], supersedes: str | None
) -> None:
    _record(tmp_path, "dec_new001")
    with pytest.raises(LinkError):
        link_decision("dec_new001", root=tmp_path, narrows=narrows, supersedes=supersedes)


def test_same_code_offers_only_unlinked_decisions_on_a_shared_symbol(tmp_path: Path) -> None:
    _record(tmp_path, "dec_old001")
    _record(tmp_path, "dec_other1", justifies="src/a.py::g")
    _record(tmp_path, "dec_lines1", justifies="src/a.py:1-2")
    _record(tmp_path, "dec_old002")
    _record(tmp_path, "dec_new001", narrows=["dec_old002"])

    matches = same_code(_load(tmp_path), "dec_new001")

    assert [(m.record.frontmatter.id, m.shared) for m in matches] == [
        ("dec_old001", ["src/a.py::f"])
    ]
    assert same_code(_load(tmp_path), "dec_absent") == []
