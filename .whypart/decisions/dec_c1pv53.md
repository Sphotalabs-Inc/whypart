---
id: dec_c1pv53
ai_tool: claude-code
model: claude-sonnet-5-6
oversight: pending
status: active
proposed_by: ai
recorded_at: '2026-12-22T23:05:16.363823Z'
justifies:
- packages/core/src/whypart_core/views/review_need.py::review_queue
- packages/core/src/whypart_core/views/review_need.py::_describe
- packages/core/src/whypart_core/views/ledger.py::build_ledger_view
watchers: []
context: The review level decides which pending decisions a person is asked about,
  and every surface (status, the Review tab, the export) needs that answer plus the
  reasons in words. Where is the split between asked and unreviewed worked out, and
  where are the reasons worded?
choice: Core works it out once per view build in review_queue, which reads git history
  once. Each decision in the view carries its reasons, each with a ready-made sentence,
  and a needs_review flag set from the level; surfaces only group and print. The sentence
  is added on a view-only subtype, so what record_decision returns keeps its two fields.
alternatives_rejected:
- 'Send only reasons and the level and let each surface apply the level: the rule
  would exist in Python and again in JavaScript'
- 'Word the reasons in each surface: status and the Review tab could drift apart'
- 'Add the sentence to ReviewReason itself: it would also change what record_decision
  returns to agents'
assumptions:
- Every surface is built from the ledger view
- One wording per reason suits both a terminal line and a card
---

## Context

The review level decides which pending decisions a person is asked about, and every surface (status, the Review tab, the export) needs that answer plus the reasons in words. Where is the split between asked and unreviewed worked out, and where are the reasons worded?

## Choice

Core works it out once per view build in review_queue, which reads git history once. Each decision in the view carries its reasons, each with a ready-made sentence, and a needs_review flag set from the level; surfaces only group and print. The sentence is added on a view-only subtype, so what record_decision returns keeps its two fields.

## Alternatives rejected

- Send only reasons and the level and let each surface apply the level: the rule would exist in Python and again in JavaScript
- Word the reasons in each surface: status and the Review tab could drift apart
- Add the sentence to ReviewReason itself: it would also change what record_decision returns to agents

## Assumptions

- Every surface is built from the ledger view
- One wording per reason suits both a terminal line and a card
