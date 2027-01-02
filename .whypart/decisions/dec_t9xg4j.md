---
id: dec_t9xg4j
ai_tool: claude-code
model: claude-sonnet-5-6
oversight: pending
status: active
proposed_by: ai
recorded_at: '2027-01-02T03:19:22.432663Z'
justifies:
- packages/core/src/whypart_core/decisions/review_date.py::set_review_date
- packages/cli/src/whypart_cli/review_by_cmd.py::run_review_by_cmd
- packages/core/src/whypart_core/models/decision.py::RecordDecisionInput
watchers: []
context: Who sets a decision's review date and owner, and through which command, when
  records are written by agents and approved by people?
choice: An agent may propose a date when recording but cannot name an owner. A person
  sets, moves or clears both with whypart review-by, which leaves the verdict and
  text untouched; the owner is the one given, else the existing one, else the git
  identity.
alternatives_rejected:
- 'Flags on whypart approve: a date also has to be moved on records already approved'
- 'Let an agent set the owner: it would name a person who never agreed to be asked'
- 'Make a passed date a reason in the review queue: the queue holds only pending records,
  and approved ones pass their date too'
assumptions: []
---

## Context

Who sets a decision's review date and owner, and through which command, when records are written by agents and approved by people?

## Choice

An agent may propose a date when recording but cannot name an owner. A person sets, moves or clears both with whypart review-by, which leaves the verdict and text untouched; the owner is the one given, else the existing one, else the git identity.

## Alternatives rejected

- Flags on whypart approve: a date also has to be moved on records already approved
- Let an agent set the owner: it would name a person who never agreed to be asked
- Make a passed date a reason in the review queue: the queue holds only pending records, and approved ones pass their date too
