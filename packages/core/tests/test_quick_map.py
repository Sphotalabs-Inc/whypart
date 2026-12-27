"""Phase 5 — the quick map: a first module map with no model and nothing sent."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

import pytest
from whypart_core.modules.digest import source_files
from whypart_core.modules.drift import detect_drift
from whypart_core.modules.editing import confirm_modules
from whypart_core.modules.manifest import load_manifest, write_manifest
from whypart_core.modules.quick_map import MAPPED_BY, quick_map


def _app(root: Path) -> None:
    for folder in ("orders", "payments", "accounts"):
        for index in range(4):
            path = root / "app" / folder / f"{folder}_{index}.py"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("x = 1\n", encoding="utf-8")


@pytest.mark.phase_5
def test_quick_map_writes_proposals_without_any_model(tmp_path: Path) -> None:
    _app(tmp_path)

    outcome = quick_map(tmp_path)

    manifest = load_manifest(tmp_path)
    assert outcome.files_total == 12 and outcome.proposed >= 1
    assert manifest.mapped_by == MAPPED_BY
    assert {m.status.value for m in manifest.modules} <= {"proposed", "confirmed"}


@pytest.mark.phase_5
def test_quick_map_is_repeatable_and_keeps_what_a_person_confirmed(tmp_path: Path) -> None:
    _app(tmp_path)
    quick_map(tmp_path)
    manifest = load_manifest(tmp_path)
    first = next(m for m in manifest.modules if m.status.value == "proposed")
    from whypart_core.modules.models import ModuleStatus

    confirmed = manifest.model_copy(
        update={
            "modules": [
                m.model_copy(update={"status": ModuleStatus.CONFIRMED}) if m.id == first.id else m
                for m in manifest.modules
            ]
        }
    )
    write_manifest(tmp_path, confirmed)

    quick_map(tmp_path)

    kept = next(m for m in load_manifest(tmp_path).modules if m.id == first.id)
    assert kept.status is ModuleStatus.CONFIRMED


@pytest.mark.phase_5
def test_quick_map_reports_the_buckets_that_hold_what_no_module_owns(tmp_path: Path) -> None:
    _app(tmp_path)
    (tmp_path / "run.py").write_text("x = 1\n", encoding="utf-8")
    (tmp_path / "Makefile").write_text("all:\n", encoding="utf-8")

    outcome = quick_map(tmp_path)

    assert outcome.buckets.get("tooling", 0) >= 1
    assert sum(outcome.buckets.values()) + outcome.placed == outcome.files_total


def _app_with_scripts(root: Path) -> None:
    _app(root)
    for index in range(4):
        path = root / "scripts" / f"task_{index}.py"
        path.parent.mkdir(exist_ok=True)
        path.write_text("x = 1\n", encoding="utf-8")
    (root / "package.json").write_text("{}\n", encoding="utf-8")


@pytest.mark.phase_5
def test_the_tooling_bucket_does_not_replace_the_tooling_module(tmp_path: Path) -> None:
    _app_with_scripts(tmp_path)

    outcome = quick_map(tmp_path)

    manifest = load_manifest(tmp_path)
    files = source_files(tmp_path)
    assert detect_drift(tmp_path, manifest, files).unplaced == []
    assert len({m.id for m in manifest.modules}) == len(manifest.modules)
    assert outcome.proposed == len(manifest.capabilities)


@pytest.mark.phase_5
def test_a_confirmed_tooling_module_is_not_replaced_by_the_bucket(tmp_path: Path) -> None:
    _app_with_scripts(tmp_path)
    quick_map(tmp_path)
    manifest = load_manifest(tmp_path)
    confirmed, _ = confirm_modules(manifest, ["tooling"], by="a-person", at=datetime.now(UTC))
    write_manifest(tmp_path, confirmed)
    before = next(m for m in confirmed.modules if m.id == "tooling")
    (tmp_path / "Makefile").write_text("all:\n", encoding="utf-8")
    (tmp_path / "setup.py").write_text("x = 1\n", encoding="utf-8")

    quick_map(tmp_path)

    assert next(m for m in load_manifest(tmp_path).modules if m.id == "tooling") == before
