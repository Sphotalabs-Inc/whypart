"""Where a project keeps its ledger: the one place the directory name is spelled.

Every ledger path (decisions, policy, config, cache) hangs off ``LEDGER_DIR``, so the name is
spelled in one place and not repeated in every module that reads and writes those files.
"""

from __future__ import annotations

from pathlib import Path

LEDGER_DIR = Path(".whypart")

# What `init` adds to .gitignore so a rebuildable cache is never committed.
CACHE_IGNORE_RULE = f"{LEDGER_DIR.as_posix()}/cache/"
