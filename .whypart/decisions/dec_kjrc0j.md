---
id: dec_kjrc0j
ai_tool: claude-code
model: claude-sonnet-5-5
oversight: pending
status: active
proposed_by: ai
recorded_at: '2026-12-21T05:29:45.954209Z'
justifies:
- packages/core/src/whypart_core/repo_files.py::contained_path
- packages/core/src/whypart_core/gitignore.py::append_ignore_rule
- packages/core/src/whypart_core/reasoning/cache.py::CachingEmbedder
- packages/cli/src/whypart_cli/agent_targets.py::write_rule
- packages/cli/src/whypart_cli/agent_targets.py::write_mcp_config
watchers: []
context: Only decision-file writes refused a committed symlink that resolves outside
  the repo; .gitignore, the agent rule and MCP config, config, verdicts, dismissals,
  sync state, module manifest, import tracking, metrics and the embedding cache all
  followed one, so a cloned repo could make whypart append to a file elsewhere in
  the home folder. How should writes under a repository be bounded?
choice: One helper, contained_path(root, path), resolves the target and raises RepoBoundaryError
  when it leaves the repo, which also catches a dangling link; every write under the
  repo calls it before creating directories or writing. A link that stays inside the
  repo is still allowed. Metrics and the embedding cache, which are best-effort, drop
  the write instead of raising; the cache resolves its directory once per embedder,
  not per entry. init surfaces the error through its existing ValueError handler.
alternatives_rejected:
- 'Refuse any symlink as the final path component: it would also break repos that
  legitimately link CLAUDE.md or AGENTS.md to one shared file inside the repo'
- 'Open every file with O_NOFOLLOW: it checks only the last component, so a linked
  .whypart directory would still redirect the write, and it is not portable to Windows'
- 'Check only the writes known to be reachable: the cache, metrics and verdict files
  are written automatically and a link in any of them is the same hole'
assumptions:
- 'Reads through a link are out of scope here: decision and doc reads already use
  the existing containment check'
- A repo that links an agent file to a target outside itself will see init refuse,
  and must remove the link
---

## Context

Only decision-file writes refused a committed symlink that resolves outside the repo; .gitignore, the agent rule and MCP config, config, verdicts, dismissals, sync state, module manifest, import tracking, metrics and the embedding cache all followed one, so a cloned repo could make whypart append to a file elsewhere in the home folder. How should writes under a repository be bounded?

## Choice

One helper, contained_path(root, path), resolves the target and raises RepoBoundaryError when it leaves the repo, which also catches a dangling link; every write under the repo calls it before creating directories or writing. A link that stays inside the repo is still allowed. Metrics and the embedding cache, which are best-effort, drop the write instead of raising; the cache resolves its directory once per embedder, not per entry. init surfaces the error through its existing ValueError handler.

## Alternatives rejected

- Refuse any symlink as the final path component: it would also break repos that legitimately link CLAUDE.md or AGENTS.md to one shared file inside the repo
- Open every file with O_NOFOLLOW: it checks only the last component, so a linked .whypart directory would still redirect the write, and it is not portable to Windows
- Check only the writes known to be reachable: the cache, metrics and verdict files are written automatically and a link in any of them is the same hole

## Assumptions

- Reads through a link are out of scope here: decision and doc reads already use the existing containment check
- A repo that links an agent file to a target outside itself will see init refuse, and must remove the link
