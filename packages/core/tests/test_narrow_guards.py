"""Three narrow checks: what counts as this machine, the cache file, and a git ref."""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest
from whypart_core.importer.endpoint import EndpointError, is_loopback, validate_base_url
from whypart_core.reasoning.cache import CACHE_DIR, CachingEmbedder
from whypart_core.reasoning.embeddings import DeterministicEmbedder
from whypart_core.sync import decision_files_changed_since


@pytest.mark.phase_5
def test_a_localhost_subdomain_is_not_taken_to_be_this_machine() -> None:
    assert not is_loopback("https://anything.localhost")
    with pytest.raises(EndpointError):
        validate_base_url("http://anything.localhost")


@pytest.mark.phase_4
def test_a_cache_entry_is_not_written_through_a_link(tmp_path: Path) -> None:
    probe = CachingEmbedder(DeterministicEmbedder(), root=tmp_path)
    probe.embed("some text")
    (entry,) = (tmp_path / CACHE_DIR).iterdir()
    entry.unlink()
    outside = tmp_path.parent / f"{tmp_path.name}-outside"
    entry.symlink_to(outside)

    CachingEmbedder(DeterministicEmbedder(), root=tmp_path).embed("some text")

    assert not outside.exists()


@pytest.mark.phase_4
def test_a_ref_that_looks_like_an_option_never_reaches_git(tmp_path: Path) -> None:
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    leak = tmp_path / "leak.txt"

    changed = decision_files_changed_since(tmp_path, f"--output={leak}", tmp_path)

    assert changed is None
    assert not leak.exists()
