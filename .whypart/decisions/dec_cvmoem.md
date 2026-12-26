---
id: dec_cvmoem
ai_tool: claude-code
model: claude-sonnet-5-6
oversight: pending
status: active
proposed_by: human
recorded_at: '2026-12-22T22:04:34.542569Z'
justifies:
- packages/core/src/whypart_core/review_level.py::read_review_level
- packages/core/src/whypart_core/review_level.py::write_review_level
- packages/core/src/whypart_core/views/review_need.py::asked_at
- packages/cli/src/whypart_cli/review_level_cmd.py::run_review_level_cmd
watchers: []
context: People differ in how many pending decisions they are willing to review. How
  much control should one person have, and what must they be unable to turn off?
choice: 'Three named personal levels (all, standard, minimal) kept in a git-ignored
  file in each checkout, standard by default. A level only changes who is asked: records
  stay pending and checks are unaffected. Minimal still asks about replacements, conflicts,
  the team''s policy rules and an unreadable policy. A level file that cannot be understood
  counts as all.'
alternatives_rejected:
- 'A numeric sensitivity or temperature setting: a person could not predict what a
  value leaves out'
- 'A level committed in the shared policy: one person''s appetite would change what
  teammates are asked'
- 'Let minimal also hide the team''s policy rules: a personal setting would override
  what the team requires'
- 'Fall back to standard when the file is broken: the gate would ask less than the
  person may have chosen'
assumptions:
- 'The level is guidance for who is asked, not a lock: a process with a shell can
  edit the file'
---

## Context

People differ in how many pending decisions they are willing to review. How much control should one person have, and what must they be unable to turn off?

## Choice

Three named personal levels (all, standard, minimal) kept in a git-ignored file in each checkout, standard by default. A level only changes who is asked: records stay pending and checks are unaffected. Minimal still asks about replacements, conflicts, the team's policy rules and an unreadable policy. A level file that cannot be understood counts as all.

## Alternatives rejected

- A numeric sensitivity or temperature setting: a person could not predict what a value leaves out
- A level committed in the shared policy: one person's appetite would change what teammates are asked
- Let minimal also hide the team's policy rules: a personal setting would override what the team requires
- Fall back to standard when the file is broken: the gate would ask less than the person may have chosen

## Assumptions

- The level is guidance for who is asked, not a lock: a process with a shell can edit the file
