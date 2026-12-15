---
id: dec_ygai88
ai_tool: claude-code
model: claude-sonnet-5-5
oversight: pending
status: active
proposed_by: human
recorded_at: '2026-12-15T01:48:50.752460Z'
justifies:
- packages/cli/src/whypart_cli/agent_targets.py::TARGETS
- packages/cli/src/whypart_cli/config_formats.py::server_config_text
- packages/cli/src/whypart_cli/config_formats.py::has_server
watchers: []
context: How should `whypart init` connect Codex to a repository, given that Codex
  has both a global config in the home folder and a per-project one?
choice: Write a per-project .codex/config.toml (git-ignored, created only when absent)
  and put the decision-capture rule in AGENTS.md. The global Codex config is never
  written.
alternatives_rejected:
- Keep printing the global config location for the user to edit by hand
- 'Write the global config: its fixed repo root would send every project''s decisions
  into one repository'
- Add a TOML writing dependency for a table that holds only strings and a list of
  strings
assumptions:
- Codex loads a project's config only after the project is trusted
- Codex reads AGENTS.md by default
---

## Context

How should `whypart init` connect Codex to a repository, given that Codex has both a global config in the home folder and a per-project one?

## Choice

Write a per-project .codex/config.toml (git-ignored, created only when absent) and put the decision-capture rule in AGENTS.md. The global Codex config is never written.

## Alternatives rejected

- Keep printing the global config location for the user to edit by hand
- Write the global config: its fixed repo root would send every project's decisions into one repository
- Add a TOML writing dependency for a table that holds only strings and a list of strings

## Assumptions

- Codex loads a project's config only after the project is trusted
- Codex reads AGENTS.md by default
