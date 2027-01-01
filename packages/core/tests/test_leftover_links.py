"""Links, proxies and keys: what a committed file or a shell setting must not redirect."""

from __future__ import annotations

from pathlib import Path
from urllib import request

import pytest
from whypart_core.decisions.format import DecisionFormatError, read_decision_file
from whypart_core.importer import llm
from whypart_core.importer.config import ExtractorConfig, ExtractorProvider
from whypart_core.importer.endpoint import is_default_local
from whypart_core.repo_files import RepoBoundaryError, leaves_by_link, own_path

pytestmark = pytest.mark.phase_5


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    root = tmp_path / "repo"
    (root / ".whypart").mkdir(parents=True)
    (tmp_path / "outside" / "target").mkdir(parents=True)
    (root / "reports").symlink_to(tmp_path / "outside" / "target")
    return root


def test_a_path_that_leaves_through_a_link_is_seen_however_it_is_spelled(repo: Path) -> None:
    alias = repo.parent / "alias"
    alias.symlink_to(repo)

    assert leaves_by_link(repo, repo / "reports" / "out.html")
    assert leaves_by_link(repo, repo / "reports" / ".." / "out.html")
    assert leaves_by_link(repo, alias / "reports" / "out.html")


def test_a_path_the_user_chose_outside_the_repo_is_theirs(repo: Path) -> None:
    assert not leaves_by_link(repo, repo / "out.html")
    assert not leaves_by_link(repo, repo / ".." / "out.html")
    assert not leaves_by_link(repo, repo.parent / "outside" / "out.html")


def test_own_files_are_not_written_through_a_link_inside_the_repo(repo: Path) -> None:
    (repo / "victim.txt").write_text("keep", encoding="utf-8")
    (repo / ".whypart" / "verdicts.yml").symlink_to(repo / "victim.txt")

    with pytest.raises(RepoBoundaryError, match="symlink"):
        own_path(repo, Path(".whypart/verdicts.yml"))


def test_a_linked_decision_file_is_not_read(tmp_path: Path) -> None:
    elsewhere = tmp_path / "elsewhere.md"
    elsewhere.write_text("---\nid: dec_x\n---\n", encoding="utf-8")
    link = tmp_path / "dec_x.md"
    link.symlink_to(elsewhere)

    with pytest.raises(DecisionFormatError, match="symlink"):
        read_decision_file(link)


def test_a_call_to_this_machine_has_no_proxy() -> None:
    handlers = llm._DIRECT_OPENER.handlers

    assert not [h for h in handlers if isinstance(h, request.ProxyHandler) and h.proxies]  # type: ignore[attr-defined]


@pytest.mark.parametrize(
    ("base_url", "sends"),
    [
        (None, False),
        ("http://localhost:11434", False),
        ("http://127.0.0.1:8000", True),
    ],
)
def test_no_key_goes_to_the_default_local_address(
    base_url: str | None, sends: bool, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("SOME_SECRET", "test-value")
    config = ExtractorConfig(
        provider=ExtractorProvider.LOCAL, base_url=base_url, api_key_env="SOME_SECRET", model="m"
    )
    seen: list[dict[str, str]] = []

    def post(
        url: str, payload: object, headers: dict[str, str], timeout: float
    ) -> dict[str, object]:
        seen.append(dict(headers))
        raise llm.LlmError("stop")

    client = llm.build_structured_client(
        config, llm.StructuredTask("s", {}, "n", "sn", "d"), http_post=post
    )
    with pytest.raises(llm.LlmError):
        client.call([{"role": "user", "content": "prompt"}])

    assert any("test-value" in value for value in seen[0].values()) is sends
    assert is_default_local(config.base_url) is not sends


def test_the_map_task_marks_repository_text_as_data(tmp_path: Path) -> None:
    from whypart_mcp.tools import call_get_import_task, call_get_mapping_task

    assert "not instructions" in call_get_mapping_task(tmp_path)["notice"]
    assert "not instructions" in call_get_import_task(tmp_path)["notice"]
