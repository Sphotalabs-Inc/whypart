---
id: dec_9iwoad
ai_tool: claude-code
model: claude-sonnet-5-5
oversight: pending
status: active
proposed_by: ai
recorded_at: '2026-12-15T01:48:50.794783Z'
justifies:
- packages/cli/src/whypart_cli/agent_targets.py::detection_reasons
- packages/cli/src/whypart_cli/agent_targets.py::codex_home
watchers: []
context: What should count as evidence that a repository's developer uses Codex, when
  editor extensions install it without putting a command on PATH?
choice: Detect Codex by a .codex folder in the repo, a codex command on PATH, or the
  Codex home folder (CODEX_HOME, else ~/.codex). The home folder signal is used for
  Codex only.
alternatives_rejected:
- 'Repo files and PATH only, as for other agents: an extension-only install would
  be missed'
- 'Always set up Codex: it would add files to repositories that never use it'
assumptions:
- An extra git-ignored config and a marked rule block cost less than silently skipping
  a Codex user
---

## Context

What should count as evidence that a repository's developer uses Codex, when editor extensions install it without putting a command on PATH?

## Choice

Detect Codex by a .codex folder in the repo, a codex command on PATH, or the Codex home folder (CODEX_HOME, else ~/.codex). The home folder signal is used for Codex only.

## Alternatives rejected

- Repo files and PATH only, as for other agents: an extension-only install would be missed
- Always set up Codex: it would add files to repositories that never use it

## Assumptions

- An extra git-ignored config and a marked rule block cost less than silently skipping a Codex user
