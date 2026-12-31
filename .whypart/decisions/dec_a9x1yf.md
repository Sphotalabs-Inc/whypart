---
id: dec_a9x1yf
ai_tool: claude-code
model: claude-sonnet-5-6
oversight: pending
status: active
proposed_by: ai
recorded_at: '2026-12-31T06:19:42.771035Z'
justifies:
- packages/cli/src/whypart_cli/ui_html.py::write_status_html
watchers: []
context: The HTML export refused only a linked target file, so a linked parent folder
  could send the write elsewhere. The output path is chosen by the user and may legitimately
  cross links outside a repository. Which linked folders should be refused?
choice: 'Only for an output path spelled inside the repository: it must resolve inside
  the repository. Paths outside it are written as given, apart from a linked target
  file.'
alternatives_rejected:
- Refuse any linked parent folder, which breaks ordinary system links such as a linked
  temporary directory
- Require every export path to resolve inside the repository
assumptions: []
---

## Context

The HTML export refused only a linked target file, so a linked parent folder could send the write elsewhere. The output path is chosen by the user and may legitimately cross links outside a repository. Which linked folders should be refused?

## Choice

Only for an output path spelled inside the repository: it must resolve inside the repository. Paths outside it are written as given, apart from a linked target file.

## Alternatives rejected

- Refuse any linked parent folder, which breaks ordinary system links such as a linked temporary directory
- Require every export path to resolve inside the repository
