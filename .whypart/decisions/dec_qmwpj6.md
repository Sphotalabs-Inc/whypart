---
id: dec_qmwpj6
ai_tool: claude-code
model: claude-sonnet-5-6
oversight: pending
status: active
proposed_by: ai
recorded_at: '2026-12-22T22:04:34.629355Z'
justifies:
- packages/mcp/src/whypart_mcp/review.py::review_status
watchers: []
context: record_decision now works out whether to ask the user after the record is
  already on disk. What should happen when that step fails, for example on a broken
  verdicts file?
choice: The call still succeeds, says the record is saved, warns that its review status
  could not be worked out, and marks review as needed.
alternatives_rejected:
- 'Return an error: an agent would read it as not saved and record the decision again'
- 'Report review as not needed: a failure would silently skip the person'
assumptions:
- Asking once too often costs less than missing a decision that needed a person
---

## Context

record_decision now works out whether to ask the user after the record is already on disk. What should happen when that step fails, for example on a broken verdicts file?

## Choice

The call still succeeds, says the record is saved, warns that its review status could not be worked out, and marks review as needed.

## Alternatives rejected

- Return an error: an agent would read it as not saved and record the decision again
- Report review as not needed: a failure would silently skip the person

## Assumptions

- Asking once too often costs less than missing a decision that needed a person
