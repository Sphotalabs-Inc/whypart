---
id: dec_duenzl
ai_tool: claude-code
model: claude-sonnet-5-5
oversight: pending
status: active
proposed_by: ai
recorded_at: '2026-12-15T02:34:49.530228Z'
justifies:
- packages/core/src/whypart_core/reasoning/embeddings.py::LOCAL_EMBEDDER_INSTALL_HINT
- docs/install.md::Keep it out of your app
watchers: []
context: whypart's MCP dependency requires a recent PyJWT, so installing whypart into
  an application's virtual environment can replace libraries the application depends
  on. Where should the install instructions and the missing-embedder message send
  people?
choice: Always to an isolated tool environment (uvx, uv tool install or pipx), with
  uv installed by its own installer, a stated warning against installing into the
  app's environment and a repair procedure. The missing-embedder hint becomes a uv
  tool install command pinned to this release.
alternatives_rejected:
- 'Keep offering pip install inside a virtual environment: people read that as their
  application''s virtual environment'
- 'Keep the pinned pip install hint: following it from an activated app environment
  puts whypart''s dependencies there'
- 'Make the MCP SDK an optional extra so a plain install does not pull PyJWT: it breaks
  the one-command install and still shares pydantic and other libraries with the app'
assumptions:
- People installing with pipx or a checkout can follow the install page for the embeddings
  extra
supersedes: dec_q9lj3d
---

## Context

whypart's MCP dependency requires a recent PyJWT, so installing whypart into an application's virtual environment can replace libraries the application depends on. Where should the install instructions and the missing-embedder message send people?

## Choice

Always to an isolated tool environment (uvx, uv tool install or pipx), with uv installed by its own installer, a stated warning against installing into the app's environment and a repair procedure. The missing-embedder hint becomes a uv tool install command pinned to this release.

## Alternatives rejected

- Keep offering pip install inside a virtual environment: people read that as their application's virtual environment
- Keep the pinned pip install hint: following it from an activated app environment puts whypart's dependencies there
- Make the MCP SDK an optional extra so a plain install does not pull PyJWT: it breaks the one-command install and still shares pydantic and other libraries with the app

## Assumptions

- People installing with pipx or a checkout can follow the install page for the embeddings extra
