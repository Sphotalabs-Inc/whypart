"""A project set up under the old product name is moved onto the current names, losing nothing."""

from __future__ import annotations

from pathlib import Path

import pytest
from whypart_core.consent import CONSENT_DIR_ENV, consent_dir, migrate_consent_dir
from whypart_core.environment import env_value
from whypart_core.gitignore import append_ignore_rule
from whypart_core.importer.scan import RULE_BEGIN, RULE_BLOCK, RULE_END
from whypart_core.layout import (
    CACHE_IGNORE_RULE,
    LEDGER_DIR,
    LEGACY_CACHE_IGNORE_RULE,
    LEGACY_LEDGER_DIR,
    LEGACY_RULE_BEGIN,
    LEGACY_RULE_END,
)
from whypart_core.legacy import LedgerMove, bring_forward, migrate_ledger

RECORD = "decisions/dec_aaaaaa.md"


def _old_ledger(root: Path) -> None:
    (root / LEGACY_LEDGER_DIR / "decisions").mkdir(parents=True)
    (root / LEGACY_LEDGER_DIR / RECORD).write_text("kept\n", encoding="utf-8")


@pytest.mark.phase_3
def test_the_old_directory_is_moved_with_its_records(tmp_path: Path) -> None:
    _old_ledger(tmp_path)
    assert migrate_ledger(tmp_path) is LedgerMove.MOVED
    assert (tmp_path / LEDGER_DIR / RECORD).read_text(encoding="utf-8") == "kept\n"
    assert not (tmp_path / LEGACY_LEDGER_DIR).exists()


@pytest.mark.phase_3
def test_a_project_with_no_old_directory_is_left_alone(tmp_path: Path) -> None:
    assert migrate_ledger(tmp_path) is LedgerMove.ABSENT
    assert not (tmp_path / LEDGER_DIR).exists()


@pytest.mark.phase_3
def test_both_directories_present_moves_nothing(tmp_path: Path) -> None:
    _old_ledger(tmp_path)
    (tmp_path / LEDGER_DIR).mkdir()
    assert migrate_ledger(tmp_path) is LedgerMove.BOTH_PRESENT
    assert (tmp_path / LEGACY_LEDGER_DIR / RECORD).is_file()
    assert list((tmp_path / LEDGER_DIR).iterdir()) == []


@pytest.mark.phase_3
def test_a_symlinked_old_directory_is_refused(tmp_path: Path) -> None:
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    (tmp_path / "app").mkdir()
    (tmp_path / "app" / LEGACY_LEDGER_DIR).symlink_to(elsewhere, target_is_directory=True)
    assert migrate_ledger(tmp_path / "app") is LedgerMove.REFUSED
    assert not (tmp_path / "app" / LEDGER_DIR).exists()


@pytest.mark.phase_3
def test_the_cache_stays_ignored_after_the_move(tmp_path: Path) -> None:
    _old_ledger(tmp_path)
    append_ignore_rule(tmp_path, LEGACY_CACHE_IGNORE_RULE)
    migrate_ledger(tmp_path)
    rules = (tmp_path / ".gitignore").read_text(encoding="utf-8").splitlines()
    assert CACHE_IGNORE_RULE in rules
    assert LEGACY_CACHE_IGNORE_RULE in rules


@pytest.mark.phase_3
def test_bring_forward_says_what_it_did_once(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv(CONSENT_DIR_ENV, str(tmp_path / "consent"))
    _old_ledger(tmp_path)
    first = bring_forward(tmp_path)
    assert len(first) == 1
    assert ".whypart/" in first[0]
    assert bring_forward(tmp_path) == []


@pytest.mark.phase_3
def test_consent_settings_move_to_the_new_folder(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv(CONSENT_DIR_ENV, raising=False)
    monkeypatch.delenv("RL_CONSENT_DIR", raising=False)
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    monkeypatch.setattr("sys.platform", "linux")
    old = tmp_path / "reasonledger"
    old.mkdir()
    (old / "consent.yml").write_text("version: '1'\n", encoding="utf-8")
    assert migrate_consent_dir() is True
    assert (consent_dir() / "consent.yml").is_file()
    assert not old.exists()
    assert migrate_consent_dir() is False


@pytest.mark.phase_3
def test_an_explicit_consent_folder_is_never_touched(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv(CONSENT_DIR_ENV, str(tmp_path / "chosen"))
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    (tmp_path / "reasonledger").mkdir()
    assert migrate_consent_dir() is False
    assert (tmp_path / "reasonledger").is_dir()


@pytest.mark.phase_3
def test_the_old_environment_name_still_answers() -> None:
    assert env_value("WHYPART_METRICS", {"RL_METRICS": "1"}) == "1"
    assert env_value("WHYPART_METRICS", {"WHYPART_METRICS": "0", "RL_METRICS": "1"}) == "0"
    assert env_value("WHYPART_METRICS", {}) is None
    assert env_value("HOME_DIR", {"RL_HOME_DIR": "x"}) is None


@pytest.mark.phase_3
@pytest.mark.parametrize(
    ("begin", "end"),
    [(RULE_BEGIN, RULE_END), (LEGACY_RULE_BEGIN, LEGACY_RULE_END)],
)
def test_a_rule_block_under_either_name_is_recognised(begin: str, end: str) -> None:
    text = f"keep\n{begin}\nrule body\n{end}\nand this\n"
    assert RULE_BLOCK.sub("", text) == "keep\n\nand this\n"


@pytest.mark.phase_3
def test_a_gitkeep_beside_the_records_is_not_a_changed_decision(tmp_path: Path) -> None:
    """A commit that adds the ledger directory also adds its `.gitkeep`; it is not a record."""
    import subprocess

    from whypart_core.decisions.format import DECISIONS_DIR
    from whypart_core.sync.repo import decision_files_changed_since

    def git(*args: str) -> None:
        subprocess.run(["git", "-C", str(tmp_path), *args], check=True, capture_output=True)

    git("init", "-q")
    git("config", "user.email", "t@example.test")
    git("config", "user.name", "T")
    (tmp_path / "a.txt").write_text("a\n", encoding="utf-8")
    git("add", ".")
    git("commit", "-qm", "base")
    (tmp_path / DECISIONS_DIR).mkdir(parents=True)
    (tmp_path / DECISIONS_DIR / ".gitkeep").write_text("", encoding="utf-8")
    (tmp_path / DECISIONS_DIR / "dec_aaaaaa.md").write_text("x\n", encoding="utf-8")
    git("add", ".")
    assert decision_files_changed_since(tmp_path, "HEAD", DECISIONS_DIR) == {"dec_aaaaaa.md": "A"}
