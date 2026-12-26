"""A decision is asked about once a later change builds on the code it explains."""

from __future__ import annotations

import json
from collections.abc import Mapping
from datetime import UTC, datetime
from pathlib import Path

import pytest
from modules_helpers import git, write_files
from whypart_core.decisions.format import DECISIONS_DIR, decision_filename, write_decision_file
from whypart_core.models.decision import (
    AiTool,
    DecisionFrontmatter,
    DecisionOversight,
    DecisionRecord,
)
from whypart_core.reasoning.built_on import CACHE_PATH, built_on
from whypart_core.views.review_need import ReviewKind, review_reasons

pytestmark = pytest.mark.phase_5

PRICING = "shop/pricing.py"
CALLER = "from shop.pricing import total\n\nprint(total(1))\n"
SOURCE = "RATE = 2\n\n\ndef total(a):\n    return a * RATE\n"


def _record(
    *justifies: str, decision_id: str = "dec_price", recorded_at: datetime | None = None
) -> DecisionRecord:
    return DecisionRecord(
        frontmatter=DecisionFrontmatter(
            id=decision_id,
            ai_tool=AiTool.NONE,
            oversight=DecisionOversight.PENDING,
            context="how is a total priced",
            choice="multiply by a fixed rate",
            justifies=list(justifies) or [f"{PRICING}::total"],
            recorded_at=recorded_at,
        ),
        body="",
    )


def _commit(root: Path, files: Mapping[str, str], subject: str = "change") -> None:
    write_files(root, files)
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", subject)


def _repo(
    root: Path,
    record: DecisionRecord,
    files: Mapping[str, str] | None = None,
    *,
    branch: str = "main",
) -> Path:
    """A repo whose first commit holds the decision and the code it explains."""
    root.mkdir(parents=True, exist_ok=True)
    git(root, "init", "-q", "-b", branch)
    name = decision_filename(record.frontmatter.id)
    write_decision_file(root / DECISIONS_DIR / name, record)
    _commit(root, {PRICING: SOURCE, "shop/__init__.py": "", **(files or {})}, "decide")
    return root


def test_a_later_caller_on_the_default_branch_counts(tmp_path: Path) -> None:
    record = _record()
    root = _repo(tmp_path / "repo", record)
    assert built_on(root, [record]) == {}
    _commit(root, {"shop/checkout.py": CALLER})
    assert built_on(root, [record]) == {"dec_price": "shop/checkout.py"}


def test_it_is_one_of_the_review_reasons(tmp_path: Path) -> None:
    record = _record()
    root = _repo(tmp_path / "repo", record)
    _commit(root, {"shop/checkout.py": CALLER})
    reasons = review_reasons(root, [record])["dec_price"]
    assert [(r.kind, r.detail) for r in reasons] == [(ReviewKind.BUILT_ON, "shop/checkout.py")]


def test_a_caller_that_arrived_with_the_decision_does_not_count(tmp_path: Path) -> None:
    record = _record()
    root = _repo(tmp_path / "repo", record, {"shop/checkout.py": CALLER})
    assert built_on(root, [record]) == {}


@pytest.mark.parametrize(
    "files",
    [
        {"shop/checkout.py": 'from shop.pricing import total\nx = "total"\n'},
        {"shop/checkout.py": "# total(1)\n"},
        {"shop/checkout.py": "from shop.pricing import total\n"},
        {"tests/test_pricing.py": CALLER},
        {"shop/test_checkout.py": CALLER},
        {"web/cart.test.ts": "import { total } from '../shop/pricing'\ntotal(1)\n"},
        {PRICING: SOURCE + "\nDOUBLE = total(2)\n"},
        {"shop/checkout.py": "from shop.reports import total\ntotal(1)\n"},
        {"shop/checkout.py": "from shop.pricing import total\ntotal(\n"},
        {"shop/checkout.rs": "use shop::pricing::total;\ntotal();\n"},
    ],
)
def test_changes_that_do_not_build_on_it_stay_quiet(tmp_path: Path, files: dict[str, str]) -> None:
    record = _record()
    root = _repo(tmp_path / "repo", record)
    _commit(root, files)
    assert built_on(root, [record]) == {}


