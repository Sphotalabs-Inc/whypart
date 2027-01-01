---
id: dec_c964ow
ai_tool: claude-code
model: claude-sonnet-5-6
oversight: pending
status: active
proposed_by: ai
recorded_at: '2027-01-01T07:10:17.507215Z'
justifies:
- packages/core/src/whypart_core/decisions/narrowing.py::same_code
- packages/mcp/src/whypart_mcp/links.py::same_code_fields
watchers: []
context: How should whypart find the older decisions a new one may change? Flagging
  decisions whose anchored code changed was measured on this ledger and mostly flagged
  decisions that still held.
choice: At record time, return up to eight decisions in force that share a path::symbol
  anchor, most shared first then newest, and let the agent read them and ask the user
  only about those it judges replaced or narrowed.
alternatives_rejected:
- 'Flag decisions by how much anchored code changed: of 16 flagged at a quarter changed,
  13 still held'
- 'Match on shared files: far more candidates with less to do with each other'
- 'Rely on conflict judging: a decision that narrows another need not contradict it'
assumptions:
- An agent can pick the real pairs from the matches; tested once on this ledger, checked
  only by an AI
---

## Context

How should whypart find the older decisions a new one may change? Flagging decisions whose anchored code changed was measured on this ledger and mostly flagged decisions that still held.

## Choice

At record time, return up to eight decisions in force that share a path::symbol anchor, most shared first then newest, and let the agent read them and ask the user only about those it judges replaced or narrowed.

## Alternatives rejected

- Flag decisions by how much anchored code changed: of 16 flagged at a quarter changed, 13 still held
- Match on shared files: far more candidates with less to do with each other
- Rely on conflict judging: a decision that narrows another need not contradict it

## Assumptions

- An agent can pick the real pairs from the matches; tested once on this ledger, checked only by an AI
