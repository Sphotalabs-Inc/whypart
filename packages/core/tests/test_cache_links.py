"""whypart's own caches are never read or written through a symlink."""

from __future__ import annotations

from pathlib import Path

import pytest
from whypart_core.reasoning import built_on
from whypart_core.reasoning.cache import CACHE_DIR, CachingEmbedder, _key
from whypart_core.reasoning.embeddings import get_embedder
from whypart_core.repo_files import unlinked_path

pytestmark = pytest.mark.phase_4


@pytest.mark.parametrize("linked", [".whypart", ".whypart/cache", ".whypart/cache/f.json"])
def test_unlinked_path_refuses_a_link_at_any_step(tmp_path: Path, linked: str) -> None:
    (tmp_path / "elsewhere").mkdir()
    link = tmp_path / linked
    link.parent.mkdir(parents=True, exist_ok=True)
    link.symlink_to(tmp_path / "elsewhere")

    assert unlinked_path(tmp_path, Path(".whypart/cache/f.json")) is None


def test_embedding_cache_ignores_a_linked_entry(tmp_path: Path) -> None:
    inner = get_embedder()
    planted = tmp_path / "planted.json"
    text = "[" + ", ".join(["9.0"] * inner.dim) + "]"
    planted.write_text(text, encoding="utf-8")
    entry = tmp_path / CACHE_DIR / f"{_key(inner.model_id, 'hello')}.json"
    entry.parent.mkdir(parents=True)
    entry.symlink_to(planted)

    assert CachingEmbedder(inner, root=tmp_path).embed("hello") == inner.embed("hello")
    assert planted.read_text(encoding="utf-8") == text


def test_built_on_cache_is_not_used_through_a_link_inside_the_repo(tmp_path: Path) -> None:
    target = tmp_path / "planted.json"
    text = '{"key": "k", "found": {"dec_aaaaaa": "src/a.py"}}'
    target.write_text(text, encoding="utf-8")
    cache = tmp_path / built_on.CACHE_PATH
    cache.parent.mkdir(parents=True)
    cache.symlink_to(target)

    assert built_on._read_cache(tmp_path, "k") is None
    built_on._write_cache(tmp_path, "other", {})
    assert target.read_text(encoding="utf-8") == text
