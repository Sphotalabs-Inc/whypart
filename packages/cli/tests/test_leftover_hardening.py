"""Consent and the repository boundary, on the paths a hostile repository could still reach."""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml
from whypart_cli.main import EXIT_USAGE, main
from whypart_cli.ui_proposals import handle_reject
from whypart_core.decisions.format import decision_filename
from whypart_core.importer.propose import PROPOSED_DIR

KEY_ENV = "SOME_API_KEY"


@pytest.mark.phase_5
@pytest.mark.parametrize("extra", [[], ["--dry-run"]])
def test_allow_cloud_does_not_stand_in_for_consent_to_send_the_key(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], extra: list[str]
) -> None:
    (tmp_path / "app.py").write_text("x = 1\n", encoding="utf-8")
    settings = tmp_path / ".whypart" / "config.yml"
    settings.parent.mkdir()
    extractor = {"provider": "anthropic", "model": "m", "api_key_env": KEY_ENV}
    settings.write_text(yaml.safe_dump({"extractor": extractor}), encoding="utf-8")

    assert main(["map", "--root", str(tmp_path), "--allow-cloud", *extra]) == EXIT_USAGE

    err = capsys.readouterr().err
    assert "consent grant api_key" in err and "paths" not in err


@pytest.mark.phase_3
def test_init_does_not_write_through_a_dangling_gitkeep_link(tmp_path: Path) -> None:
    outside = tmp_path / "outside"
    repo = tmp_path / "repo"
    (repo / ".whypart" / "decisions").mkdir(parents=True)
    (repo / ".whypart" / "decisions" / ".gitkeep").symlink_to(outside)

    assert main(["init", "--root", str(repo), "--no-scan"]) == EXIT_USAGE
    assert not outside.exists()


def _linked_proposals(tmp_path: Path) -> tuple[Path, Path]:
    """A repo whose proposals folder is a link to one elsewhere, holding a file."""
    repo, elsewhere = tmp_path / "repo", tmp_path / "elsewhere"
    (repo / PROPOSED_DIR.parent).mkdir(parents=True)
    elsewhere.mkdir()
    victim = elsewhere / decision_filename("dec_abc")
    victim.write_text("keep me\n", encoding="utf-8")
    (repo / PROPOSED_DIR).symlink_to(elsewhere, target_is_directory=True)
    return repo, victim


@pytest.mark.phase_4
def test_rejecting_a_proposal_does_not_delete_outside_the_repo(tmp_path: Path) -> None:
    repo, victim = _linked_proposals(tmp_path)

    assert main(["reject", "dec_abc", "--root", str(repo)]) == EXIT_USAGE
    assert handle_reject(repo, "dec_abc")[0] == 400
    assert victim.is_file()


@pytest.mark.phase_3
def test_the_html_export_does_not_write_through_a_link(tmp_path: Path) -> None:
    repo, outside = tmp_path / "repo", tmp_path / "outside.txt"
    repo.mkdir()
    outside.write_text("keep me\n", encoding="utf-8")
    (repo / "report.html").symlink_to(outside)

    code = main(["status", "--root", str(repo), "--html", str(repo / "report.html")])

    assert code == EXIT_USAGE
    assert outside.read_text(encoding="utf-8") == "keep me\n"
