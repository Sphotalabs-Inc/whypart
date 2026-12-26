---
id: dec_vd7155
ai_tool: claude-code
model: claude-sonnet-5-6
oversight: pending
status: active
proposed_by: ai
recorded_at: '2026-12-23T04:49:05.799095Z'
justifies:
- packages/core/src/whypart_core/views/review_metrics.py::give_verdict
- packages/core/src/whypart_core/views/review_metrics.py::_reasons_for
- packages/cli/src/whypart_cli/approve_cmd.py::run_approve_cmd
- packages/cli/src/whypart_cli/ui_approve.py::_approve
watchers: []
context: Counting a verdict needs the record's reasons from before the verdict is
  written. approve_decision is the one transition out of pending, but working out
  reasons imports code that itself imports the decisions package. Where does the counting
  go?
choice: A core function, give_verdict, reads the reasons, calls approve_decision,
  then logs. whypart approve and the UI's approve action call it; approve_decision
  stays free of metrics. Any failure while reading the reasons is swallowed, so counting
  never stops a person's verdict.
alternatives_rejected:
- Count inside approve_decision with an import inside the function, which makes the
  decision logic depend on the view layer
- Count separately in the CLI and the UI handler, which would be two copies of the
  same steps
assumptions:
- A new way of giving a verdict calls give_verdict, or it goes uncounted
---

## Context

Counting a verdict needs the record's reasons from before the verdict is written. approve_decision is the one transition out of pending, but working out reasons imports code that itself imports the decisions package. Where does the counting go?

## Choice

A core function, give_verdict, reads the reasons, calls approve_decision, then logs. whypart approve and the UI's approve action call it; approve_decision stays free of metrics. Any failure while reading the reasons is swallowed, so counting never stops a person's verdict.

## Alternatives rejected

- Count inside approve_decision with an import inside the function, which makes the decision logic depend on the view layer
- Count separately in the CLI and the UI handler, which would be two copies of the same steps

## Assumptions

- A new way of giving a verdict calls give_verdict, or it goes uncounted
