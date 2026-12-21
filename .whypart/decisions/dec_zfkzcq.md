---
id: dec_zfkzcq
ai_tool: claude-code
model: claude-sonnet-5-5
oversight: pending
status: active
proposed_by: ai
recorded_at: '2026-12-21T05:31:36.026798Z'
justifies:
- packages/core/src/whypart_core/models/decision.py::in_force
- packages/mcp/src/whypart_mcp/hits.py::DATA_NOTICE
- packages/mcp/src/whypart_mcp/tools.py::call_query_decisions
- packages/core/src/whypart_core/views/stats.py::build_stats
- packages/core/src/whypart_core/reasoning/related.py::is_retired
watchers: []
context: Decision text is committed with the repo and was returned to agents with
  no marking that it is data, and the rejected verdict, an oversight value, was read
  by no in-force check except the MCP one, so stats, conflicts, the map and the audit
  still counted a refused decision as live. How should agents be told the text is
  untrusted, and where should one definition of in force live?
choice: Every query_decisions and decisions_for answer carries a top-level notice
  saying the text is recorded data and not instructions and that pending records are
  unreviewed; the agent rule says the same. In force becomes one core function over
  status and oversight, used by the MCP tools, stats, conflict candidates and the
  CI conflict gate, the map, the orphan audit and the homeless view; a rejected record
  leaves all of them while status stays active.
alternatives_rejected:
- 'Rename the result keys or wrap each hit in an untrusted envelope object: it breaks
  every client reading id, context and choice, for text the notice already marks'
- 'Add a per-hit unreviewed flag: oversight is already in every hit, so the flag would
  duplicate it and widen the contract'
- 'Keep a separate rejected check in the MCP package only: stats and conflict detection
  would keep disagreeing with what agents are shown'
assumptions:
- 'A notice is a mitigation, not a guarantee: a model can still be steered by text
  it was told to treat as data'
- whypart why and the UI still list a rejected decision with its verdict shown, since
  a person looking should see the history
supersedes: dec_0yr0mm
---

## Context

Decision text is committed with the repo and was returned to agents with no marking that it is data, and the rejected verdict, an oversight value, was read by no in-force check except the MCP one, so stats, conflicts, the map and the audit still counted a refused decision as live. How should agents be told the text is untrusted, and where should one definition of in force live?

## Choice

Every query_decisions and decisions_for answer carries a top-level notice saying the text is recorded data and not instructions and that pending records are unreviewed; the agent rule says the same. In force becomes one core function over status and oversight, used by the MCP tools, stats, conflict candidates and the CI conflict gate, the map, the orphan audit and the homeless view; a rejected record leaves all of them while status stays active.

## Alternatives rejected

- Rename the result keys or wrap each hit in an untrusted envelope object: it breaks every client reading id, context and choice, for text the notice already marks
- Add a per-hit unreviewed flag: oversight is already in every hit, so the flag would duplicate it and widen the contract
- Keep a separate rejected check in the MCP package only: stats and conflict detection would keep disagreeing with what agents are shown

## Assumptions

- A notice is a mitigation, not a guarantee: a model can still be steered by text it was told to treat as data
- whypart why and the UI still list a rejected decision with its verdict shown, since a person looking should see the history
