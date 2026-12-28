"""`init --dry-run` lists what `init` would write, and writes nothing."""

from __future__ import annotations

from pathlib import Path

import pytest
from whypart_cli.init_cmd import run_init
from whypart_cli.main import main


def _tree(root: Path) -> dict[str, bytes | None]:
    return {
        str(path.relative_to(root)): path.read_bytes() if path.is_file() else None
        for path in root.rglob("*")
    }


def _actions(output: str) -> list[str]:
    return [line[4:] for line in output.splitlines() if line.startswith("  + ")]


def _empty(_root: Path) -> None:
    return None


def _with_own_files(root: Path) -> None:
    (root / "CLAUDE.md").write_text("Use tabs.\n", encoding="utf-8")
    (root / ".gitignore").write_text("dist/\n", encoding="utf-8")


def _linked_rules(root: Path) -> None:
    (root / "AGENTS.md").write_text("Use tabs.\n", encoding="utf-8")
    (root / "CLAUDE.md").symlink_to("AGENTS.md")


@pytest.mark.phase_3
@pytest.mark.parametrize("prepare", [_empty, _with_own_files, _linked_rules])
def test_dry_run_lists_what_init_then_does_and_writes_nothing(tmp_path: Path, prepare) -> None:
    prepare(tmp_path)
    before = _tree(tmp_path)

    planned = run_init(root=tmp_path, agents="all", policy=True, dry_run=True)

    assert _tree(tmp_path) == before
    assert "nothing was written" in planned
    done = run_init(root=tmp_path, agents="all", policy=True, scan=False)
    would = [a.replace("would create ", "created ", 1) for a in _actions(planned)]
    assert [a.replace("would update ", "updated ", 1) for a in would] == _actions(done)


@pytest.mark.phase_3
def test_dry_run_flag_on_the_command_line(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert main(["init", "--root", str(tmp_path), "--dry-run"]) == 0
    assert "would create" in capsys.readouterr().out
    assert _tree(tmp_path) == {}
