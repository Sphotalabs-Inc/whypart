"""`init` says when whypart shares an environment with other software, such as the app itself."""

from __future__ import annotations

import json
from collections.abc import Sequence
from pathlib import Path

import pytest
from whypart_cli import init_cmd
from whypart_cli.install_env import shared_environment_warning, unrelated_packages


def _install(site: Path, name: str, requires: Sequence[str] = (), editable: bool = False) -> None:
    info = site / f"{name.replace('-', '_')}-1.0.dist-info"
    info.mkdir(parents=True)
    lines = [f"Name: {name}", "Version: 1.0", *(f"Requires-Dist: {r}" for r in requires)]
    (info / "METADATA").write_text("\n".join(lines) + "\n", encoding="utf-8")
    if editable:
        url = {"url": "file:///checkout", "dir_info": {"editable": True}}
        (info / "direct_url.json").write_text(json.dumps(url), encoding="utf-8")


def _install_whypart(site: Path, *, editable: bool = False) -> None:
    _install(site, "whypart", ["whypart-mcp==1.0", "whypart-core==1.0"], editable=editable)
    _install(site, "whypart-core", ["PyYAML>=6", 'fastembed>=0.4; extra == "embeddings"'])
    _install(site, "whypart-mcp", ["mcp>=1"])
    _install(site, "mcp", ["pyjwt[crypto]>=2.10.1"])
    for name in ("PyJWT", "pyyaml", "fastembed", "pip", "setuptools"):
        _install(site, name)


@pytest.mark.phase_3
def test_an_environment_of_its_own_is_not_flagged(tmp_path: Path) -> None:
    _install_whypart(tmp_path)

    assert unrelated_packages(tmp_path) == []
    assert shared_environment_warning(tmp_path) is None


@pytest.mark.phase_3
def test_packages_whypart_does_not_need_are_named_with_the_repair_page(tmp_path: Path) -> None:
    _install_whypart(tmp_path)
    for name in ("Flask", "SQLAlchemy", "celery", "redis"):
        _install(tmp_path, name)

    warning = shared_environment_warning(tmp_path)

    assert unrelated_packages(tmp_path) == ["celery", "flask", "redis", "sqlalchemy"]
    assert warning is not None
    assert "celery, flask, redis and 1 more" in warning
    assert str(tmp_path) in warning
    assert "install.md#repair-an-app-environment" in warning


@pytest.mark.phase_3
def test_a_contributor_checkout_is_not_flagged(tmp_path: Path) -> None:
    """An editable install lives beside the checkout's own development tools."""
    _install_whypart(tmp_path, editable=True)
    _install(tmp_path, "pytest")

    assert shared_environment_warning(tmp_path) is None


@pytest.mark.phase_3
def test_running_without_an_installed_whypart_is_not_flagged(tmp_path: Path) -> None:
    _install(tmp_path, "flask")

    assert shared_environment_warning(tmp_path) is None


@pytest.mark.phase_3
def test_init_prints_the_warning(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(init_cmd, "shared_environment_warning", lambda: "Warning: shared")

    output = init_cmd.run_init(root=tmp_path, scan=False)

    assert "Warning: shared" in output
