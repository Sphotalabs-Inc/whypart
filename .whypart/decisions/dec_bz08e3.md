---
id: dec_bz08e3
ai_tool: claude-code
model: claude-sonnet-5-6
oversight: reviewed
status: active
proposed_by: ai
approved_by: iharpreet
approved_at: '2026-12-22T04:52:18.965933Z'
recorded_at: '2026-12-22T04:45:30.957337Z'
justifies:
- packages/cli/src/whypart_cli/agent_targets.py:30-48
anchor_hashes:
  packages/cli/src/whypart_cli/agent_targets.py:30-48: sha256:d72a902ca9525a97
watchers: []
context: When a user tells an agent how a marked conflict resolves, nothing is recorded
  and the mark returns next session. Who should write the resolution down?
choice: The agent rule tells the agent to give the user the exact dismiss or supersede
  command, filled with the ids and the user's reason, and not to run it. The record
  is made only by the person.
alternatives_rejected:
- 'Let the agent dismiss or supersede on the user''s say-so: a misread answer would
  silently hide a warning for the whole team, the same risk as an agent approving
  its own decision'
- 'Add a pending dismissal an agent proposes and a person approves in the UI: a larger
  feature, not needed to stop the answer being lost'
- 'Leave the rule as is: users would answer the same clash repeatedly'
assumptions:
- Pasting one command is acceptable friction in the alpha
- The rule is guidance an agent can ignore; the command line is not blocked for agents
---

## Context

When a user tells an agent how a marked conflict resolves, nothing is recorded and the mark returns next session. Who should write the resolution down?

## Choice

The agent rule tells the agent to give the user the exact dismiss or supersede command, filled with the ids and the user's reason, and not to run it. The record is made only by the person.

## Alternatives rejected

- Let the agent dismiss or supersede on the user's say-so: a misread answer would silently hide a warning for the whole team, the same risk as an agent approving its own decision
- Add a pending dismissal an agent proposes and a person approves in the UI: a larger feature, not needed to stop the answer being lost
- Leave the rule as is: users would answer the same clash repeatedly

## Assumptions

- Pasting one command is acceptable friction in the alpha
- The rule is guidance an agent can ignore; the command line is not blocked for agents
