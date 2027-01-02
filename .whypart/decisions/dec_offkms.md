---
id: dec_offkms
ai_tool: claude-code
model: claude-sonnet-5-6
oversight: pending
status: active
proposed_by: human
recorded_at: '2027-01-02T03:19:22.191301Z'
justifies:
- packages/core/src/whypart_core/decisions/review_date.py::review_due
- packages/core/src/whypart_core/models/decision.py::DecisionFrontmatter
- packages/mcp/src/whypart_mcp/hits.py::compact_hit
watchers: []
context: Some reasons behind a decision end without any code changing, such as a trial
  or a temporary limit, and nothing flagged those records. How should a record say
  when to look again and who to ask?
choice: Optional review_by and owner on the record. Once the date has passed a decision
  still in force is marked review_due in status, why, the UI and agent lookups, and
  the agent asks before relying on it. Nothing is retired, hidden or re-approved.
alternatives_rejected:
- 'Expire or retire a decision when its date passes: a date does not show that the
  reason ended'
- 'Flag decisions by how much their code changed: measured as wrong too often to be
  useful'
- 'Require a date on every record: most reasons have no natural end'
assumptions:
- The owner is the same kind of git identity already stored as approver
---

## Context

Some reasons behind a decision end without any code changing, such as a trial or a temporary limit, and nothing flagged those records. How should a record say when to look again and who to ask?

## Choice

Optional review_by and owner on the record. Once the date has passed a decision still in force is marked review_due in status, why, the UI and agent lookups, and the agent asks before relying on it. Nothing is retired, hidden or re-approved.

## Alternatives rejected

- Expire or retire a decision when its date passes: a date does not show that the reason ended
- Flag decisions by how much their code changed: measured as wrong too often to be useful
- Require a date on every record: most reasons have no natural end

## Assumptions

- The owner is the same kind of git identity already stored as approver
