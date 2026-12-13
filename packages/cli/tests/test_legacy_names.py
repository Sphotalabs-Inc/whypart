"""A repo set up under the old product name keeps working: init and every command carry it over."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from whypart_cli.init_cmd import run_init
from whypart_cli.main import main
from whypart_core.layout import LEDGER_DIR, LEGACY_LEDGER_DIR, LEGACY_RULE_BEGIN, LEGACY_RULE_END

OLD_RULE = f"intro\n\n{LEGACY_RULE_BEGIN}\nold rule text\n{LEGACY_RULE_END}\n\noutro\n"


@pytest.mark.phase_3
def test_init_replaces_a_rule_block_written_under_the_old_markers(tmp_path: Path) -> None:
    (tmp_path / "CLAUDE.md").write_text(OLD_RULE, encoding="utf-8")
    run_init(root=tmp_path, scan=False, agents="claude-code")
    text = (tmp_path / "CLAUDE.md").read_text(encoding="utf-8")
    assert "old rule text" not in text
    assert LEGACY_RULE_BEGIN not in text
    assert text.startswith("intro\n\n<!-- whypart:begin -->")
    assert text.endswith("<!-- whypart:end -->\n\noutro\n")


@pytest.mark.phase_3
def test_init_says_to_delete_the_old_cursor_rule_file(tmp_path: Path) -> None:
    old = tmp_path / ".cursor" / "rules" / "reasonledger.mdc"
    old.parent.mkdir(parents=True)
    old.write_text("old\n", encoding="utf-8")
    out = run_init(root=tmp_path, scan=False, agents="cursor")
    assert "reasonledger.mdc" in out
    assert old.is_file()


@pytest.mark.phase_3
def test_init_says_to_replace_an_old_mcp_server_entry(tmp_path: Path) -> None:
    config = {"mcpServers": {"reasonledger": {"command": "reasonledger", "args": ["mcp"]}}}
    (tmp_path / ".mcp.json").write_text(json.dumps(config), encoding="utf-8")
    out = run_init(root=tmp_path, scan=False, agents="claude-code")
    assert "replace its old `reasonledger` server" in out
    assert json.loads((tmp_path / ".mcp.json").read_text(encoding="utf-8")) == config


@pytest.mark.phase_3
def test_a_command_moves_the_old_ledger_and_says_so(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    note = tmp_path / LEGACY_LEDGER_DIR / "notes.txt"
    note.parent.mkdir(parents=True)
    note.write_text("kept\n", encoding="utf-8")
    main(["status", "--root", str(tmp_path)])
    err = capsys.readouterr().err
    assert f"moved {LEGACY_LEDGER_DIR}/ to {LEDGER_DIR}/" in err
    assert (tmp_path / LEDGER_DIR / "notes.txt").read_text(encoding="utf-8") == "kept\n"
    assert not (tmp_path / LEGACY_LEDGER_DIR).exists()
