---
id: dec_68cuur
ai_tool: claude-code
model: claude-sonnet-5-6
oversight: pending
status: active
proposed_by: human
recorded_at: '2026-12-28T05:12:16.335568Z'
justifies:
- packages/core/src/whypart_core/models/decision.py::normalize_effort
- packages/core/src/whypart_core/models/decision.py::DecisionFrontmatter
- packages/core/src/whypart_core/models/decision.py::RecordDecisionInput
- packages/mcp/src/whypart_mcp/tools.py::_effort_warnings
watchers: []
context: Should a decision record carry the reasoning effort the agent ran at, and
  in what form, when providers name their levels differently and the MCP server cannot
  read it itself?
choice: Add an optional effort field, reported by the agent beside model. It is any
  short lowercase label rather than a fixed set; an unusable value is left out with
  a warning and the record is still saved.
alternatives_rejected:
- 'A fixed set of levels: providers use different names and add new ones'
- 'Refusing the record on a bad value: it would lose a decision over optional detail'
- 'Reading it in the MCP server: the server process is not given the level, and it
  can change within a session'
- 'Folding it into the model string: it would break exact model ids'
assumptions:
- The value is self-reported, so it is context for a reader and not audit evidence
- Older versions ignore unknown frontmatter fields when reading
---

## Context

Should a decision record carry the reasoning effort the agent ran at, and in what form, when providers name their levels differently and the MCP server cannot read it itself?

## Choice

Add an optional effort field, reported by the agent beside model. It is any short lowercase label rather than a fixed set; an unusable value is left out with a warning and the record is still saved.

## Alternatives rejected

- A fixed set of levels: providers use different names and add new ones
- Refusing the record on a bad value: it would lose a decision over optional detail
- Reading it in the MCP server: the server process is not given the level, and it can change within a session
- Folding it into the model string: it would break exact model ids

## Assumptions

- The value is self-reported, so it is context for a reader and not audit evidence
- Older versions ignore unknown frontmatter fields when reading
