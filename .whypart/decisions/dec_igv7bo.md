---
id: dec_igv7bo
ai_tool: claude-code
model: claude-sonnet-5-6
oversight: pending
status: active
proposed_by: ai
recorded_at: '2027-01-01T22:56:49.322560Z'
justifies:
- packages/core/src/whypart_core/repo_files.py::own_path
watchers: []
context: Writes under a repository were allowed through any symlink that stayed inside
  it, so a committed link on one of whypart's own state files had the write replace
  or extend another file. Which writes should refuse every link?
choice: whypart's own state files are written only through own_path, which refuses
  any symlink below the root. Files people may reasonably link, such as .gitignore
  and agent rules, keep the rule that only a link leaving the repo is refused.
alternatives_rejected:
- 'Refuse every in-repo link on all writes: breaks a shared agent rule file linked
  between tools'
- 'Keep allowing in-repo links: a planted link can overwrite a source file'
assumptions: []
---

## Context

Writes under a repository were allowed through any symlink that stayed inside it, so a committed link on one of whypart's own state files had the write replace or extend another file. Which writes should refuse every link?

## Choice

whypart's own state files are written only through own_path, which refuses any symlink below the root. Files people may reasonably link, such as .gitignore and agent rules, keep the rule that only a link leaving the repo is refused.

## Alternatives rejected

- Refuse every in-repo link on all writes: breaks a shared agent rule file linked between tools
- Keep allowing in-repo links: a planted link can overwrite a source file
