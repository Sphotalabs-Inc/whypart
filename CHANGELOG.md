# Changelog

Versions move in lockstep across `whypart-core`, `whypart` and `whypart-mcp`.

## 0.3.0a18 — pre-release

Run `whypart init` again after upgrading, to update the agent rule.

### Added

- `narrows` on a decision record: it changes part of an older decision, which stays in force and
  is shown with it.
- `record_decision` returns `same_code`, the other decisions on the same functions, and the new
  `link_decision` tool records which of them the new one replaces or narrows.
- Older versions ignore `narrows`, and drop it if they rewrite the record.
- You are asked to review a decision that narrows another, at every review level.
- A decision can have a review date and an owner, set with
  `whypart review-by <id> <date> [--owner <who>]`. Once the date passes, `status` and the Review
  tab list it and agents are told to ask before relying on it. Agents can propose a date.
- Older versions ignore both, and drop them if they rewrite the record.
- `import` and `catchup` read Cursor's `.mdc` rule files, without their settings header.

### Security

From Jason Brown's re-test of 0.3.0a17. Thank you.

- A call to a model on this machine no longer goes through `HTTP_PROXY`.
- No API key is sent to `127.0.0.1:11434`, the default `local` address. A local server that
  needs a key must listen on another port.
- `status --html` no longer leaves the repository through a link after `..`, or when the repo's
  path is spelled another way.
- whypart's own files are not written through any symlink, and a linked decision file is refused.
- Anchor warnings, `get_mapping_task` and `get_import_task` mark repository text as data.
- The `map` consent question names everything it sends.

## 0.3.0a17 — pre-release

From Jason Brown's re-test of 0.3.0a16. Thank you.

### Security

- The embedding and "built on" caches are no longer read or written through a symlink, even one
  that stays inside the repository.
- `status --html` refuses a path inside the repository whose folders link outside it.
- `get_judging_task` rejects anything that is not a decision id, and `record_decision` marks its
  review reasons and warnings as data.

### Fixed

- `config --provider local` without `--base-url` now means Ollama at `http://127.0.0.1:11434`,
  and asks for no consent. Before, the next model call asked to send data to an unset address.
- `openai_compatible` without `--base-url` now reports that it is required, without first asking
  for consent.

### Changed

- `query_decisions` and `get_judging_task` say that they write an embedding cache.
- When `map` refuses for lack of consent, it says that `--allow-cloud` never covers the API key.

## 0.3.0a16 — pre-release

These come from the testing notes of Jason Brown (@jasonbrown02). Thank you.

Run `whypart init` again after upgrading, to update the agent rule.

### Security

- `map --allow-cloud` no longer sends your API key without consent: it now covers file paths
  only. Scripts that relied on it need `whypart consent grant api_key` once.
- Only `localhost`, `127.0.0.1` and `::1` count as this machine. A `*.localhost` address now
  needs `https` and your consent.
- More writes and deletes refuse a link that leaves the repository: `.gitkeep`, the embedding
  cache and proposal reject. The HTML export does not write through a link.
- `get_judging_task` marks decision text as data and says which records are unreviewed.
- One git helper no longer accepts a ref that looks like an option.

### Added

- A decision record can carry `effort`, the reasoning effort your agent ran at, shown in the UI
  beside the model. It is what the agent reports, and providers name their levels differently.
  Older versions ignore it, and drop it if they rewrite the record.
- `whypart init --dry-run` lists what `init` would create or update, and writes nothing.

### Changed

- `query_decisions` without `semantic` now keeps records that contain every word of the query, in
  any order. It used to look for the whole query as one string.
- The MCP server logs warnings and errors only, no longer a line for every request.

### Fixed

- `decisions_for` and `query_decisions` now work in Claude Code's plan mode, which refused them.
  The six MCP tools that only read are marked read-only, so a client may also run them without
  asking first. The tools that record or submit are unchanged.
