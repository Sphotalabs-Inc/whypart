---
id: dec_90z2fh
ai_tool: claude-code
model: claude-sonnet-5-6
oversight: pending
status: active
proposed_by: ai
recorded_at: '2026-12-27T22:08:27.484217Z'
justifies:
- packages/core/src/whypart_core/modules/buckets.py::bucket_modules
watchers: []
context: A module scan proposes a tooling module under the same id as the tooling
  bucket. Bucketing leftover files then replaced the module with a bucket holding
  only the leftovers, so its files became unplaced and drift reported them right after
  a scan. What should happen when a module already holds a bucket's id?
choice: A proposed module holding a bucket id takes the leftover files into its own
  paths and stays a module. A confirmed one is left exactly as a person confirmed
  it, and those files stay unplaced for drift to report.
alternatives_rejected:
- 'Give the scan''s tooling module a different id: does not repair maps where a tooling
  module is already confirmed, and shows two tooling entries'
- 'Grow a confirmed module too: a later map would change what a person confirmed'
- 'Send a confirmed module''s leftovers to the shared bucket: files the architecture
  calls tooling would be filed as shared code'
assumptions: []
---

## Context

A module scan proposes a tooling module under the same id as the tooling bucket. Bucketing leftover files then replaced the module with a bucket holding only the leftovers, so its files became unplaced and drift reported them right after a scan. What should happen when a module already holds a bucket's id?

## Choice

A proposed module holding a bucket id takes the leftover files into its own paths and stays a module. A confirmed one is left exactly as a person confirmed it, and those files stay unplaced for drift to report.

## Alternatives rejected

- Give the scan's tooling module a different id: does not repair maps where a tooling module is already confirmed, and shows two tooling entries
- Grow a confirmed module too: a later map would change what a person confirmed
- Send a confirmed module's leftovers to the shared bucket: files the architecture calls tooling would be filed as shared code
