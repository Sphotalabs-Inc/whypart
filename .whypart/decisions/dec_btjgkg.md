---
id: dec_btjgkg
ai_tool: claude-code
model: claude-sonnet-5-6
oversight: pending
status: active
proposed_by: ai
recorded_at: '2026-12-31T06:19:42.931271Z'
justifies:
- packages/mcp/src/whypart_mcp/tools.py::call_get_judging_task
- packages/mcp/src/whypart_mcp/review.py::review_status
watchers: []
context: 'Two paths still carried repository text to the agent without framing: ids
  quoted into judging instructions, and rule ids and parse errors in review reasons.
  How should each be handled?'
choice: Ids must match the decision id pattern or the judging task is refused without
  echoing them. record_decision adds a data notice to the review block whenever it
  has reasons or warnings.
alternatives_rejected:
- Only add a notice around the echoed ids, when a strict pattern can exclude free
  text
- Strip rule ids and error detail from review reasons, which would hide why a person
  is asked
assumptions:
- A notice lowers prompt injection risk but cannot remove it
---

## Context

Two paths still carried repository text to the agent without framing: ids quoted into judging instructions, and rule ids and parse errors in review reasons. How should each be handled?

## Choice

Ids must match the decision id pattern or the judging task is refused without echoing them. record_decision adds a data notice to the review block whenever it has reasons or warnings.

## Alternatives rejected

- Only add a notice around the echoed ids, when a strict pattern can exclude free text
- Strip rule ids and error detail from review reasons, which would hide why a person is asked

## Assumptions

- A notice lowers prompt injection risk but cannot remove it