- A whole-file `decisions_for` or `why` labels an anchor to a symbol the file does not declare as
  *lost*, not as a `symbol` match.
- `whypart status` and the UI list a line range that runs past the end of its file.
- `whypart catchup` gives the reason for each anchor it lists, instead of saying every one names a
  file that no longer exists.
- The warning for a bare method name suggests the dotted form, such as `Router.route`.
- `whypart map --scan` no longer drops its `tooling` module, which left that module's files
  unplaced and made `map --drift` report them. A confirmed `tooling` module is no longer replaced
  either. Run `whypart map --scan` again to repair a proposed map.
- `whypart map --scan` counts proposed modules as `whypart modules` does, without buckets.

### Docs

- How to pin a version, and that each git worktree needs its own `whypart init`.

## 0.3.0a15 — pre-release

**The Review tab and `whypart status` now list fewer records.** They used to list every pending
decision, which turned reviewing into a chore. Now they list the ones with a reason to look: it
replaces another decision, touches a sensitive path or one your team's policy names, conflicts
with another, or later code is built on it. The rest are shown as **unreviewed**: still pending,
still given to your agent, and reviewable any time. To be asked about everything as before, run
`whypart review-level all`.

Run `whypart init` again after upgrading, to update the agent rule.

### Added

- Each decision that needs review says why, in `status`, the Review tab and the HTML export.
- `whypart review-level [all|standard|minimal]` and a selector on the Review tab set how much you
  are asked. It is personal and git-ignored; your team's policy rules apply at every level.
- `record_decision` returns `review` and `unjudged_related`, so your agent asks you about a
  record that needs it and checks it for clashes. `get_judging_task` accepts `decision_id`.
- With `metrics: true`, flagged records and verdicts are counted on your machine: ids, reasons,
  verdicts and levels only.

### Changed

- The Ask tab's **Needs review** filter is now **Pending review**, since it lists every pending
  decision.

## 0.3.0a14 — pre-release

Most of this release comes from the notes and security review of Jason Brown. Thank you.

### Added

- Agents are told when decisions clash: `decisions_for` and `query_decisions` results carry
  `conflicts_with` (the other decision, severity and why), from the verdicts already recorded by
  `whypart judge` or your agent. No model is called. The agent rule says to ask you which to
  follow, then to give you the `whypart dismiss` or `whypart supersede` command that records your
  answer. Run `whypart init` again to update it.

### Security

Upgrade if you run whypart in a repository you did not write.

- Sending your API key to a model off this machine now needs consent, tied to the address and to
  the variable name in `api_key_env`. This includes **Test connection** and `config --test`.
  **You will be asked once**; in CI, run `whypart consent grant api_key`.
- `get_import_task` holds back docs and commit messages that match the PII/secret check, and the
  agent rule runs a backfill only when you ask.
- Writes that would leave the repository through a symlink are refused.
- Decisions a person rejected are no longer given to agents or counted as in force. MCP results
  mark decision text as data.
- The sync watermark and git refs are validated, and the MCP server no longer opens `.env`.

### Fixed

