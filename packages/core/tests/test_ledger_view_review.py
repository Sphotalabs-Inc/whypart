"""The ledger view says which pending decisions need a person, at their review level."""

from __future__ import annotations

from pathlib import Path

import pytest
from modules_helpers import git, write_files
from whypart_core.decisions.format import DECISIONS_DIR, decision_filename, write_decision_file
from whypart_core.models.decision import (
    AiTool,
    DecisionFrontmatter,
    DecisionOversight,
    DecisionRecord,
    DecisionStatus,
)
from whypart_core.review_level import REVIEW_LEVEL_PATH, ReviewLevel, write_review_level
from whypart_core.views import (
    build_ledger_view,
    build_ledger_view_cached,
    clear_view_cache,
    ledger_change_stamp,
    shared_dump,
)
from whypart_core.views import ledger as ledger_module
from whypart_core.views.review_need import ReviewKind, review_reasons

pytestmark = pytest.mark.phase_5


def _write(root: Path, decision_id: str, locus: str, **extra: object) -> None:
    fields: dict[str, object] = {"oversight": DecisionOversight.PENDING, **extra}
    record = DecisionRecord(
        frontmatter=DecisionFrontmatter(
            id=decision_id,
            ai_tool=AiTool.NONE,
            context=f"question {decision_id}",
            choice=f"choice {decision_id}",
            justifies=[locus],
            **fields,  # type: ignore[arg-type]
        ),
        body="",
    )
    write_decision_file(root / DECISIONS_DIR / decision_filename(decision_id), record)


def _ledger(root: Path) -> Path:
    """One sensitive, one plain, one judged, one retired."""
    _write(root, "dec_secret", "app/auth.py:1-2")
    _write(root, "dec_plain", "app/ui.py:1-2")
    _write(root, "dec_judged", "app/auth.py:3-4", oversight=DecisionOversight.REVIEWED)
    _write(root, "dec_old", "app/auth.py:5-6", status=DecisionStatus.RETIRED)
    return root


def test_each_decision_carries_its_reasons_in_words(tmp_path: Path) -> None:
    view = build_ledger_view(_ledger(tmp_path))
    by_id = {d.id: d for d in view.decisions}
    assert [(r.kind, r.detail, r.text) for r in by_id["dec_secret"].review_reasons] == [
        (ReviewKind.SENSITIVE_PATH, "app/auth.py", "touches app/auth.py (sensitive path)")
    ]
    assert by_id["dec_secret"].needs_review
    assert by_id["dec_plain"].review_reasons == [] and not by_id["dec_plain"].needs_review
    for settled in ("dec_judged", "dec_old"):
        assert by_id[settled].review_reasons == [] and not by_id[settled].needs_review


def test_counts_split_what_is_asked_from_what_is_not(tmp_path: Path) -> None:
    view = build_ledger_view(_ledger(tmp_path))
    assert view.review_level is ReviewLevel.STANDARD and view.review_warnings == []
    assert (view.counts["needs_review"], view.counts["unreviewed"]) == (1, 1)
    assert view.counts["pending_approval"] == 2


@pytest.mark.parametrize(
    ("level", "asked"),
    [(ReviewLevel.ALL, 2), (ReviewLevel.STANDARD, 1), (ReviewLevel.MINIMAL, 0)],
)
def test_the_level_changes_who_is_asked_and_nothing_else(
    tmp_path: Path, level: ReviewLevel, asked: int
) -> None:
    write_review_level(_ledger(tmp_path), level)
    view = build_ledger_view(tmp_path)
    assert view.review_level is level
    assert (view.counts["needs_review"], view.counts["unreviewed"]) == (asked, 2 - asked)
    # The reason badge stays whatever the level.
    by_id = {d.id: d for d in view.decisions}
    assert [r.kind for r in by_id["dec_secret"].review_reasons] == [ReviewKind.SENSITIVE_PATH]


def test_a_level_file_that_cannot_be_read_asks_about_all_and_says_so(tmp_path: Path) -> None:
    path = _ledger(tmp_path) / REVIEW_LEVEL_PATH
    path.write_text("level: loud\n", encoding="utf-8")
    view = build_ledger_view(tmp_path)
    assert view.review_level is ReviewLevel.ALL and view.counts["needs_review"] == 2
    assert len(view.review_warnings) == 1 and "review level" in view.review_warnings[0]


def test_a_shared_dump_keeps_the_reasons_and_drops_the_level(tmp_path: Path) -> None:
    write_review_level(_ledger(tmp_path), ReviewLevel.ALL)
    first = shared_dump(build_ledger_view(tmp_path))
    for key in ("review_level", "review_warnings", "review_levels"):
        assert key not in first
    assert "needs_review" not in first["counts"] and "unreviewed" not in first["counts"]
    assert all("needs_review" not in d for d in first["decisions"])
    assert any(d["review_reasons"] for d in first["decisions"])

    write_review_level(tmp_path, ReviewLevel.MINIMAL)
    second = shared_dump(build_ledger_view(tmp_path))
    assert {**first, "generated_at": None} == {**second, "generated_at": None}


def test_the_view_says_what_each_level_asks(tmp_path: Path) -> None:
    view = build_ledger_view(tmp_path)
    assert list(view.review_levels) == list(ReviewLevel)
    assert "no team rule names is not asked about" in view.review_levels[ReviewLevel.MINIMAL]


def test_reasons_are_worked_out_once_per_view(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from whypart_core.views import review_need

    calls: list[int] = []

    def counted(root: Path, records: list[DecisionRecord]) -> object:
        calls.append(len(records))
        return review_reasons(root, records)

    monkeypatch.setattr(review_need, "review_reasons", counted)
    ledger_module.build_ledger_view(_ledger(tmp_path))
    assert calls == [4]


def test_a_new_level_or_policy_is_seen_by_the_cached_view(tmp_path: Path) -> None:
    clear_view_cache()
    _ledger(tmp_path)
    assert build_ledger_view_cached(tmp_path).counts["needs_review"] == 1
    stamps = [ledger_change_stamp(tmp_path)]

    write_review_level(tmp_path, ReviewLevel.ALL)
    assert build_ledger_view_cached(tmp_path).counts["needs_review"] == 2
    stamps.append(ledger_change_stamp(tmp_path))

    (tmp_path / REVIEW_LEVEL_PATH).unlink()
    assert build_ledger_view_cached(tmp_path).counts["needs_review"] == 1

    policy = tmp_path / ".whypart" / "policy.yml"
    policy.write_text("rules: [", encoding="utf-8")
    assert build_ledger_view_cached(tmp_path).counts["needs_review"] == 2
    stamps.append(ledger_change_stamp(tmp_path))
    assert len(set(stamps)) == len(stamps)


def test_a_new_commit_is_seen_by_the_cached_view(tmp_path: Path) -> None:
    """A later caller changes no ledger file, only git history."""
    clear_view_cache()
    root = tmp_path / "repo"
    root.mkdir()
    git(root, "init", "-q", "-b", "main")
    _write(root, "dec_price", "shop/pricing.py::total")
    write_files(root, {"shop/pricing.py": "def total(a):\n    return a\n", "shop/__init__.py": ""})
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "decide")
    assert build_ledger_view_cached(root).counts["needs_review"] == 0
    before = ledger_change_stamp(root)

    write_files(root, {"shop/checkout.py": "from shop.pricing import total\n\ntotal(1)\n"})
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "use it")
    assert ledger_change_stamp(root) != before
    view = build_ledger_view_cached(root)
    assert view.counts["needs_review"] == 1
    assert view.decisions[0].review_reasons[0].text == "built on by shop/checkout.py"
