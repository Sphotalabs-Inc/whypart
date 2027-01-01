---
id: dec_epkb1d
ai_tool: claude-code
model: claude-sonnet-5-6
oversight: pending
status: active
proposed_by: ai
recorded_at: '2027-01-01T07:10:16.921286Z'
justifies:
- packages/core/src/whypart_core/decisions/narrowing.py::narrowed_by_map
- packages/core/src/whypart_core/decisions/narrowing.py::check_narrows
- packages/core/src/whypart_core/views/review_need.py::_standing_reasons
watchers: []
context: A later choice often changes only part of an older decision, and supersedes
  takes the whole older record out of force, so no link was recorded and the older
  one read as fully current. How should a partial change be linked?
choice: A separate list field, narrows, on the newer record. The older record stays
  in force and is never rewritten; narrowed_by is computed when read. A pending narrowing
  is shown at once because it removes no authority; a rejected, retired or superseded
  narrower stops counting. Narrowing an in-force decision is a review reason.
alternatives_rejected:
- 'Reuse supersedes: it removes the whole older decision, including the parts that
  still hold'
- 'Write narrowed_by into the older file: rewrites a record that may carry a verdict'
- 'Show the narrowing only after approval: most records stay pending, so agents would
  keep following the older text unchanged'
assumptions: []
---

## Context

A later choice often changes only part of an older decision, and supersedes takes the whole older record out of force, so no link was recorded and the older one read as fully current. How should a partial change be linked?

## Choice

A separate list field, narrows, on the newer record. The older record stays in force and is never rewritten; narrowed_by is computed when read. A pending narrowing is shown at once because it removes no authority; a rejected, retired or superseded narrower stops counting. Narrowing an in-force decision is a review reason.

## Alternatives rejected

- Reuse supersedes: it removes the whole older decision, including the parts that still hold
- Write narrowed_by into the older file: rewrites a record that may carry a verdict
- Show the narrowing only after approval: most records stay pending, so agents would keep following the older text unchanged