- A whole-file lookup returns decisions anchored to a symbol.
- `why path::symbol` no longer returns line-range decisions from elsewhere in the file (#24).
- Symbols resolve in `.jsx`, `.mjs`, `.cjs` and shebang files, and in more JS/TS code.
- `record_decision` warns when an anchor names nothing, cannot be checked, runs past the end of
  the file or has no line span (#25), and when a replaced decision stays in force until
  approval (#26).

### Changed

- The agent rule asks for `decisions_for` before planning a change, not only before editing.
  Run `whypart init` again to update it.
- The `status` list of anchors says which entries its `orphaned` count covers.

## 0.3.0a13 — pre-release

### Changed

- The PyPI project page links a new demo video and shows a new poster. Captions for the video are
  in `docs/media/`. The code is the same as `0.3.0a12`.

## 0.3.0a12 — pre-release

### Added

- `init` warns when whypart is installed beside packages it does not need, such as in an
  application's virtual environment, and links to the repair steps. It does not change anything.

### Changed

- The install instructions say to keep whypart and uv out of an application's virtual
  environment, and how to repair one. The missing-embedder message now gives a `uv tool install`
  command in place of `pip install`.

### Fixed

- A whypart root in a subfolder of a git repository now reads git paths relative to that folder.
  `catchup`, `map` and `check --decisions --base` mixed top-level paths with folder paths, which
  hid changed documents and co-change and raised false name mismatches.
- `catchup` reports a renamed, uncommitted file under its new name instead of `old -> new`.
- Git output is read as UTF-8. On Windows, accented file names, commit messages and git user
  names came through garbled, and a file that is not UTF-8 could crash a command.

## 0.3.0a11 — pre-release

Tagged but not published to PyPI. These changes first reached it in `0.3.0a12`.

### Added

- `init` sets up Codex: it writes `.codex/config.toml` in the repo and the rule in `AGENTS.md`.
  Codex is detected by a `.codex` folder, `codex` on `PATH`, or its home folder. It reads the
  project config only once you have trusted the project.

## 0.3.0a10 — pre-release

### Changed

- New logo: a speech bubble with a question mark and a `whypart` wordmark.

### Fixed

- `WHYPART_EMBEDDING_PROVIDER` and the other model and policy settings are now read under the
  `WHYPART_` prefix. 0.3.0a9 only read them under an earlier prefix, so the `WHYPART_` names
  were silently ignored.

### Removed

- The one-time move of a ledger and consent folder from their previous locations, and the
  fallbacks for previous environment variable names, rule markers and editor entries.

## 0.3.0a9 — pre-release

### Changed

- The review UI now says what approving and retiring do: they update the decision record and never
  change, merge or revert your code. The **Retire** button reads **No longer applies**, the approve
  button reads **Approve reasoning**, and the dialogs, the state legend and the Conflicts and
  Orphaned lists say the same. The CLI commands (`approve`, `retire`) and the stored statuses are
  unchanged.
- The Map tab opens with a short line on what the map is for.
- A little more room between lines and cards in the UI.

### Added

- Marking a decision as no longer applying now shows what it leaves behind. The dialog lists the
  places it explained that no other decision in force explains, and `whypart retire` prints
  the same list. Nothing in your code changes. New `GET /api/impact?id=<decision>` for the UI.
- A "Help test the alpha" section in the README, and bug-report and feedback forms for GitHub
  issues that ask for the version, OS, install method and coding agent.

### Fixed

- **Edit map**: **Merge into…** and **Rename** now stay open. The page redrew itself on every
  button click, which closed the merge form and the rename box the moment they opened, so a
  module could not be merged or renamed from the UI (`whypart modules merge` and `rename`
  were unaffected).
- The UI no longer goes stale. It checks every few seconds (and when you return to the tab) whether
  a decision, proposal, verdict or the module map changed on disk, and redraws if so. It waits while
  a dialog is open, you are typing, or you are editing the map.
- Installing on an Intel Mac no longer needs a Rust compiler. `mcp` pulls in `cryptography`, whose
  releases from 49 on ship no Intel macOS wheel, so pip and uv built it from source and failed
  without Rust 1.83 or newer. `whypart-mcp` now keeps Intel Macs on `cryptography<49`, which
  has the wheel; every other platform is unchanged.
- The hint shown when the local embedder is missing names this release
  (`pip install 'whypart[embeddings]==0.3.0a9'`). Without a version, pip skips pre-releases
  and found nothing to install.

## 0.3.0a8 — pre-release

### Fixed

- `init` writes an MCP command that starts the install which ran it. A pip install run from its
  venv without activating it used to get `uvx whypart mcp`, which fails where uv is absent and
  otherwise fetches a different version; an older `whypart` earlier on `PATH` used to serve the
  new install's repo. The bare `whypart` is still written when `PATH` finds this same install,
  the absolute path of the launcher otherwise, and `uvx` only from a `uvx` run.
- The three packages require each other at exactly the release version, the `[embeddings]` extra
  included. A range let `pip install -U whypart` keep an older core or MCP server beside the
  new CLI. The release tag check refuses a tag while any sibling pin differs from it.
- The welcome, the `init` embeddings tip and the local-embedder hint link to the install docs on
  GitHub instead of `docs/install.md`, which is not in the wheels.
- The MCP server's `initialize` reply reports the `whypart-mcp` version instead of the `mcp`
  SDK's.

## 0.3.0a7 — pre-release

### Changed

- The GitHub Actions workflows run on the Node 24 releases of `actions/checkout`,
  `astral-sh/setup-uv`, `actions/upload-artifact` and `actions/download-artifact`, each pinned by
  commit SHA, and Dependabot keeps those pins current weekly. This clears the Node.js 20
  deprecation warning in CI and Release.
- `why` is now described everywhere as answering for "a line, function, or file", which is what it
  accepts (`why <file>`, `why <file>:<line>`, `why <file>::<function>`): the CLI help, the bare
  command's welcome, the README and the docs. The README and user manual show all three forms.
- The PyPI READMEs carry CI and PyPI badges, a "Watch the demo" poster linking to the demo video, and
  absolute links only.
- Bare `whypart` now prints a short getting-started guide and exits 0 instead of
  an argparse "arguments are required" error. In a folder that already has `.whypart/` it
  leads with `whypart status`; otherwise with `whypart init`.
- `whypart --help` lists the commands in groups (everyday, review, setup, advanced).
- A mistyped command suggests the closest real one (`whypart intt` -> "Did you mean `init`?")
  and points to `whypart --help`. It still exits 2, and other usage errors are unchanged.

## 0.3.0a6 — pre-release

First release cut from the public repository. It carries the `0.3.0a5` changes below unchanged;
the number moves because `0.3.0a5` was rehearsed before the repository was published and a version
can never be reused on an index.

## 0.3.0a5 — pre-release

### Security

- The secret linter now recognises Anthropic, OpenAI project, GitHub (classic and fine-grained),
  Slack, Stripe and Google keys, JWTs and PEM private-key headers. A phone number now needs
  separators or parentheses, so Unix timestamps and counts no longer read as one, and an SSH remote
  such as `git@host` is no longer taken for an email. A secret with no recognisable shape still passes.
- `whypart ui` refuses any request whose `Host` is not the address it printed, which closes a
  DNS-rebinding route to the session token. Open the UI at the `127.0.0.1` URL it prints, not `localhost`.
- `whypart-core` no longer reads a `.env` file from the current directory, and the settings
  nothing used (`WHYPART_FIXTURES_ROOT`, `WHYPART_BACKFILL_MONTHS`, `WHYPART_CRITICAL_PATH_GLOBS`, the OIDC, GitHub App
  and attestation keys, `WHYPART_CONFLICT_ENDPOINT_URL`) are gone. `WHYPART_EMBEDDING_PROVIDER` remains.

- Consent now matches what is sent: a model call that includes repository text says so, screens it
  for PII and secrets first, and `--preview` shows exactly what would be sent. Paths read from a
  repository must stay inside it (a symlink out of the checkout is refused), and model endpoints
  must be HTTPS and are never followed through a redirect.

### Release

- The release workflow refuses a tag that disagrees with the package versions or is not on `main`,
  publishes in dependency order (core, MCP, CLI) and uploads the exact files the gate tested.
- `scripts/verify_published.py` ends the MCP server and everything `uvx` started for it before its
  temporary directory is removed (Windows could not delete a directory a live process was in), and
  re-reads the index on each retry instead of a cached miss.

### Removed from `whypart-core`

- The coverage rollups and the audit report (`whypart_core.coverage`, `whypart_core.audit`,
  `CoverageMetrics`, `compute_coverage_metrics`) with their models, tests and goldens. They computed
  org-level figures that no command or MCP tool used.

### Licence and legal files

- Every package carries `NOTICE` beside `LICENSE` and names SphotaLabs Inc. as author. The repository
  gains `TRADEMARKS.md`, `CONTRIBUTING.md` (DCO sign-off, no CLA) and `SECURITY.md`.

### Windows

- The CLI writes UTF-8 to stdout and stderr, so a legacy code page no longer garbles `—` or raises
  `UnicodeEncodeError`.

### Packaging

- The logo no longer carries an embedded content-credentials manifest, which shrinks it by 44%.
- The core and MCP READMEs match what is published and what `init` writes (`pip install --pre`, the
  `whypart mcp` command), the user manual and runbook describe `init`'s agent detection, and the
  release checklist globs name the version.

### MCP

- `get_judging_task` takes optional `decision_a` and `decision_b`: naming both returns only that
  pair and tells the agent to stop. A pair that is not waiting for a verdict comes back empty with a
  note saying why. Batch instructions now continue only unless the user asked for a set number of
  pairs or one pair.
- `submit_candidates` returns a one-line `summary` (sources read, proposals staged or none found,
  how many remain), and `get_import_task` returns `total` and `done`. The agent is told to relay the
  summary, so a batch with no decisions is no longer silent.

### CLI

- `whypart judge --pair A B` judges one pair with the configured model (works with `--dry-run`).
- The `judge` and `import` errors for a repo with no model now point to the agent route.
- `init` tells Cursor users that Cursor reads `.cursor/mcp.json` only from the folder it has open.

### Local UI

- Settings says a model is optional and that the default is your coding agent's own model.
- The Map banner has an "Open Edit map" button for unplaced files and proposed modules.
- Confirm no longer asks "Confirm <id> as <name>?"; it confirms, then says who it was recorded as.
- A judged pair leads with "Verdict: Compatible." or "Verdict: Conflict.", then the reason, then
  "Judged by <tool/model> on <date>". Each unchecked pair shows an exact prompt for your agent, and
  the Check for conflicts card explains the every-pair, few-pairs and one-pair prompts.

## 0.3.0a4 — pre-release

### Open-core boundary

- **Removed from `whypart-core`:** the attestation log, evidence packs and GRC connectors, with
  their models and tests. They are the commercial tier and are no longer published. Nothing on the
  developer path used them; `whypart check --policy` is unchanged.
- `whypart_core` no longer exports `AttestationLog`, `verify_chain` or `verify_checkpoint`, and
  the `cryptography` dependency is gone.

## 0.3.0a3 — pre-release (TestPyPI only)

### MCP

- `get_import_task` and `submit_candidates`: your coding agent can propose decisions from the docs
  and commit messages it can already read, so backfill needs no API key and no local model. The
  proposals are staged like any other import; a person confirms each one.

### Local UI

- The setup step offers the agent route for importing, next to the configured-model route.

## 0.3.0a2 — pre-release (TestPyPI only)

- `cryptography` 50 is now the minimum, and the lock file takes the patched releases for the open
  dependency advisories. No behaviour change.

## 0.3.0a1 — pre-release (TestPyPI only)

A pre-release because the decision record format gained fields and a published version number
can never be reused.

### CLI

- `whypart mcp` runs the MCP server, so `uv tool install whypart` is the whole install (S57).
- `init` sets up only the agents the repo uses (`--agents all` for every one), writes `policy.yml`
  only with `--policy`, and its own rule files no longer count as decision candidates (S58).
- `why` prints the context, the choice, the rejected alternatives and who approved it; `--short`
  keeps the old three lines. A miss in a file that has decisions elsewhere lists them instead of
  saying nothing is recorded; `--json` gains an additive `nearby` list; the `why_invoked` metric
  records `match: near` (S59).

### Local UI

- Check related decisions for conflicts from the Review tab or one pair at a time from Ask: the same
  run as `whypart judge`, in the background, with progress and Stop. It starts only on a click.

### Decision record format (additions only; a 0.2.0 file loads and round-trips unchanged)

- `retired` status with `retired_by`, `retired_at`, `retired_reason` (S45).
- `superseded_by`, `superseded_decided_by`, `superseded_at`, `superseded_reason`, written on a
  decision when a person chooses another existing decision to stand in its place
  (`whypart supersede <id> --successor <id> --reason`, or Keep on a conflict in the UI).
  The decision that stands is not rewritten.
- `recorded_at` on every new record whatever its source, `approved_at` on `approve` and
  `confirm` (S45). Old files are not rewritten; views derive a missing `recorded_at` from git
  and label it.
- Optional `anchor_hashes`: a truncated hash of the lines each `path:START-END` locus pointed at,
  so `why` finds the code after it moves. It is a hash, never source (S52).

### Security

- **Decision ids are validated.** An id must look like `dec_` then lowercase letters, digits or `_`;
  anything else (such as `../../x`) is refused, and `record_decision` never overwrites an existing
  record.
- **A replacement takes effect when a person approves it.** `record_decision` with `supersedes`
  used to take the old decision out of force at once, while the replacement was still pending. The
  old decision now stays in force until `approve`; a rejected replacement changes nothing.
- **No remote embeddings.** The `remote` embedding provider, which could send decision text to a
  configured URL without consent, is removed. Embeddings are local (`deterministic` or `local`).
- **MCP is stdio only.** `--transport streamable-http`, `--host` and `--port` are removed: there was
  no authentication or TLS in front of that listener.
- **Data-handling wording narrowed.** The PII linter is documented as a pattern check for common
  accidents, not a guarantee that free text or imported docs hold no personal data or secrets.

### Changed behaviour

- `pip install whypart` now also installs `whypart-mcp`, so `whypart init` works without
  `uv` or a second install.
- **MCP `record_decision` can no longer grant a verdict.** `approved_by` and `oversight` stay in
  the signature for one release so existing rule files keep working, but they are ignored and the
  result carries a warning: every record is saved `pending` and a person gives the verdict with
  `whypart approve` or in `whypart ui` (S45).
- `confirm --confirmed-by` and `modules confirm|place --by` default to the checkout's git
  `user.name`, like `approve` and `retire` (S45).
- `check --decisions --base <ref>` warns when a verdict's recorded name differs from the author of
  the commit that added it; `--strict-identity` makes that fail (S45).
- **`query_decisions` result shape** (S50): at most `limit` hits (default 10), each compact (`id`,
  `context`, `choice`, `justifies`, `status`, `oversight`, `proposed_by`, `superseded_by`;
  `retired_reason` when retired), decisions in force first, plus `total` and `truncated`. Pass
  `full: true` for each record's `markdown`. The `top_k` parameter is replaced by `limit`.
- **Strict policy parsing** (S49): an unknown key in `policy.yml` is an error naming the rule, the
  key and the keys allowed there, and `whypart check` exits `2` instead of ignoring it. A
  policy that used `ai_assisted: true` under `when` was silently matching more than intended.
- `why` reports `moved` and `lost` anchors; `status` and the UI list them beside orphaned ones.

### Added

- `whypart init` writes each agent's MCP config and rule — Claude Code, Cursor, VS Code
  (Copilot) and `AGENTS.md` readers — instead of printing the rule. `--agents` and `--no-rules`
  select; a second run changes nothing (S46).
- MCP `decisions_for(paths, line)`: the decisions in force that cover a file, before editing it (S51).
- TypeScript and JavaScript symbol anchors, with no new dependency (S52).
- `whypart --version` and `whypart-mcp --version`.
- CI runs the full suite on macOS and Windows (S53).
