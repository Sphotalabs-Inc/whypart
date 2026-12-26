"""The `whypart ui` door onto `whypart review-level`."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from whypart_core.repo_files import RepoBoundaryError
from whypart_core.review_level import ReviewLevel, write_review_level

from whypart_cli.ui_identity import JsonResponse


def handle_post_review_level(root: Path, body: dict[str, Any]) -> JsonResponse:
    """POST /api/review-level {"level": ...}: a personal setting, so it needs no identity."""
    try:
        level = ReviewLevel(str(body.get("level")))
    except ValueError:
        choices = ", ".join(level.value for level in ReviewLevel)
        return 400, {"error": f"level must be one of: {choices}"}
    try:
        write_review_level(root, level)
    except (OSError, RepoBoundaryError) as exc:
        return 400, {"error": str(exc)}
    return 200, {"level": level.value}
