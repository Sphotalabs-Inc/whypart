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
context: What should the product's public names be, covering its three distributions, its
  import packages and the command users type?
choice: Distributions whypart, whypart-core and whypart-mcp, importing as whypart_cli,
  whypart_core and whypart_mcp, started at 0.3.0a9. One command, whypart, with no
  short alias.
alternatives_rejected:
- Keep the previous distribution names and rebrand only the repository and docs, which
  leaves the product with two names
- A short alias such as wp, which collides with the WordPress command-line tool
- An alias named why, which makes the existing why subcommand read why why and is
  a generic name to put on PATH
- A two-letter alias, whose letters would not mean anything
assumptions:
- whypart, whypart-core and whypart-mcp are unclaimed on PyPI and TestPyPI at the
  time of the rename
- The packages are used as command-line tools and an MCP server, not imported by other
  projects
---

## Context

What should the product's public names be, covering its three distributions, its import packages and the command users type?

## Choice

Distributions whypart, whypart-core and whypart-mcp, importing as whypart_cli, whypart_core and whypart_mcp, started at 0.3.0a9. One command, whypart, with no short alias.

## Alternatives rejected

- Keep the previous distribution names and rebrand only the repository and docs, which leaves the product with two names
- A short alias such as wp, which collides with the WordPress command-line tool
- An alias named why, which makes the existing why subcommand read why why and is a generic name to put on PATH
- A two-letter alias, whose letters would not mean anything

## Assumptions

- whypart, whypart-core and whypart-mcp are unclaimed on PyPI and TestPyPI at the time of the rename
- The packages are used as command-line tools and an MCP server, not imported by other projects
