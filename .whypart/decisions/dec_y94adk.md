---
id: dec_y94adk
ai_tool: claude-code
model: claude-sonnet-5-6
oversight: pending
status: active
proposed_by: ai
recorded_at: '2026-12-28T05:26:50.487216Z'
justifies:
- packages/cli/src/whypart_cli/map_cmd.py::run_map_cmd
watchers: []
context: map has a one-run flag that allows a model off this machine without a stored
  grant. Should that flag also allow the API key to be sent?
choice: No. The flag covers only the file paths the command shows. A configured API
  key still needs its own grant, for a dry run as for a real one.
alternatives_rejected:
- 'Keep the flag covering everything and only name the key in the output: a command
  copied from a repository''s notes would still send it'
- 'Remove the flag: sending paths for one run without a stored grant is still useful'
assumptions:
- Unattended runs that relied on the flag can grant the api_key class once
---

## Context

map has a one-run flag that allows a model off this machine without a stored grant. Should that flag also allow the API key to be sent?

## Choice

No. The flag covers only the file paths the command shows. A configured API key still needs its own grant, for a dry run as for a real one.

## Alternatives rejected

- Keep the flag covering everything and only name the key in the output: a command copied from a repository's notes would still send it
- Remove the flag: sending paths for one run without a stored grant is still useful

## Assumptions

- Unattended runs that relied on the flag can grant the api_key class once
