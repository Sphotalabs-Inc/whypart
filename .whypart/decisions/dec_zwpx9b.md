---
id: dec_zwpx9b
ai_tool: claude-code
model: claude-sonnet-5-6
oversight: pending
status: active
proposed_by: ai
recorded_at: '2026-12-22T04:23:56.398421Z'
justifies:
- packages/core/src/whypart_core/reasoning/verdicts.py::standing_conflicts
- packages/mcp/src/whypart_mcp/hits.py::compact_hit
- packages/mcp/src/whypart_mcp/tools.py::call_decisions_for
watchers: []
context: decisions_for and query_decisions could hand an agent two decisions that
  clash with no sign of it, although judged verdicts were already stored in the repo
  and shown in the UI, status and CI. How should agent results carry conflicts without
  slowing every lookup or calling a model?
choice: Each affected hit carries conflicts_with (peer id, severity, explanation),
  built from the committed verdicts and dismissals alone. A pair drops out when a
  side left force, one replaces the other, either text changed since judging, or it
  was dismissed. The agent rule says to ask the user which to follow, and the data
  notice covers the explanation text.
alternatives_rejected:
- 'Reuse relate_in_repo as status does: it embeds every decision to rebuild the shortlist,
  which is too heavy to run before each edit'
- 'Include unjudged related pairs too: similar topic is not a conflict and agents
  would be told to stop on noise'
- 'Choose a winner for the agent by severity or recency: which decision holds is a
  person''s call'
assumptions:
- A verdict for a pair the current shortlist settings would no longer pick is still
  worth showing, so this can differ from status in that edge case
---

## Context

decisions_for and query_decisions could hand an agent two decisions that clash with no sign of it, although judged verdicts were already stored in the repo and shown in the UI, status and CI. How should agent results carry conflicts without slowing every lookup or calling a model?

## Choice

Each affected hit carries conflicts_with (peer id, severity, explanation), built from the committed verdicts and dismissals alone. A pair drops out when a side left force, one replaces the other, either text changed since judging, or it was dismissed. The agent rule says to ask the user which to follow, and the data notice covers the explanation text.

## Alternatives rejected

- Reuse relate_in_repo as status does: it embeds every decision to rebuild the shortlist, which is too heavy to run before each edit
- Include unjudged related pairs too: similar topic is not a conflict and agents would be told to stop on noise
- Choose a winner for the agent by severity or recency: which decision holds is a person's call

## Assumptions

- A verdict for a pair the current shortlist settings would no longer pick is still worth showing, so this can differ from status in that edge case
