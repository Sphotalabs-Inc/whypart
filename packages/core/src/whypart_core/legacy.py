"""Moving a project that still uses the names of an earlier release onto the current ones.

The tool used to be called ReasonLedger and kept its ledger in ``.reasonledger/``. On first run
under the new name the directory is *moved*, never copied: a second ledger would drift from the
first, and a decision id must stay unique. Nothing here deletes data, and nothing here runs
unless the old directory exists.
"""

from __future__ import annotations

import os
from enum import StrEnum
from pathlib import Path

from whypart_core.consent import migrate_consent_dir
from whypart_core.gitignore import append_ignore_rule, has_ignore_rule
from whypart_core.layout import (
    CACHE_IGNORE_RULE,
    LEDGER_DIR,
    LEGACY_CACHE_IGNORE_RULE,
    LEGACY_LEDGER_DIR,
)


class LedgerMove(StrEnum):
    ABSENT = "absent"  # no old directory: nothing to do
    MOVED = "moved"
    BOTH_PRESENT = "both_present"  # the new directory already exists, so the old one is left alone
    REFUSED = "refused"  # a symlink or a failed rename: left exactly as found


def migrate_ledger(root: Path) -> LedgerMove:
    """Move ``root``/.reasonledger to ``root``/.whypart when only the old one exists."""
    old, new = root / LEGACY_LEDGER_DIR, root / LEDGER_DIR
    if not old.exists() and not old.is_symlink():
        return LedgerMove.ABSENT
    if new.exists() or new.is_symlink():
        return LedgerMove.BOTH_PRESENT
    if old.is_symlink() or not old.is_dir():
        return LedgerMove.REFUSED
    try:
        os.rename(old, new)
    except OSError:
        return LedgerMove.REFUSED
    if has_ignore_rule(root, LEGACY_CACHE_IGNORE_RULE):
        append_ignore_rule(root, CACHE_IGNORE_RULE)
    return LedgerMove.MOVED


def _ledger_notice(move: LedgerMove) -> str | None:
    old, new = f"{LEGACY_LEDGER_DIR}/", f"{LEDGER_DIR}/"
    return {
        LedgerMove.MOVED: f"moved {old} to {new} (this project was set up under the old name)",
        LedgerMove.BOTH_PRESENT: (
            f"both {old} and {new} exist; using {new}. Merge or remove {old} when you are ready."
        ),
        LedgerMove.REFUSED: f"could not move {old} to {new} (is it a symlink?); left as it was",
    }.get(move)


def bring_forward(root: Path | None) -> list[str]:
    """Migrate what exists for ``root`` and for the user; return one line per thing that changed."""
    notices: list[str] = []
    if root is not None:
        notice = _ledger_notice(migrate_ledger(root))
        if notice is not None:
            notices.append(notice)
    if migrate_consent_dir():
        notices.append("moved your consent settings to the new whypart config folder")
    return notices
