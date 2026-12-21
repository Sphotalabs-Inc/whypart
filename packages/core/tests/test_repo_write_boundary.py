"""Every write under a repo refuses a committed symlink that points outside it."""

from __future__ import annotations

import os
from pathlib import Path

import pytest
from whypart_core.gitignore import append_ignore_rule
from whypart_core.importer.config import ExtractorConfig, write_extractor_config
from whypart_core.layout import LEDGER_DIR
from whypart_core.metrics import METRICS_ENV_VAR, METRICS_PATH, MetricEvent, emit
from whypart_core.reasoning.cache import CACHE_DIR, CachingEmbedder
from whypart_core.reasoning.embeddings import get_embedder
from whypart_core.reasoning.verdicts import write_verdicts
from whypart_core.repo_files import RepoBoundaryError, contained_path

VICTIM_TEXT = "do not touch\n"


def _link(root: Path, name: str, target: Path) -> None:
    try:
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        os.symlink(target, root / name)
    except (OSError, NotImplementedError):
        pytest.skip("symlinks are not available here")


@pytest.fixture
def victim(tmp_path: Path) -> Path:
    path = tmp_path / "home" / "victim.txt"
    path.parent.mkdir()
    path.write_text(VICTIM_TEXT, encoding="utf-8")
    return path


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    root = tmp_path / "repo"
    root.mkdir()
    return root


@pytest.mark.phase_5
def test_contained_path_accepts_a_link_that_stays_inside_the_repo(repo: Path) -> None:
    (repo / "real.txt").write_text("x", encoding="utf-8")
    _link(repo, "alias.txt", repo / "real.txt")
    assert contained_path(repo, repo / "alias.txt") == repo / "alias.txt"


@pytest.mark.phase_5
def test_contained_path_refuses_a_dangling_link_that_points_outside(
    repo: Path, tmp_path: Path
) -> None:
    _link(repo, "ghost.txt", tmp_path / "home" / "not-there.txt")
    with pytest.raises(RepoBoundaryError):
        contained_path(repo, repo / "ghost.txt")


@pytest.mark.phase_5
def test_gitignore_is_not_appended_through_a_link(repo: Path, victim: Path) -> None:
    _link(repo, ".gitignore", victim)
    with pytest.raises(RepoBoundaryError):
        append_ignore_rule(repo, ".whypart/cache/")
    assert victim.read_text(encoding="utf-8") == VICTIM_TEXT


@pytest.mark.phase_5
def test_config_is_not_written_through_a_linked_ledger_dir(repo: Path, tmp_path: Path) -> None:
    outside = tmp_path / "home" / "elsewhere"
    outside.mkdir(parents=True)
    _link(repo, str(LEDGER_DIR), outside)
    with pytest.raises(RepoBoundaryError):
        write_extractor_config(repo, ExtractorConfig())
    assert list(outside.iterdir()) == []


@pytest.mark.phase_5
def test_verdicts_are_not_written_through_a_link(repo: Path, tmp_path: Path) -> None:
    outside = tmp_path / "home" / "elsewhere"
    outside.mkdir(parents=True)
    _link(repo, str(LEDGER_DIR), outside)
    with pytest.raises(RepoBoundaryError):
        write_verdicts(repo, {})
    assert list(outside.iterdir()) == []


@pytest.mark.phase_5
def test_metrics_are_dropped_not_appended_through_a_link(
    repo: Path, victim: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv(METRICS_ENV_VAR, "1")
    _link(repo, str(METRICS_PATH), victim)
    emit(repo, MetricEvent.WHY_INVOKED)
    assert victim.read_text(encoding="utf-8") == VICTIM_TEXT


@pytest.mark.phase_5
def test_the_embedding_cache_is_not_written_through_a_linked_directory(
    repo: Path, tmp_path: Path
) -> None:
    outside = tmp_path / "home" / "elsewhere"
    outside.mkdir(parents=True)
    _link(repo, str(CACHE_DIR), outside)
    CachingEmbedder(get_embedder(), root=repo).embed("some decision text")
    assert list(outside.iterdir()) == []
