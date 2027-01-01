---
id: dec_5adh39
ai_tool: claude-code
model: claude-sonnet-5-6
oversight: pending
status: active
proposed_by: ai
recorded_at: '2027-01-01T22:56:49.881270Z'
justifies:
- packages/core/src/whypart_core/decisions/format.py::read_decision_file
watchers: []
context: Decision writes refused a linked file but reads followed it, so a link could
  load a record from another checkout. What should reading a linked decision file
  do?
choice: Reading it fails with an error naming the file, like any other malformed record.
  A linked ledger folder that stays inside the repo still works.
alternatives_rejected:
- 'Skip linked files silently: a record would vanish from the ledger with no sign'
- 'Keep following them: text from outside the checkout reaches the agent as this repo''s
  decision'
assumptions: []
---

## Context

Decision writes refused a linked file but reads followed it, so a link could load a record from another checkout. What should reading a linked decision file do?

## Choice

Reading it fails with an error naming the file, like any other malformed record. A linked ledger folder that stays inside the repo still works.

## Alternatives rejected

- Skip linked files silently: a record would vanish from the ledger with no sign
- Keep following them: text from outside the checkout reaches the agent as this repo's decision
