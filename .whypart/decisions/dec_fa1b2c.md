---
id: dec_fa1b2c
ai_tool: claude-code
model: claude-sonnet-5-5
oversight: pending
status: active
proposed_by: ai
recorded_at: '2026-12-15T03:08:03.232305Z'
justifies:
- packages/cli/src/whypart_cli/install_env.py::unrelated_packages
- packages/cli/src/whypart_cli/install_env.py::shared_environment_warning
watchers: []
context: An install into an application's virtual environment can replace the application's
  libraries before whypart runs at all. Can whypart notice this afterwards, how should
  it tell an application environment from its own, and should it repair anything?
choice: init warns, and changes nothing, when the directory holding the running whypart
  also holds packages that no requirement in whypart's dependency tree names. Editable
  installs and build tooling are ignored. Repair is documented as recreating the environment
  from the app's lock file.
alternatives_rejected:
- 'Judge by location, a virtual environment inside the repository: misses environments
  kept beside it or in a cache directory, and flags a checkout that runs its own copy'
- 'Trust only uv and pipx marker files: flags a virtual environment someone made just
  for whypart'
- 'Uninstall or reinstall packages automatically: whypart does not know which versions
  the application had, and changing an app''s environment can break it further'
- 'Refuse to run in a shared environment: the damage is already done and a false positive
  would block setup'
assumptions:
- An application environment holds at least one package outside whypart's dependency
  tree; one that does not is missed
- Following every extra and marker errs towards no warning
---

## Context

An install into an application's virtual environment can replace the application's libraries before whypart runs at all. Can whypart notice this afterwards, how should it tell an application environment from its own, and should it repair anything?

## Choice

init warns, and changes nothing, when the directory holding the running whypart also holds packages that no requirement in whypart's dependency tree names. Editable installs and build tooling are ignored. Repair is documented as recreating the environment from the app's lock file.

## Alternatives rejected

- Judge by location, a virtual environment inside the repository: misses environments kept beside it or in a cache directory, and flags a checkout that runs its own copy
- Trust only uv and pipx marker files: flags a virtual environment someone made just for whypart
- Uninstall or reinstall packages automatically: whypart does not know which versions the application had, and changing an app's environment can break it further
- Refuse to run in a shared environment: the damage is already done and a false positive would block setup

## Assumptions

- An application environment holds at least one package outside whypart's dependency tree; one that does not is missed
- Following every extra and marker errs towards no warning
