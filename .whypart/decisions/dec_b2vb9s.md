---
id: dec_b2vb9s
ai_tool: claude-code
model: claude-sonnet-5-6
oversight: pending
status: active
proposed_by: ai
recorded_at: '2026-12-23T04:49:05.713978Z'
justifies:
- packages/core/src/whypart_core/views/review_metrics.py::note_flagged
- packages/core/src/whypart_core/views/review_metrics.py::give_verdict
- packages/core/src/whypart_core/metrics.py::emit_new
- packages/core/src/whypart_core/metrics.py::_payload
watchers: []
context: To tell whether the review triggers are right, local metrics must say how
  often a record is flagged and what verdict flagged records get. A record can have
  several reasons, is shown many times, and can be approved without any screen having
  listed it. What counts as flagged, and how is a verdict tied to it?
choice: A record is flagged when it has any reason, whatever the personal level, and
  is logged once for each decision and reason with the level at first sighting. That
  is noted when the ledger view is built, when record_decision answers the agent,
  and again just before a verdict. The verdict event carries only the decision id,
  the verdict and the level, and is joined to the flags by id.
alternatives_rejected:
- Count only records the current level asks about, which would hide how often each
  trigger fires from anyone on minimal
- Repeat the reasons on the verdict event, which needs one field holding several values
- Count on every view build and de-duplicate when reporting, which grows the log without
  bound
- Note flags only where a list is shown, which misses records approved straight from
  the agent's message
assumptions:
- 'A decision id is safe to log locally: it is generated, or at least limited to lowercase
  letters, digits and underscores'
- No command reports these events yet; they are read from the log
---

## Context

To tell whether the review triggers are right, local metrics must say how often a record is flagged and what verdict flagged records get. A record can have several reasons, is shown many times, and can be approved without any screen having listed it. What counts as flagged, and how is a verdict tied to it?

## Choice

A record is flagged when it has any reason, whatever the personal level, and is logged once for each decision and reason with the level at first sighting. That is noted when the ledger view is built, when record_decision answers the agent, and again just before a verdict. The verdict event carries only the decision id, the verdict and the level, and is joined to the flags by id.

## Alternatives rejected

- Count only records the current level asks about, which would hide how often each trigger fires from anyone on minimal
- Repeat the reasons on the verdict event, which needs one field holding several values
- Count on every view build and de-duplicate when reporting, which grows the log without bound
- Note flags only where a list is shown, which misses records approved straight from the agent's message

## Assumptions

- A decision id is safe to log locally: it is generated, or at least limited to lowercase letters, digits and underscores
- No command reports these events yet; they are read from the log