@pytest.mark.parametrize("locus", [f"{PRICING}::RATE", f"{PRICING}:4-5", PRICING])
def test_only_a_function_or_class_anchor_can_be_built_on(tmp_path: Path, locus: str) -> None:
    record = _record(locus)
    root = _repo(tmp_path / "repo", record)
    _commit(root, {"shop/checkout.py": "from shop.pricing import RATE, total\ntotal(RATE)\n"})
    assert built_on(root, [record]) == {}


def test_a_moved_caller_is_not_a_new_use(tmp_path: Path) -> None:
    record = _record()
    root = _repo(tmp_path / "repo", record, {"shop/checkout.py": CALLER})
    (root / "shop" / "checkout.py").unlink()
    _commit(root, {"shop/basket.py": CALLER})
    assert built_on(root, [record]) == {}


def test_a_use_that_was_later_removed_no_longer_counts(tmp_path: Path) -> None:
    record = _record()
    root = _repo(tmp_path / "repo", record)
    _commit(root, {"shop/checkout.py": CALLER})
    _commit(root, {"shop/checkout.py": "print(1)\n"})
    assert built_on(root, [record]) == {}


def test_a_merged_pull_request_is_one_change(tmp_path: Path) -> None:
    record = _record()
    root = _repo(tmp_path / "repo", _record(f"{PRICING}::total", decision_id="dec_other"))
    git(root, "switch", "-q", "-c", "feature")
    write_decision_file(root / DECISIONS_DIR / decision_filename("dec_price"), record)
    _commit(root, {"shop/notes.py": "x = 1\n"}, "record")
    _commit(root, {"shop/checkout.py": CALLER}, "call it")
    git(root, "switch", "-q", "main")
    git(root, "merge", "-q", "--no-ff", "-m", "merge", "feature")
    assert built_on(root, [record]) == {}


def test_a_caller_on_the_current_branch_counts_before_merge(tmp_path: Path) -> None:
    record = _record()
    root = _repo(tmp_path / "repo", record)
    git(root, "switch", "-q", "-c", "feature")
    _commit(root, {"shop/checkout.py": CALLER})
    assert built_on(root, [record]) == {"dec_price": "shop/checkout.py"}


def test_a_squash_merged_branch_does_not_flag_its_own_code(tmp_path: Path) -> None:
    record = _record(decision_id="dec_late")
    root = _repo(tmp_path / "repo", _record(decision_id="dec_other"))
    git(root, "switch", "-q", "-c", "feature")
    write_decision_file(root / DECISIONS_DIR / decision_filename("dec_late"), record)
    _commit(root, {"shop/checkout.py": CALLER})
    git(root, "switch", "-q", "main")
    git(root, "merge", "-q", "--squash", "feature")
    git(root, "commit", "-q", "-m", "squashed")
    git(root, "switch", "-q", "feature")
    assert built_on(root, [record]) == {}


def test_master_and_the_remote_head_are_found(tmp_path: Path) -> None:
    record = _record()
    root = _repo(tmp_path / "repo", record, branch="master")
    _commit(root, {"shop/checkout.py": CALLER})
    assert built_on(root, [record]) == {"dec_price": "shop/checkout.py"}

    clone = tmp_path / "clone"
    git(tmp_path, "clone", "-q", str(root), str(clone))
    git(clone, "switch", "-q", "-c", "work")
    git(clone, "branch", "-q", "-D", "master")
    assert built_on(clone, [record]) == {"dec_price": "shop/checkout.py"}


def test_without_git_or_a_default_branch_it_is_quiet(tmp_path: Path) -> None:
    record = _record()
    assert built_on(tmp_path, [record]) == {}
    root = _repo(tmp_path / "repo", record, branch="trunk")
    _commit(root, {"shop/checkout.py": CALLER})
    assert built_on(root, [record]) == {}


