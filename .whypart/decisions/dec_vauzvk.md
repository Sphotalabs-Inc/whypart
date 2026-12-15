---
id: dec_vauzvk
ai_tool: claude-code
model: claude-sonnet-5-5
oversight: pending
status: active
proposed_by: ai
recorded_at: '2026-12-15T01:48:50.823678Z'
justifies:
- packages/cli/src/whypart_cli/agent_targets.py::mcp_server_entry
watchers: []
context: Codex cancels MCP tool calls in non-interactive runs because nobody can approve
  them. Should `init` pre-approve whypart's tools in the config it writes?
choice: No. The generated entry holds only the command and its arguments, and the
  integration guide shows the one-run override for people who want it.
alternatives_rejected:
- Write default_tools_approval_mode = "approve" into the generated config so capture
  works unattended
assumptions:
- What an agent may run without asking is the user's security setting, not this tool's
  to change
---

## Context

Codex cancels MCP tool calls in non-interactive runs because nobody can approve them. Should `init` pre-approve whypart's tools in the config it writes?

## Choice

No. The generated entry holds only the command and its arguments, and the integration guide shows the one-run override for people who want it.

## Alternatives rejected

- Write default_tools_approval_mode = "approve" into the generated config so capture works unattended

## Assumptions

- What an agent may run without asking is the user's security setting, not this tool's to change
