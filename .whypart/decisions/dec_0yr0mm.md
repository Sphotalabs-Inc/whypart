---
id: dec_0yr0mm
ai_tool: claude-code
model: claude-sonnet-5-5
oversight: pending
status: active
proposed_by: ai
recorded_at: '2026-12-20T23:04:54.801567Z'
justifies:
- packages/mcp/src/whypart_mcp/hits.py::in_force
- packages/mcp/src/whypart_mcp/hits.py::is_rejected
- packages/mcp/src/whypart_mcp/tools.py::call_query_decisions
- packages/mcp/src/whypart_mcp/tools.py::call_decisions_for
watchers: []
context: A decision a person rejected with `whypart approve --as rejected` keeps status
  active, and the MCP in_force check read status only, so decisions_for and query_decisions
  kept handing it to agents as guidance. How should agent-facing results treat a rejected
  record?
choice: A record whose oversight is rejected is not in force for agents. query_decisions
  drops it from its results and total, and decisions_for counts it under out_of_force
  and does not return it. The rule lives in the MCP hits module and leaves status,
  the on-disk record and the ledger views unchanged.
alternatives_rejected:
- 'Mark a rejected record in the result and keep returning it, as is done for superseded
  ones: the text of a record a person refused still reaches the agent, which is the
  prompt-injection exposure'
- 'Make approve --as rejected also set status to retired: rejection is a verdict on
  whether the choice was right, not a lifecycle retirement, and a status change would
  rewrite an append-only verdict record'
- 'Add rejected to OUT_OF_FORCE in core: that set is status values, and the change
  would silently alter stats, the map and the ledger audit in the same release'
assumptions:
- Core views such as stats and why still count a rejected decision as in force; that
  is a separate, wider change
- A pending record stays visible to agents, labelled by its oversight field
---

## Context

A decision a person rejected with `whypart approve --as rejected` keeps status active, and the MCP in_force check read status only, so decisions_for and query_decisions kept handing it to agents as guidance. How should agent-facing results treat a rejected record?

## Choice

A record whose oversight is rejected is not in force for agents. query_decisions drops it from its results and total, and decisions_for counts it under out_of_force and does not return it. The rule lives in the MCP hits module and leaves status, the on-disk record and the ledger views unchanged.

## Alternatives rejected

- Mark a rejected record in the result and keep returning it, as is done for superseded ones: the text of a record a person refused still reaches the agent, which is the prompt-injection exposure
- Make approve --as rejected also set status to retired: rejection is a verdict on whether the choice was right, not a lifecycle retirement, and a status change would rewrite an append-only verdict record
- Add rejected to OUT_OF_FORCE in core: that set is status values, and the change would silently alter stats, the map and the ledger audit in the same release

## Assumptions

- Core views such as stats and why still count a rejected decision as in force; that is a separate, wider change
- A pending record stays visible to agents, labelled by its oversight field