def test_a_root_below_the_git_top_level_is_read(tmp_path: Path) -> None:
    record = _record()
    top = tmp_path / "top"
    root = top / "service"
    write_decision_file(root / DECISIONS_DIR / decision_filename("dec_price"), record)
    write_files(root, {PRICING: SOURCE})
    git(top, "init", "-q", "-b", "main")
    _commit(top, {}, "decide")
    _commit(root, {"shop/checkout.py": CALLER})
    assert built_on(root, [record]) == {"dec_price": "shop/checkout.py"}


def test_the_cache_holds_ids_and_paths_only_and_is_refreshed(tmp_path: Path) -> None:
    record = _record()
    root = _repo(tmp_path / "repo", record)
    _commit(root, {"shop/checkout.py": CALLER})
    assert built_on(root, [record]) == built_on(root, [record])
    cached = (root / CACHE_PATH).read_text(encoding="utf-8")
    assert json.loads(cached)["found"] == {"dec_price": "shop/checkout.py"}
    assert "total" not in cached

    _commit(root, {"shop/checkout.py": "print(1)\n"})
    assert built_on(root, [record]) == {}
    (root / CACHE_PATH).write_text("not json", encoding="utf-8")
    assert built_on(root, [record]) == {}


def test_an_alias_imported_before_still_counts_at_the_new_call(tmp_path: Path) -> None:
    record = _record()
    imported = "from shop.pricing import total as add_up\n"
    root = _repo(tmp_path / "repo", record, {"shop/checkout.py": imported})
    _commit(root, {"shop/checkout.py": imported + "print(add_up(1))\n"})
    assert built_on(root, [record]) == {"dec_price": "shop/checkout.py"}


