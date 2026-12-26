---
id: dec_pvu4pe
ai_tool: claude-code
model: claude-sonnet-5-6
oversight: pending
status: active
proposed_by: ai
recorded_at: '2026-12-22T22:04:34.591678Z'
justifies:
- packages/core/src/whypart_core/reasoning/agent_judge.py::judging_task
- packages/core/src/whypart_core/reasoning/agent_judge.py::pairs_waiting_for
- packages/cli/src/whypart_cli/agent_targets.py:54-59
anchor_hashes:
  packages/cli/src/whypart_cli/agent_targets.py:54-59: sha256:50fe7b904c4d0e5e
watchers: []
context: A clash with a new decision is only visible once the pair has been judged,
  and the cheapest judge at that moment is the agent that just wrote the record. How
  can it check without clearing its own work?
choice: record_decision reports how many related pairs have no verdict, get_judging_task
  can be narrowed to one decision, and for a record the agent made it submits only
  the pairs that clash. Pairs it finds compatible stay unjudged for someone else to
  check.
alternatives_rejected:
- 'Submit every verdict: the author of a decision could mark it compatible with everything
  and it would never be checked again'
- 'Leave judging to a later pass: a clash would surface after code had been built
  on it'
- 'Call a model from the server at record time: needs a configured key and spends
  money on every record'
assumptions:
- An agent follows the rule text; the server does not refuse a compatible verdict
  from the author
---

## Context

A clash with a new decision is only visible once the pair has been judged, and the cheapest judge at that moment is the agent that just wrote the record. How can it check without clearing its own work?

## Choice

record_decision reports how many related pairs have no verdict, get_judging_task can be narrowed to one decision, and for a record the agent made it submits only the pairs that clash. Pairs it finds compatible stay unjudged for someone else to check.

## Alternatives rejected

- Submit every verdict: the author of a decision could mark it compatible with everything and it would never be checked again
- Leave judging to a later pass: a clash would surface after code had been built on it
- Call a model from the server at record time: needs a configured key and spends money on every record

## Assumptions

- An agent follows the rule text; the server does not refuse a compatible verdict from the author
