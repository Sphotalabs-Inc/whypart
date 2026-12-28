---
id: dec_7ekiga
ai_tool: claude-code
model: claude-sonnet-5-6
oversight: pending
status: active
proposed_by: ai
recorded_at: '2026-12-27T22:08:27.338703Z'
justifies:
- packages/mcp/src/whypart_mcp/server.py::create_mcp_server
watchers: []
context: The MCP server wrote a line to stderr for every request, filling the agent's
  MCP log. How should that be quietened?
choice: Create the server with log level WARNING, so warnings and errors still reach
  the log and per-request INFO lines do not.
alternatives_rejected:
- 'Filter only the SDK''s request logger: ties the server to an internal logger name
  of the SDK'
- 'Add a setting for the log level: no one has asked to turn the request lines back
  on'
assumptions: []
---

## Context

The MCP server wrote a line to stderr for every request, filling the agent's MCP log. How should that be quietened?

## Choice

Create the server with log level WARNING, so warnings and errors still reach the log and per-request INFO lines do not.

## Alternatives rejected

- Filter only the SDK's request logger: ties the server to an internal logger name of the SDK
- Add a setting for the log level: no one has asked to turn the request lines back on
