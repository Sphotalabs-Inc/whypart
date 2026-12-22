---
id: dec_dynulw
ai_tool: claude-code
model: claude-sonnet-5-5
oversight: pending
status: active
proposed_by: ai
recorded_at: '2026-12-21T05:33:29.896403Z'
justifies:
- packages/core/src/whypart_core/sync/state.py::SyncState
- packages/core/src/whypart_core/sync/repo.py::_is_option
- packages/core/src/whypart_core/sync/repo.py::commit_exists
- packages/mcp/src/whypart_mcp/server.py::_ignore_dotenv
watchers: []
context: state.yml and the git refs the sync code takes are untrusted input passed
  to git as plain arguments, so a value like --output=... could be read as an option,
  and the MCP SDK's settings open a .env in the working directory, which is often
  the application's own secrets file. How far should these be hardened when no exploit
  was found?
choice: last_synced_commit must be a hexadecimal commit id, enforced by a model validator
  so a bad state.yml raises SyncStateError. Every sync helper that takes a ref returns
  its normal cannot-tell answer for a value that starts with a dash, before git is
  run. The MCP server turns off the SDK's env_file once at creation, and a test watches
  for the open of a .env, because every FastMCP field is passed explicitly and the
  file cannot change behaviour, only be read.
alternatives_rejected:
- 'Add --end-of-options to every git call: it needs git 2.24 or newer and must be added
  at every call site, while a leading-dash check is one rule that works on every git version'
- 'Start the MCP server with its working directory set to .whypart: relative paths
  and the repo root fallback would change for every client'
- 'Leave the .env read alone because nothing consumes it: the file is still opened
  and parsed, and a malformed secrets file can put its values into an error message'
assumptions:
- No ref a person passes to a sync helper legitimately starts with a dash
- The SDK keeps reading its settings through model_config, which the test would catch
  if it stopped working
---

## Context

state.yml and the git refs the sync code takes are untrusted input passed to git as plain arguments, so a value like --output=... could be read as an option, and the MCP SDK's settings open a .env in the working directory, which is often the application's own secrets file. How far should these be hardened when no exploit was found?

## Choice

last_synced_commit must be a hexadecimal commit id, enforced by a model validator so a bad state.yml raises SyncStateError. Every sync helper that takes a ref returns its normal cannot-tell answer for a value that starts with a dash, before git is run. The MCP server turns off the SDK's env_file once at creation, and a test watches for the open of a .env, because every FastMCP field is passed explicitly and the file cannot change behaviour, only be read.

## Alternatives rejected

- Add --end-of-options to every git call: it needs git 2.24 or newer and must be added at every call site, while a leading-dash check is one rule that works on every git version
- Start the MCP server with its working directory set to .whypart: relative paths and the repo root fallback would change for every client
- Leave the .env read alone because nothing consumes it: the file is still opened and parsed, and a malformed secrets file can put its values into an error message

## Assumptions

- No ref a person passes to a sync helper legitimately starts with a dash
- The SDK keeps reading its settings through model_config, which the test would catch if it stopped working
