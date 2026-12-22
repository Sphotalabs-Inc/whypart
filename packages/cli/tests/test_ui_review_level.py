"""`whypart ui` sets the review level, and the Review tab is drawn from what it says."""

from __future__ import annotations

import json
from collections.abc import Iterator
from pathlib import Path

import pytest
from test_ui_server import _UiServer
from whypart_cli.main import EXIT_PASS, main
from whypart_cli.ui_html import assets_dir
from whypart_core.review_level import REVIEW_LEVEL_PATH, ReviewLevel, read_review_level
from whypart_core.views import LedgerView
from whypart_mcp.tools import call_record_decision

pytestmark = pytest.mark.phase_5

PATH = "/api/review-level"


@pytest.fixture
def ui(tmp_path: Path, git_identity: str) -> Iterator[_UiServer]:
    server = _UiServer(tmp_path)
    yield server
    server.close()


def _record(root: Path, locus: str = "app/ui.py:1-2") -> str:
    result = call_record_decision(
        root,
        context="Which store?",
        choice="Use sqlite",
        alternatives_rejected=["Postgres"],
        justifies=[locus],
        ai_tool="claude",
        model="claude-sonnet-5-5",
    )
    return str(result["decision_id"])


def _set(ui: _UiServer, level: object, **kwargs: object) -> tuple[int, dict[str, str]]:
    body = json.dumps({"level": level}).encode()
    status, raw = ui.request("POST", PATH, body=body, **kwargs)  # type: ignore[arg-type]
    return status, json.loads(raw)


def _view(ui: _UiServer) -> LedgerView:
    return LedgerView.model_validate_json(ui.request("GET", "/api/view")[1])


def test_choosing_a_level_saves_it_and_changes_who_is_asked(tmp_path: Path, ui: _UiServer) -> None:
    _record(tmp_path)
    assert (_view(ui).counts["needs_review"], _view(ui).counts["unreviewed"]) == (0, 1)
    status, payload = _set(ui, "all")
    assert status == 200 and payload["level"] == "all"
    assert read_review_level(tmp_path) == (ReviewLevel.ALL, None)
    assert REVIEW_LEVEL_PATH.as_posix() in (tmp_path / ".gitignore").read_text("utf-8")
    view = _view(ui)
    assert view.review_level is ReviewLevel.ALL and view.counts["needs_review"] == 1


@pytest.mark.parametrize("level", ["loud", None, ["all"], 3, ""])
def test_a_level_that_does_not_exist_is_refused(
    tmp_path: Path, ui: _UiServer, level: object
) -> None:
    status, payload = _set(ui, level)
    assert status == 400 and "all, standard, minimal" in payload["error"]
    assert not (tmp_path / REVIEW_LEVEL_PATH).exists()


@pytest.mark.parametrize(
    "kwargs",
    [
        {"token": None},
        {"token": "wrong"},
        {"origin": "http://elsewhere.test"},
        {"headers": {"Host": "elsewhere.test"}},
    ],
)
def test_the_level_is_saved_only_for_this_page(
    tmp_path: Path, ui: _UiServer, kwargs: dict[str, object]
) -> None:
    assert _set(ui, "minimal", **kwargs)[0] == 403
    assert not (tmp_path / REVIEW_LEVEL_PATH).exists()


def test_a_level_file_that_leads_outside_the_repository_is_not_written(
    tmp_path_factory: pytest.TempPathFactory, git_identity: str
) -> None:
    outside = tmp_path_factory.mktemp("outside") / "level.yml"
    outside.write_text("level: all\n", encoding="utf-8")
    root = tmp_path_factory.mktemp("repo")
    (root / ".whypart").mkdir()
    (root / REVIEW_LEVEL_PATH).symlink_to(outside)
    server = _UiServer(root)
    try:
        status, payload = _set(server, "minimal")
    finally:
        server.close()
    assert status == 400 and payload["error"]
    assert outside.read_text("utf-8") == "level: all\n"


def test_the_export_carries_reasons_but_no_level_and_no_selector(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _record(tmp_path, "app/auth.py:1-2")
    assert main(["review-level", "minimal", "--root", str(tmp_path)]) == EXIT_PASS
    out = tmp_path / "ledger.html"
    assert main(["status", "--root", str(tmp_path), "--html", str(out)]) == EXIT_PASS
    html = out.read_text("utf-8")
    bootstrap = json.loads(
        html.split('id="wp-bootstrap">')[1].split("</script>")[0].replace("\\u003c", "<")
    )
    view = bootstrap["view"]
    assert not {"review_level", "review_warnings", "review_levels"} & view.keys()
    assert not {"needs_review", "unreviewed"} & view["counts"].keys()
    (decision,) = view["decisions"]
    assert "needs_review" not in decision
    assert [r["kind"] for r in decision["review_reasons"]] == ["sensitive_path"]
    assert "WpReasons" in html  # the badges are drawn by the inlined renderer
    assert "review-level" not in html and "WpLevel" not in html
    assert '<script src="/' not in html


def test_the_selector_is_reached_only_through_the_shared_request() -> None:
    source = (assets_dir() / "level.js").read_text("utf-8")
    assert "ctx.request" in source and "fetch(" not in source
