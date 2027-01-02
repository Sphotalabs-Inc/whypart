---
id: dec_68k3qv
ai_tool: claude-code
model: claude-sonnet-5-6
oversight: pending
status: active
proposed_by: ai
recorded_at: '2027-01-02T05:47:04.637813Z'
justifies:
- packages/core/src/whypart_core/importer/scan.py::_prose
- packages/core/src/whypart_core/importer/scan.py::_is_excluded
watchers: []
context: Cursor's .mdc rule files hold written decisions that import skipped, but
  they open with a settings header, and init writes its own .mdc rule whole with no
  markers to strip. How should a scan read them without extracting settings or whypart's
  own rule?
choice: Scan every .mdc file in the repo, drop its leading settings header, and skip
  whypart's own rule by its path, .cursor/rules/whypart.mdc, at any depth.
alternatives_rejected:
- 'Add begin and end markers to the Cursor rule: repos already initialised would keep
  the unmarked file until init is run again'
- 'Scan only .cursor/rules: the scan matches by file suffix, and .mdc rules in other
  folders would be missed'
- 'Send the settings header along with the rule text: it describes when Cursor loads
  a rule, not a decision'
assumptions:
- init is the only writer of .cursor/rules/whypart.mdc, and it overwrites the file
---

## Context

Cursor's .mdc rule files hold written decisions that import skipped, but they open with a settings header, and init writes its own .mdc rule whole with no markers to strip. How should a scan read them without extracting settings or whypart's own rule?

## Choice

Scan every .mdc file in the repo, drop its leading settings header, and skip whypart's own rule by its path, .cursor/rules/whypart.mdc, at any depth.

## Alternatives rejected

- Add begin and end markers to the Cursor rule: repos already initialised would keep the unmarked file until init is run again
- Scan only .cursor/rules: the scan matches by file suffix, and .mdc rules in other folders would be missed
- Send the settings header along with the rule text: it describes when Cursor loads a rule, not a decision

## Assumptions

- init is the only writer of .cursor/rules/whypart.mdc, and it overwrites the file
