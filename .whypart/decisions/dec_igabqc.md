---
id: dec_igabqc
ai_tool: claude-code
model: claude-sonnet-5-6
oversight: pending
status: active
proposed_by: ai
recorded_at: '2026-12-27T21:53:10.609383Z'
justifies:
- packages/mcp/src/whypart_mcp/server.py:33-36
- packages/mcp/src/whypart_mcp/server.py::create_mcp_server
- packages/mcp/tests/test_mcp_tool_annotations.py::test_read_only_tools_leave_the_repository_unchanged
anchor_hashes:
  packages/mcp/src/whypart_mcp/server.py:33-36: sha256:35378c8672f76abe
watchers: []
confidence: high
context: Claude Code's plan mode refused decisions_for, the lookup the agent rule
  asks for while planning, because whypart's MCP tools carried no annotations. Which
  tools should declare themselves read-only, given that two of them write an embedding
  cache?
choice: 'Set readOnlyHint on the six tools that change nothing a person keeps: query_decisions,
  decisions_for, get_import_task, get_mapping_task, get_judging_task and get_modules.
  The git-ignored embedding cache does not count as a change. record_decision and
  the three submit tools carry no annotation.'
alternatives_rejected:
- Marking only the tools that write no file at all, which would leave semantic query_decisions
  blocked in plan mode
- Marking only decisions_for and query_decisions, which would leave the other read
  tools refused where writing is off
- Turning the embedding cache off for read tools, which would embed every record again
  on each lookup
assumptions:
- A client that skips approval for read-only tools is acceptable for tools that return
  decision text, document paths, commit messages and the module map
- Embedders stay local, so a read tool sends nothing off the machine
---

## Context

Claude Code's plan mode refused decisions_for, the lookup the agent rule asks for while planning, because whypart's MCP tools carried no annotations. Which tools should declare themselves read-only, given that two of them write an embedding cache?

## Choice

Set readOnlyHint on the six tools that change nothing a person keeps: query_decisions, decisions_for, get_import_task, get_mapping_task, get_judging_task and get_modules. The git-ignored embedding cache does not count as a change. record_decision and the three submit tools carry no annotation.

## Alternatives rejected

- Marking only the tools that write no file at all, which would leave semantic query_decisions blocked in plan mode
- Marking only decisions_for and query_decisions, which would leave the other read tools refused where writing is off
- Turning the embedding cache off for read tools, which would embed every record again on each lookup

## Assumptions

- A client that skips approval for read-only tools is acceptable for tools that return decision text, document paths, commit messages and the module map
- Embedders stay local, so a read tool sends nothing off the machine
