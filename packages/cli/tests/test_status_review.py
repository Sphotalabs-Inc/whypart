"""`whypart status` says which pending decisions need a person, and why."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from whypart_cli.main import EXIT_PASS, main
from whypart_core.decisions.format import DECISIONS_DIR, decision_filename, write_decision_file
from whypart_core.models.decision import (
    AiTool,
    DecisionFrontmatter,
    DecisionOversight,
    DecisionRecord,
)
from whypart_core.review_level import REVIEW_LEVEL_PATH

pytestmark = pytest.mark.phase_5

WHEN = datetime(2026, 12, 1, 12, 0, 0, tzinfo=UTC)


def _write(
    root: Path, decision_id: str, locus: str, *, day: int = 0, supersedes: str | None = None
) -> None:
    record = DecisionRecord(
        frontmatter=DecisionFrontmatter(
            id=decision_id,
            ai_tool=AiTool.NONE,
            oversight=DecisionOversight.PENDING,
            context=f"question {decision_id}",
            choice=f"choice {decision_id}",
            justifies=[locus],
            recorded_at=WHEN + timedelta(days=day),
            supersedes=supersedes,
        ),
        body="",
    )
    write_decision_file(root / DECISIONS_DIR / decision_filename(decision_id), record)


def _status(root: Path, capsys: pytest.CaptureFixture[str]) -> list[str]:
    assert main(["status", "--root", str(root)]) == EXIT_PASS
    return capsys.readouterr().out.splitlines()


def _listed(lines: list[str]) -> list[str]:
    """The lines under the review note."""
    start = next(i for i, line in enumerate(lines) if "need your review" in line) + 1
    listed = []
    for line in lines[start:]:
        if not line.startswith("  "):
            break
        listed.append(line)
    return listed


def test_status_names_the_level_and_why_each_decision_is_listed(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _write(tmp_path, "dec_old", "app/ui.py:1-2")
    _write(tmp_path, "dec_new", "app/auth.py:1-2", day=1, supersedes="dec_old")
    lines = _status(tmp_path, capsys)
    assert "note: 1 decision(s) need your review (level: standard); 1 more are unreviewed" in lines
    assert _listed(lines) == ["  dec_new  replaces dec_old; touches app/auth.py (sensitive path)"]


def test_status_lists_ten_oldest_first_then_says_how_many_more(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    for number in range(12):
        _write(tmp_path, f"dec_{number:02d}", "app/auth.py:1-2", day=12 - number)
    listed = _listed(_status(tmp_path, capsys))
    assert [line.split()[0] for line in listed[:10]] == [f"dec_{n:02d}" for n in range(11, 1, -1)]
    assert listed[10:] == ["  and 2 more"]


def test_status_with_nothing_to_ask_counts_the_unreviewed(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _write(tmp_path, "dec_plain", "app/ui.py:1-2")
    lines = _status(tmp_path, capsys)
    assert "note: 0 decision(s) need your review (level: standard); 1 are unreviewed" in lines
    assert _listed(lines) == []


def test_status_at_level_all_lists_a_decision_with_no_other_reason(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _write(tmp_path, "dec_plain", "app/ui.py:1-2")
    assert main(["review-level", "all", "--root", str(tmp_path)]) == EXIT_PASS
    lines = _status(tmp_path, capsys)
    assert "note: 1 decision(s) need your review (level: all)" in lines
    assert _listed(lines) == ["  dec_plain  asked about because your level is all"]


def test_status_warns_when_the_level_file_cannot_be_read(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _write(tmp_path, "dec_plain", "app/ui.py:1-2")
    (tmp_path / REVIEW_LEVEL_PATH).write_text("level: loud\n", encoding="utf-8")
    lines = _status(tmp_path, capsys)
    assert any(line.startswith("warning: cannot read the review level") for line in lines)
    assert "note: 1 decision(s) need your review (level: all)" in lines


def test_status_shows_why_the_policy_cannot_be_read(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _write(tmp_path, "dec_plain", "app/ui.py:1-2")
    (tmp_path / ".whypart" / "policy.yml").write_text("review: {}\n", encoding="utf-8")
    lines = _status(tmp_path, capsys)
    assert any(line.startswith("warning:") and "review" in line for line in lines)
    assert _listed(lines) == ["  dec_plain  the team's policy file cannot be read"]


def test_status_says_nothing_when_nothing_is_pending(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert not any("your review" in line for line in _status(tmp_path, capsys))
