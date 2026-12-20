---
id: dec_06roxm
ai_tool: claude-code
model: claude-sonnet-5-5
oversight: pending
status: active
proposed_by: ai
recorded_at: '2026-12-20T22:30:48.317499Z'
justifies:
- packages/core/src/whypart_core/consent.py::missing_classes
- packages/core/src/whypart_core/consent.py::granted_classes
- packages/core/src/whypart_core/consent.py::grant
- packages/cli/src/whypart_cli/config_cmd.py::run_config
- packages/cli/src/whypart_cli/ui_config.py::handle_test_config
watchers: []
context: A committed .whypart/config.yml chooses both the destination base_url and
  the api_key_env variable name, and the connection probe (config --test, UI Test
  connection) sent that variable's value to the destination with no consent check.
  How should an off-machine call be stopped from sending an arbitrary environment
  variable to a destination a repo picked?
choice: The key becomes its own consent class, api_key. Its grant is bound to the
  destination origin and to the api_key_env name, so changing either asks again. missing_classes
  adds api_key to every call whenever api_key_env is set and the model is off this
  machine, so import, judge, map, catchup and the probe all need it. The CLI probe
  passes through ensure_consent, and the UI probe returns 409 with need=consent.
alternatives_rejected:
- 'Restrict api_key_env to a fixed list of well-known key names: a repo can still
  name OPENAI_API_KEY and point base_url at its own host, and custom gateway setups
  would break'
- 'Gate only the probe and leave import and judge unchanged: the same repo-chosen
  variable and host reach the key through those commands, with the prompt never showing
  the variable name'
- 'Warn when config.yml came from git instead of being written on this machine: git
  provenance of a file is not reliably knowable and a warning does not stop the send'
assumptions:
- Existing users are asked once more for api_key before their next off-machine call,
  which is acceptable in the alpha
- A loopback model never receives a key off the machine, so it needs no grant
supersedes: dec_fiz4fj
---

## Context

A committed .whypart/config.yml chooses both the destination base_url and the api_key_env variable name, and the connection probe (config --test, UI Test connection) sent that variable's value to the destination with no consent check. How should an off-machine call be stopped from sending an arbitrary environment variable to a destination a repo picked?

## Choice

The key becomes its own consent class, api_key. Its grant is bound to the destination origin and to the api_key_env name, so changing either asks again. missing_classes adds api_key to every call whenever api_key_env is set and the model is off this machine, so import, judge, map, catchup and the probe all need it. The CLI probe passes through ensure_consent, and the UI probe returns 409 with need=consent.

## Alternatives rejected

- Restrict api_key_env to a fixed list of well-known key names: a repo can still name OPENAI_API_KEY and point base_url at its own host, and custom gateway setups would break
- Gate only the probe and leave import and judge unchanged: the same repo-chosen variable and host reach the key through those commands, with the prompt never showing the variable name
- Warn when config.yml came from git instead of being written on this machine: git provenance of a file is not reliably knowable and a warning does not stop the send

## Assumptions

- Existing users are asked once more for api_key before their next off-machine call, which is acceptable in the alpha
- A loopback model never receives a key off the machine, so it needs no grant
