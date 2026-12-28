---
id: dec_ha294t
ai_tool: claude-code
model: claude-sonnet-5-6
oversight: pending
status: active
proposed_by: ai
recorded_at: '2026-12-28T04:34:53.780498Z'
justifies:
- packages/cli/src/whypart_cli/init_cmd.py::run_init
- packages/cli/src/whypart_cli/init_cmd.py::scaffold_repo
- packages/cli/src/whypart_cli/agent_targets.py::write_rule
- packages/cli/src/whypart_cli/agent_targets.py::write_mcp_config
- packages/core/src/whypart_core/gitignore.py::append_ignore_rule
watchers: []
context: How should `init --dry-run` work out what init would write without the preview
  drifting from the real run?
choice: Run the real init path with a dry_run flag that skips only the write at each
  write site, so the preview is built from the same action list and repo-boundary
  checks. A test compares the preview with what init then does.
alternatives_rejected:
- 'A separate planner that predicts the files: it repeats the create-or-update rules
  and can disagree with init'
- 'Running init on a temporary copy and comparing: it copies the repository, and written
  configs would hold the copy''s path'
assumptions:
- Every write made by init goes through one of the functions that take the flag; a
  new write site must take it too
---

## Context

How should `init --dry-run` work out what init would write without the preview drifting from the real run?

## Choice

Run the real init path with a dry_run flag that skips only the write at each write site, so the preview is built from the same action list and repo-boundary checks. A test compares the preview with what init then does.

## Alternatives rejected

- A separate planner that predicts the files: it repeats the create-or-update rules and can disagree with init
- Running init on a temporary copy and comparing: it copies the repository, and written configs would hold the copy's path

## Assumptions

- Every write made by init goes through one of the functions that take the flag; a new write site must take it too
