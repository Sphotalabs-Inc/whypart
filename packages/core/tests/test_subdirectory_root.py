"""A whypart root below the git top level: every path git reports must be relative to the root."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

import pytest
from modules_helpers import git, make_repo, write_files
from whypart_core.decisions.identity_check import identity_mismatches
from whypart_core.decisions.service import approve_decision, record_decision_to_path
from whypart_core.models.decision import DecisionOversight, RecordDecisionInput
from whypart_core.sync.repo import changed_paths_since, file_at_ref, recent_commit_changes

APPROVED_AT = datetime(2026, 7, 20, 9, 0, 0, tzinfo=UTC)


@pytest.fixture
def app(tmp_path: Path) -> Path:
    """A repo with the whypart root at ``app/`` and unrelated work beside it."""
    repo = make_repo(
        tmp_path / "repo",
        [
            ("add app", {"app/src/a.py": "a = 1\n", "app/notes.md": "# Notes\n"}),
            ("add sibling", {"other/b.py": "b = 1\n"}),
        ],
    )
    return repo / "app"


@pytest.mark.phase_3
def test_changed_paths_are_relative_to_the_root_and_stay_inside_it(app: Path) -> None:
    repo = app.parent
    base = git(repo, "rev-parse", "HEAD").strip()
    write_files(repo, {"app/src/a.py": "a = 2\n", "other/b.py": "b = 2\n"})
    git(repo, "commit", "-qam", "change both")
    write_files(
        repo,
        {"app/notes.md": "# Changed\n", "app/new dir/é.md": "new\n", "other/c.py": "c\n"},
    )

    assert changed_paths_since(app, base) == ["new dir/é.md", "notes.md", "src/a.py"]


@pytest.mark.phase_3
def test_a_staged_rename_reports_the_new_path_alone(app: Path) -> None:
    repo = app.parent
    base = git(repo, "rev-parse", "HEAD").strip()
    git(repo, "mv", "app/notes.md", "app/decisions.md")

    assert changed_paths_since(app, base) == ["decisions.md"]


@pytest.mark.phase_5
def test_history_lists_only_commits_and_files_under_the_root(app: Path) -> None:
    changes = recent_commit_changes(app, limit=10)

    assert changes is not None
    assert [(c.subject, c.files) for c in changes] == [("add app", ("notes.md", "src/a.py"))]


@pytest.mark.phase_3
def test_file_at_ref_reads_a_root_relative_path(app: Path) -> None:
    assert file_at_ref(app, "HEAD", "src/a.py") == "a = 1\n"


@pytest.mark.phase_3
def test_identity_check_reads_the_base_record_from_a_subdirectory_root(app: Path) -> None:
    """A verdict already at the base is not re-checked just because the record was touched."""
    record, path = record_decision_to_path(
        RecordDecisionInput(
            context="Which timezone?", choice="UTC", ai_tool="claude-code", model="m-1"
        ),
        root=app,
    )
    approve_decision(
        record.frontmatter.id,
        root=app,
        verdict=DecisionOversight.REVIEWED,
        approved_by="someone else",
        approved_at=APPROVED_AT,
    )
    repo = app.parent
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", "record a verdict")
    base = git(repo, "rev-parse", "HEAD").strip()
    path.write_text(path.read_text(encoding="utf-8") + "\nA later note.\n", encoding="utf-8")
    git(repo, "commit", "-qam", "annotate the record")

    assert identity_mismatches(app, base) == []
