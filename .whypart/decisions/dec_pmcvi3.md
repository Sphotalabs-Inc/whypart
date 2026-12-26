---
id: dec_pmcvi3
ai_tool: claude-code
model: claude-sonnet-5-6
oversight: pending
status: active
proposed_by: ai
recorded_at: '2026-12-22T19:52:06.033654Z'
justifies:
- packages/core/src/whypart_core/views/review_need.py::review_reasons
- packages/core/src/whypart_core/views/review_need.py::_review_rules
- packages/core/src/whypart_core/views/review_need.py::_path_reasons
- packages/core/src/whypart_core/views/review_need.py::awaiting_verdict
watchers: []
context: Every pending decision asked for review, so the queue grew with each record
  and approval one by one did not scale. Which pending decisions should a person be
  asked about?
choice: 'Only those with a reason that can be stated: the record replaces a decision
  still in force, an anchor path matches a policy.yml rule that requires oversight
  (one naming paths, or failing without them) or a fixed list of sensitive path patterns,
  a stored verdict finds a conflict, or later code is built on it. An unreadable policy
  flags every pending record. Rule provenance filters are not applied, so a doubt
  asks. Reasons are computed when read and never written to a record; the rest stay
  pending and guide agents as before.'
alternatives_rejected:
- An approve-all action, which records reviews that did not happen
- Auto-accepting low-impact records, the same thing decided by software
- Letting the recording agent rate its own impact
- A new key in policy.yml, which older versions would refuse to parse
- Storing needs-review on the record, which goes stale when rules change
assumptions:
- A pending record that is not queued is still marked unreviewed wherever an agent
  reads it
- A starter catch-all warning rule should not count as asking for review
---

## Context

Every pending decision asked for review, so the queue grew with each record and approval one by one did not scale. Which pending decisions should a person be asked about?

## Choice

Only those with a reason that can be stated: the record replaces a decision still in force, an anchor path matches a policy.yml rule that requires oversight (one naming paths, or failing without them) or a fixed list of sensitive path patterns, a stored verdict finds a conflict, or later code is built on it. An unreadable policy flags every pending record. Rule provenance filters are not applied, so a doubt asks. Reasons are computed when read and never written to a record; the rest stay pending and guide agents as before.

## Alternatives rejected

- An approve-all action, which records reviews that did not happen
- Auto-accepting low-impact records, the same thing decided by software
- Letting the recording agent rate its own impact
- A new key in policy.yml, which older versions would refuse to parse
- Storing needs-review on the record, which goes stale when rules change

## Assumptions

- A pending record that is not queued is still marked unreviewed wherever an agent reads it
- A starter catch-all warning rule should not count as asking for review
