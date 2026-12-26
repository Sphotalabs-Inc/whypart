---
id: dec_rbjopi
ai_tool: claude-code
model: claude-sonnet-5-6
oversight: reviewed
status: active
proposed_by: ai
approved_by: iharpreet
approved_at: '2026-12-23T04:26:50.768127Z'
recorded_at: '2026-12-22T23:21:32.838962Z'
justifies:
- packages/cli/src/whypart_cli/ui_assets/level.js:25-44
- packages/cli/src/whypart_cli/ui_assets/level.js:52-70
- packages/cli/src/whypart_cli/ui_assets/app.js:244-250
- packages/cli/src/whypart_cli/ui_assets/app.js:206-216
anchor_hashes:
  packages/cli/src/whypart_cli/ui_assets/level.js:25-44: sha256:18f48051c7d46445
  packages/cli/src/whypart_cli/ui_assets/level.js:52-70: sha256:727f8abfab438ddc
  packages/cli/src/whypart_cli/ui_assets/app.js:244-250: sha256:bba9974b719dd302
  packages/cli/src/whypart_cli/ui_assets/app.js:206-216: sha256:cf206cfdd960d422
watchers: []
context: The Review tab needs a control for the review level that shows what each
  level asks and works from a keyboard, on a page that redraws itself after a change
  and whenever the ledger moves on disk. What control is it and how does it survive
  the redraws?
choice: A radio group with one line per level, saved as soon as one is chosen. Saves
  run one at a time so the last choice wins, the redraw hands focus back to the chosen
  radio, and a focused radio no longer counts as editing, so the page keeps updating
  after someone has used it.
alternatives_rejected:
- 'A drop-down list: shows only the chosen level, so what the others ask has to be
  listed again beside it'
- 'Radios with a separate Save button: one more step for a setting that is personal
  and reversible'
assumptions:
- Three levels stay few enough to show at once
- Passing through a level with the arrow keys and saving it is harmless
---

## Context

The Review tab needs a control for the review level that shows what each level asks and works from a keyboard, on a page that redraws itself after a change and whenever the ledger moves on disk. What control is it and how does it survive the redraws?

## Choice

A radio group with one line per level, saved as soon as one is chosen. Saves run one at a time so the last choice wins, the redraw hands focus back to the chosen radio, and a focused radio no longer counts as editing, so the page keeps updating after someone has used it.

## Alternatives rejected

- A drop-down list: shows only the chosen level, so what the others ask has to be listed again beside it
- Radios with a separate Save button: one more step for a setting that is personal and reversible

## Assumptions

- Three levels stay few enough to show at once
- Passing through a level with the arrow keys and saving it is harmless
