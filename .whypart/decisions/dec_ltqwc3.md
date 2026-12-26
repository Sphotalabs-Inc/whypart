---
id: dec_ltqwc3
ai_tool: claude-code
model: claude-sonnet-5-6
oversight: reviewed
status: active
proposed_by: human
approved_by: iharpreet
approved_at: '2026-12-23T04:27:42.057677Z'
recorded_at: '2026-12-22T23:11:48.104609Z'
justifies:
- packages/core/src/whypart_core/views/ledger.py::shared_dump
- packages/cli/src/whypart_cli/status_cmd.py::run_status_cmd
watchers: []
context: The static status export is a file meant to be shared and is built from the
  same view as the live page, which now holds the exporter's personal review level
  and who it asks about. What should the export carry?
choice: Each decision keeps its review reasons, which are the same for everyone. The
  level, its warning and choices, the needs-review flags and the two counts that follow
  the level are left out, so the export is the same whoever makes it and offers no
  selector.
alternatives_rejected:
- 'Mark what needs review at the default level whatever the exporter set: a split
  the exporter may not be working from'
- 'Mark what the exporter is asked about and state their level: publishes a personal
  setting and changes the file with who ran it'
assumptions:
- status --json stays complete, as it is read on the machine that made it
---

## Context

The static status export is a file meant to be shared and is built from the same view as the live page, which now holds the exporter's personal review level and who it asks about. What should the export carry?

## Choice

Each decision keeps its review reasons, which are the same for everyone. The level, its warning and choices, the needs-review flags and the two counts that follow the level are left out, so the export is the same whoever makes it and offers no selector.

## Alternatives rejected

- Mark what needs review at the default level whatever the exporter set: a split the exporter may not be working from
- Mark what the exporter is asked about and state their level: publishes a personal setting and changes the file with who ran it

## Assumptions

- status --json stays complete, as it is read on the machine that made it