def test_a_cached_answer_reads_no_source(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    record = _record()
    root = _repo(tmp_path / "repo", record)
    _commit(root, {"shop/checkout.py": CALLER})
    first = built_on(root, [record])

    def refuse(*args: object) -> dict[str, str]:
        raise AssertionError("read source although the answer was cached")

    monkeypatch.setattr("whypart_core.reasoning.built_on.files_at", refuse)
    assert built_on(root, [record]) == first


# A record that is in no commit is placed by when it was recorded.
RECORDED = datetime(2026, 12, 10, 12, 0, 0, 500_000, tzinfo=UTC)


def _commit_on(root: Path, day: int, files: Mapping[str, str]) -> None:
    write_files(root, files)
    git(root, "add", "-A")
    date = f"2026-12-{day:02d}T12:00:00Z"
    git(root, "commit", "-q", "--allow-empty", "-m", "c", env={"GIT_COMMITTER_DATE": date})


def _local_ledger(
    root: Path, record: DecisionRecord, *, ignored: bool = True, day: int = 1
) -> Path:
    """A repo whose decision file is written but never committed."""
    root.mkdir(parents=True)
    git(root, "init", "-q", "-b", "main")
    _commit_on(root, day, {".gitignore": ".whypart/\n" if ignored else "", "README": "x\n"})
    write_decision_file(root / DECISIONS_DIR / decision_filename("dec_price"), record)
    return root


def _commit_only(root: Path, day: int, files: Mapping[str, str]) -> None:
    """Commit ``files`` alone, leaving an untracked ledger untracked."""
    write_files(root, files)
    git(root, "add", "--", *files)
    date = f"2026-12-{day:02d}T12:00:00Z"
    git(root, "commit", "-q", "-m", "c", env={"GIT_COMMITTER_DATE": date})


@pytest.mark.parametrize("ignored", [True, False])
def test_an_uncommitted_record_counts_callers_after_its_code_landed(
    tmp_path: Path, ignored: bool
) -> None:
    record = _record(recorded_at=RECORDED)
    root = _local_ledger(tmp_path / "repo", record, ignored=ignored)
    _commit_only(root, 11, {PRICING: SOURCE, "shop/checkout.py": CALLER})
    assert built_on(root, [record]) == {}
    _commit_only(root, 12, {"shop/basket.py": CALLER})
    assert built_on(root, [record]) == {"dec_price": "shop/basket.py"}


def test_uncommitted_callers_that_predate_the_record_do_not_count(tmp_path: Path) -> None:
    record = _record(recorded_at=RECORDED)
    root = _local_ledger(tmp_path / "repo", record)
    _commit_only(root, 2, {PRICING: SOURCE, "shop/checkout.py": CALLER})
    assert built_on(root, [record]) == {}
    _commit_only(root, 11, {PRICING: SOURCE + "\n"})
    assert built_on(root, [record]) == {}
    _commit_only(root, 12, {"shop/basket.py": CALLER})
    assert built_on(root, [record]) == {"dec_price": "shop/basket.py"}


def test_uncommitted_without_a_later_change_to_its_files_it_is_quiet(tmp_path: Path) -> None:
    record = _record(recorded_at=RECORDED)
    root = _local_ledger(tmp_path / "repo", record)
    _commit_only(root, 2, {PRICING: SOURCE})
    _commit_only(root, 12, {"shop/basket.py": CALLER})
    assert built_on(root, [record]) == {}


def test_uncommitted_with_no_recorded_time_it_is_quiet(tmp_path: Path) -> None:
    record = _record()
    root = _local_ledger(tmp_path / "repo", record)
    _commit_only(root, 11, {PRICING: SOURCE})
    _commit_only(root, 12, {"shop/basket.py": CALLER})
    assert built_on(root, [record]) == {}


def test_uncommitted_the_first_commit_of_all_can_be_the_one_that_made_it(tmp_path: Path) -> None:
    record = _record(recorded_at=RECORDED)
    root = tmp_path / "repo"
    root.mkdir()
    git(root, "init", "-q", "-b", "main")
    write_decision_file(root / DECISIONS_DIR / decision_filename("dec_price"), record)
    _commit_only(root, 10, {PRICING: SOURCE})
    _commit_only(root, 12, {"shop/basket.py": CALLER})
    assert built_on(root, [record]) == {"dec_price": "shop/basket.py"}


def test_uncommitted_a_branch_caller_counts_once_the_code_has_landed(tmp_path: Path) -> None:
    record = _record(recorded_at=RECORDED)
    root = _local_ledger(tmp_path / "repo", record)
    _commit_only(root, 11, {PRICING: SOURCE})
    git(root, "switch", "-q", "-c", "feature")
    _commit_only(root, 12, {"shop/basket.py": CALLER})
    assert built_on(root, [record]) == {"dec_price": "shop/basket.py"}


def test_uncommitted_a_squash_merged_branch_does_not_flag_its_own_code(tmp_path: Path) -> None:
    record = _record(recorded_at=RECORDED)
    root = _local_ledger(tmp_path / "repo", record)
    git(root, "switch", "-q", "-c", "feature")
    _commit_only(root, 11, {PRICING: SOURCE, "shop/checkout.py": CALLER})
    git(root, "switch", "-q", "main")
    git(root, "merge", "-q", "--squash", "feature")
    git(root, "commit", "-q", "-m", "s", env={"GIT_COMMITTER_DATE": "2026-12-12T12:00:00Z"})
    git(root, "switch", "-q", "feature")
    assert built_on(root, [record]) == {}


def test_a_record_committed_only_on_this_branch_waits_for_the_merge(tmp_path: Path) -> None:
    record = _record(recorded_at=RECORDED)
    root = _local_ledger(tmp_path / "repo", record, ignored=False)
    git(root, "switch", "-q", "-c", "feature")
    _commit_on(root, 11, {PRICING: SOURCE, "shop/checkout.py": CALLER})
    assert built_on(root, [record]) == {}
