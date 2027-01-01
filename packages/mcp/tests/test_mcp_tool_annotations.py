"""Which tools tell a client they only read, so it may run them where it cannot write."""

from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Any

import pytest
from whypart_mcp.server import create_mcp_server
from whypart_mcp.tools import call_record_decision

# Each read tool with arguments that reach its real work.
READ_ONLY_CALLS: dict[str, dict[str, Any]] = {
    "query_decisions": {"query": "retry", "semantic": True},
    "decisions_for": {"paths": ["app.py"]},
    "get_import_task": {},
    "get_mapping_task": {},
    "get_judging_task": {},
    "get_modules": {},
}
WRITE_TOOLS = {
    "record_decision",
    "submit_candidates",
    "submit_module_map",
    "submit_verdicts",
    "link_decision",
}
# Derived vectors, rebuilt at will and git-ignored: not a change to the repository.
CACHE_DIR = Path(".whypart", "cache")


def _files(root: Path) -> dict[Path, bytes]:
    return {
        path.relative_to(root): path.read_bytes()
        for path in root.rglob("*")
        if path.is_file() and not path.relative_to(root).is_relative_to(CACHE_DIR)
    }


@pytest.mark.phase_3
def test_only_the_tools_that_write_nothing_are_marked_read_only(tmp_path: Path) -> None:
    tools = asyncio.run(create_mcp_server(repo_root=tmp_path).list_tools())
    marked = {t.name for t in tools if t.annotations and t.annotations.readOnlyHint}
    assert marked == set(READ_ONLY_CALLS)
    assert {t.name for t in tools} == marked | WRITE_TOOLS


@pytest.mark.phase_3
def test_read_only_tools_leave_the_repository_unchanged(tmp_path: Path) -> None:
    (tmp_path / "app.py").write_text("def retry():\n    return 3\n", encoding="utf-8")
    (tmp_path / "notes.md").write_text("# Retries\n\nWe retry three times.\n", encoding="utf-8")
    for ident, choice in (("dec_one", "retry three times"), ("dec_two", "never retry")):
        call_record_decision(
            tmp_path,
            context="How should a failed call retry?",
            choice=choice,
            ai_tool="none",
            justifies=["app.py::retry"],
            decision_id=ident,
        )
    server = create_mcp_server(repo_root=tmp_path)
    before = _files(tmp_path)
    for name, arguments in READ_ONLY_CALLS.items():
        asyncio.run(server.call_tool(name, arguments))
    assert _files(tmp_path) == before
