---
id: dec_accz51
ai_tool: claude-code
model: claude-sonnet-5-5
oversight: pending
status: active
proposed_by: ai
recorded_at: '2026-12-21T05:20:45.178737Z'
justifies:
- packages/core/src/whypart_core/importer/agent_route.py::import_task
- packages/core/src/whypart_core/importer/agent_route.py::submit_candidates
- packages/core/src/whypart_core/importer/agent_route.py::_screened
watchers: []
context: The MCP backfill route (get_import_task) handed an agent commit message text
  and doc paths with no PII/secret screen, while `import` and `catchup` hold back
  any matching source before a model call, yet the agent's own model is usually off
  this machine. How should the agent route treat sources that match the screen, given
  the agent can also open any file itself?
choice: 'get_import_task runs the same screen_sources split as import, once per call.
  A matching source is held back whole: it is not listed to read, its commit text
  is never returned, and it is reported under held with its path and matched rule
  names. submit_candidates accepts only screened sources, so a held path is rejected
  and does not keep the queue from emptying. The task instructions tell the agent
  not to open or quote held paths.'
alternatives_rejected:
- 'Require the repo_text consent grant for the agent route: whypart cannot see the
  agent''s model or destination, so a grant bound to an origin cannot be checked,
  and a global opt-in is a separate decision'
- 'Mask the matching text and still return the source: a partly masked secret or address
  can still leak and the import path already holds back whole sources'
- 'Return only held counts, not paths: the person could not find and fix the file,
  and the paths are already in the repo'
assumptions:
- The screen cannot stop an agent opening a held doc that sits in the working tree;
  naming held paths and instructing the agent is the available mitigation
- An opt-in for the agent route, if wanted, is decided separately
---

## Context

The MCP backfill route (get_import_task) handed an agent commit message text and doc paths with no PII/secret screen, while `import` and `catchup` hold back any matching source before a model call, yet the agent's own model is usually off this machine. How should the agent route treat sources that match the screen, given the agent can also open any file itself?

## Choice

get_import_task runs the same screen_sources split as import, once per call. A matching source is held back whole: it is not listed to read, its commit text is never returned, and it is reported under held with its path and matched rule names. submit_candidates accepts only screened sources, so a held path is rejected and does not keep the queue from emptying. The task instructions tell the agent not to open or quote held paths.

## Alternatives rejected

- Require the repo_text consent grant for the agent route: whypart cannot see the agent's model or destination, so a grant bound to an origin cannot be checked, and a global opt-in is a separate decision
- Mask the matching text and still return the source: a partly masked secret or address can still leak and the import path already holds back whole sources
- Return only held counts, not paths: the person could not find and fix the file, and the paths are already in the repo

## Assumptions

- The screen cannot stop an agent opening a held doc that sits in the working tree; naming held paths and instructing the agent is the available mitigation
- An opt-in for the agent route, if wanted, is decided separately
