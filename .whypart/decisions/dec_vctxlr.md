---
id: dec_vctxlr
ai_tool: claude-code
model: claude-sonnet-5-6
oversight: pending
status: active
proposed_by: ai
recorded_at: '2026-12-27T22:08:27.022511Z'
justifies:
- packages/core/src/whypart_core/reasoning/anchors.py::drifted_loci
watchers: []
context: A line range that runs past the end of its file warned at record time but
  never appeared in the list of anchors to check. How should status and the UI report
  it?
choice: The line-anchor check reports a fourth reason, past_end, for a range ending
  beyond the last line that has no fingerprint or whose fingerprinted lines are intact.
  It is listed with moved and lost anchors and is not counted as orphaned. Moved or
  lost takes precedence, so a locus is listed once.
alternatives_rejected:
- 'Count it as orphaned: a range that starts inside the file still points at code'
- 'Report it from the missing-file-or-symbol check: hand placement and decision suggestion
  use that check to mean the anchor points at nothing'
assumptions: []
---

## Context

A line range that runs past the end of its file warned at record time but never appeared in the list of anchors to check. How should status and the UI report it?

## Choice

The line-anchor check reports a fourth reason, past_end, for a range ending beyond the last line that has no fingerprint or whose fingerprinted lines are intact. It is listed with moved and lost anchors and is not counted as orphaned. Moved or lost takes precedence, so a locus is listed once.

## Alternatives rejected

- Count it as orphaned: a range that starts inside the file still points at code
- Report it from the missing-file-or-symbol check: hand placement and decision suggestion use that check to mean the anchor points at nothing
