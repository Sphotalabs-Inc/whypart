"""Linking a new decision to the older ones on the same code."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from whypart_core.decisions import load_decisions_from_dir
from whypart_core.decisions.format import DECISIONS_DIR, DecisionIdError
from whypart_core.decisions.lifecycle import RetireError
from whypart_core.decisions.narrowing import SAME_CODE_LIMIT, LinkError, link_decision, same_code
from whypart_core.privacy.pii_linter import PiiLintError

from whypart_mcp.hits import DATA_NOTICE


def same_code_fields(repo_root: Path, decision_id: str) -> dict[str, Any]:
    """The ``same_code`` part of a ``record_decision`` answer; empty when nothing matches.

    Never raises: the record is already saved, and an error would make the agent record it again.
    """
    try:
        matches = same_code(load_decisions_from_dir(repo_root / DECISIONS_DIR), decision_id)
    except (OSError, ValueError):
        return {}
    if not matches:
        return {}
    return {
        "same_code": {
            "notice": DATA_NOTICE,
            "total": len(matches),
            "decisions": [
                {
                    "id": match.record.frontmatter.id,
                    "context": match.record.frontmatter.context,
                    "choice": match.record.frontmatter.choice,
                    "oversight": match.record.frontmatter.oversight.value,
                    "shared": match.shared,
                }
                for match in matches[:SAME_CODE_LIMIT]
            ],
        }
    }


def call_link_decision(
    repo_root: Path,
    *,
    decision_id: str,
    narrows: list[str] | None = None,
    supersedes: str | None = None,
) -> dict[str, Any]:
    try:
        record = link_decision(
            decision_id, root=repo_root, narrows=narrows or [], supersedes=supersedes
        )
    except (LinkError, RetireError, DecisionIdError, PiiLintError) as exc:
        return {"ok": False, "error": str(exc)}
    fm = record.frontmatter
    return {
        "ok": True,
        "decision_id": fm.id,
        "narrows": fm.narrows or [],
        "supersedes": fm.supersedes,
    }
