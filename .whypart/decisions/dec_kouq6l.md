---
id: dec_kouq6l
ai_tool: claude-code
model: claude-sonnet-5-5
oversight: pending
status: active
proposed_by: human
recorded_at: '2026-12-12T20:53:02.251382Z'
justifies:
- packages/cli/pyproject.toml:6
- packages/cli/pyproject.toml:40-41
- packages/cli/src/whypart_cli/first_run.py::PROG
anchor_hashes:
  packages/cli/pyproject.toml:6: sha256:37d293aa21e85b49
  packages/cli/pyproject.toml:40-41: sha256:360f88974137db9a
watchers: []
context: The product, its three distributions and its import packages are being renamed.
  What should the new public names be, which command name should users type, and what
  happens to the already-published projects under the old name?
choice: Distributions whypart, whypart-core and whypart-mcp, importing as whypart_cli,
  whypart_core and whypart_mcp, started at 0.3.0a9. One command, whypart, with no
  short alias. The old reasonledger, reasonledger-core and reasonledger-mcp projects
  get a final shim release (0.3.0a10) that depends on the new distributions and says
  the project was renamed, then are archived rather than deleted. No re-export modules
  are kept under the old import names.
alternatives_rejected:
- Keep the old distribution names and rebrand only the repository and docs, which
  leaves the product with two names
- A short alias such as wp, which collides with the WordPress command-line tool
- An alias named why, which makes the existing why subcommand read why why and is
  a generic name to put on PATH
- Keep rl as the alias, whose letters no longer mean anything
- Re-export modules under the old import names, which add a compatibility surface
  for a tool used only locally
- Delete the old PyPI projects, which would free the names for someone else to take
  over
assumptions:
- whypart, whypart-core and whypart-mcp are unclaimed on PyPI and TestPyPI at the
  time of the rename
- The packages are used as command-line tools and an MCP server, not imported by other
  projects
- Archiving a PyPI project leaves existing releases installable
---

## Context

The product, its three distributions and its import packages are being renamed. What should the new public names be, which command name should users type, and what happens to the already-published projects under the old name?

## Choice

Distributions whypart, whypart-core and whypart-mcp, importing as whypart_cli, whypart_core and whypart_mcp, started at 0.3.0a9. One command, whypart, with no short alias. The old reasonledger, reasonledger-core and reasonledger-mcp projects get a final shim release (0.3.0a10) that depends on the new distributions and says the project was renamed, then are archived rather than deleted. No re-export modules are kept under the old import names.

## Alternatives rejected

- Keep the old distribution names and rebrand only the repository and docs, which leaves the product with two names
- A short alias such as wp, which collides with the WordPress command-line tool
- An alias named why, which makes the existing why subcommand read why why and is a generic name to put on PATH
- Keep rl as the alias, whose letters no longer mean anything
- Re-export modules under the old import names, which add a compatibility surface for a tool used only locally
- Delete the old PyPI projects, which would free the names for someone else to take over

## Assumptions

- whypart, whypart-core and whypart-mcp are unclaimed on PyPI and TestPyPI at the time of the rename
- The packages are used as command-line tools and an MCP server, not imported by other projects
- Archiving a PyPI project leaves existing releases installable
