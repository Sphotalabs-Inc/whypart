"""Where a project keeps its ledger: the one place the directory name is spelled.

Every ledger path (decisions, policy, config, cache) hangs off ``LEDGER_DIR``, so a rename is one
edit here and not a hunt through the modules that read and write those files.
"""

from __future__ import annotations

from pathlib import Path

LEDGER_DIR = Path(".whypart")

# The directory an earlier release used. Only `legacy` reads it, to move a project forward.
LEGACY_LEDGER_DIR = Path(".reasonledger")

# The markers an earlier release wrapped around the rule it wrote into an agent's rule file, and
# the name it registered its MCP server under in an editor's config.
LEGACY_RULE_BEGIN = "<!-- reasonledger:begin -->"
LEGACY_RULE_END = "<!-- reasonledger:end -->"
LEGACY_SERVER_NAME = "reasonledger"

# What `init` adds to .gitignore so a rebuildable cache is never committed.
CACHE_IGNORE_RULE = f"{LEDGER_DIR.as_posix()}/cache/"
LEGACY_CACHE_IGNORE_RULE = f"{LEGACY_LEDGER_DIR.as_posix()}/cache/"
