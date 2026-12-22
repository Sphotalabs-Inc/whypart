---
id: dec_uh9rck
ai_tool: claude-code
model: claude-sonnet-5-5
oversight: pending
status: active
proposed_by: ai
recorded_at: '2026-12-20T20:20:04.562720Z'
justifies:
- packages/core/src/whypart_core/reasoning/symbol_loci.py::symbol_locus_warnings
- packages/core/src/whypart_core/reasoning/symbol_loci.py::_symbol_warning
- packages/core/src/whypart_core/reasoning/anchors.py::symbol_status
- packages/core/src/whypart_core/reasoning/anchors.py::locus_problem
watchers: []
context: 'record_decision accepted justifies loci that point at nothing: a missing
  file, or a symbol the file never declares, saved silently. The audit used by the
  views stays quiet whenever an extractor is unsure, which is right for ledger entries
  already saved but means a typo in a new locus on a file the extractor cannot read
  goes unnoticed. What should recording do about a locus that names nothing, or cannot
  be checked?'
choice: 'Recording still saves the record but now warns in three cases: the file is
  not in the repository (any locus form), a symbol is not declared in the file, and
  an extractor cannot tell whether it is (an unreadable file, or one the masker gives
  up on). The unsure case is a separate unverifiable status that only the recording
  path reports; the ledger audit keeps returning nothing for it. The checks share
  one split of a locus and one symbol status function with the audit, and run on the
  source text LocusSources already read, so each file is still read once per call.'
alternatives_rejected:
- 'Refuse to record a locus that names nothing: a new file or a rename mid-task would
  block capture, and a warning is enough because the agent can fix it on the same
  call'
- 'Warn only for a missing file or symbol and stay silent when unsure: that leaves
  exactly the files where a typo goes unnoticed, which is what the unverifiable status
  exists for'
- 'Call the existing audit per locus from the warning code: it reads and extracts
  each file again, against the read-once rule for recording'
- 'Make the audit itself report unverifiable anchors: it would flag ledger records
  for the extractor''s limits, which is noise a maintainer cannot act on'
assumptions:
- A warning in the result is read and acted on by the agent that recorded; the user
  cannot see it otherwise
- A line range past the end of a file is not checked here; only the file part of a
  line locus is
supersedes: ''
---

## Context

record_decision accepted justifies loci that point at nothing: a missing file, or a symbol the file never declares, saved silently. The audit used by the views stays quiet whenever an extractor is unsure, which is right for ledger entries already saved but means a typo in a new locus on a file the extractor cannot read goes unnoticed. What should recording do about a locus that names nothing, or cannot be checked?

## Choice

Recording still saves the record but now warns in three cases: the file is not in the repository (any locus form), a symbol is not declared in the file, and an extractor cannot tell whether it is (an unreadable file, or one the masker gives up on). The unsure case is a separate unverifiable status that only the recording path reports; the ledger audit keeps returning nothing for it. The checks share one split of a locus and one symbol status function with the audit, and run on the source text LocusSources already read, so each file is still read once per call.

## Alternatives rejected

- Refuse to record a locus that names nothing: a new file or a rename mid-task would block capture, and a warning is enough because the agent can fix it on the same call
- Warn only for a missing file or symbol and stay silent when unsure: that leaves exactly the files where a typo goes unnoticed, which is what the unverifiable status exists for
- Call the existing audit per locus from the warning code: it reads and extracts each file again, against the read-once rule for recording
- Make the audit itself report unverifiable anchors: it would flag ledger records for the extractor's limits, which is noise a maintainer cannot act on

## Assumptions

- A warning in the result is read and acted on by the agent that recorded; the user cannot see it otherwise
- A line range past the end of a file is not checked here; only the file part of a line locus is
