# whypart — Integration guide

**Decision memory for AI-assisted codebases — never lose the why behind a line, function, or file.**

**Audience:** Engineers and coding agents (Cursor, Claude Code, Copilot) integrating whypart into an application repository.  

Hand this file to an agent with: *“Follow `docs/integration.md` to wire whypart into this app.”*

---

## What you are integrating

whypart captures **Decision records** about AI-assisted code:

1. Agents **query** prior Decision records before choosing.
2. Agents **record** Decision records as markdown under `.whypart/decisions/`.
3. Optional **CI policy gate** blocks/warns PRs that violate `.whypart/policy.yml`.

Decision records live **in the application git repo** (portable).

### MCP is a stdio process, not a service — and it is optional

`whypart mcp` (the `whypart-mcp` server) is **spawned by your editor** over stdin/stdout, and it exits when the editor does. It never listens on a port, never runs unattended, and there is nothing to start or monitor. "Is the MCP server running?" — only while your editor is, and only because your editor launched it.

It is also **optional**. It buys you *live* capture: the agent calling `record_decision` / `query_decisions` mid-session. The entire `import → review → confirm → why` loop (§B) works with no MCP server at all.


---

## Quickstart from a clean clone (3 commands)

From the whypart repo root (offline, deterministic):

```bash
uv sync --all-packages --dev
uv run whypart init --root fixtures/sandbox/ts-app --whypart-root "$PWD"
uv run whypart why src/payments/retry.ts:4 --root fixtures/sandbox/ts-app
```

The fixture TypeScript app under `fixtures/sandbox/ts-app/` ships with a seeded Decision record (`dec_retry01`) so `why` returns a real answer immediately. Re-running `init` is safe — it never overwrites existing Decision records or a customized policy.

Expected `why` output (human-readable):

```text
dec_retry01
  choice: Exponential backoff with jitter
  oversight: reviewed
```

---

## TypeScript application repo

Provenance and `why` are **language-agnostic** (git metadata + `justifies` loci). TypeScript is the default quickstart because it matches the largest Cursor user base.

### 1. Scaffold the app repo

```bash
cd /absolute/path/to/your-ts-app
whypart init
```

Creates `.whypart/decisions/` (with `.gitkeep`), a `.whypart/policy.yml` stub, and prints MCP + Cursor rule snippets. Idempotent — safe to re-run.

### 2. Wire MCP (Cursor)

Use the JSON snippet printed by `init`, or see [section A](#a-cursor--claude-code--mcp-primary-path) below. Point `--repo-root` at your TypeScript app, not the whypart checkout.

### 3. Record Decision records with `justifies` loci

When an agent records a decision, include TypeScript paths:

```json
"justifies": ["src/payments/retry.ts:3-6"]
```

Commit `.whypart/decisions/*.md` with the PR.

### 4. Ask why at a line, function, or file

```bash
cd /absolute/path/to/your-ts-app
whypart why src/payments/retry.ts:4
whypart why src/payments/retry.ts:4 --json
whypart why src/payments/retry.ts::withRetry   # a function
whypart why src/payments/retry.ts              # a whole file
```

On a miss: exit `0` with `no decision justifies this line yet`.

Validate against the bundled fixture, from the whypart checkout:

```bash
uv run whypart why src/payments/retry.ts:4 --root fixtures/sandbox/ts-app
```

---

## Prerequisites

Full setup instructions are in [`install.md`](install.md); the short version:

- whypart installed **once per machine** as a uv tool, so `whypart` (and its `mcp` subcommand) is on your `PATH` from any repo.
- Target **application** repo path (the repo Cursor/Claude is editing — not necessarily the whypart repo).

**whypart is a developer tool, not a runtime dependency of your app.** Do not add it to
`requirements.txt`, `package.json`, or your production image. The only thing an application repo
commits is `.whypart/` — plain text decisions, policy, and config. The CLI, the UI assets, and
the MCP server all live in the tool install on each developer's machine.

Working from a checkout instead:

```bash
# From the whypart repo root
uv sync --all-packages --dev
```

---

## A. Cursor / Claude Code — MCP (optional; for live capture)

### 1. Check the server starts against the *application* repo

```bash
whypart mcp --repo-root /absolute/path/to/your-app
```

Stdio is the default transport (what Cursor expects). Running this by hand only proves it launches — it will sit waiting on stdin. **In normal use you never run this yourself:** the editor spawns it from the config below and it exits with the editor. Ctrl+C to stop it here.

### 2. Cursor MCP config

Add a server entry (Cursor **Settings → MCP**, or project `.cursor/mcp.json`):

```json
{
  "mcpServers": {
    "whypart": {
      "command": "whypart",
      "args": ["mcp", "--repo-root", "/absolute/path/to/your-app"]
    }
  }
}
```

| Flag / env | Meaning |
|---|---|
| `--repo-root` / `WHYPART_MCP_REPO_ROOT` | Where `.whypart/decisions/` is written |

Running from a checkout instead of a [tool install](install.md#install)? Wrap the command in `uv run --project /absolute/path/to/whypart` — **not `--directory`**, which moves the working directory into the checkout and repoints every relative path with it.

Restart Cursor / reload MCP after saving.

### 2b. VS Code (Copilot agent mode)

`whypart init` writes `.vscode/mcp.json`. VS Code's root key is `servers`, not
`mcpServers`, and the entry names its transport:

```json
{
  "servers": {
    "whypart": {
      "type": "stdio",
      "command": "whypart",
      "args": ["mcp", "--repo-root", "/absolute/path/to/your-app"]
    }
  }
}
```

The file is git-ignored (it holds an absolute path). The rule goes to
`.github/copilot-instructions.md`. When `whypart` is not on your `PATH`, `init` writes
the `uvx whypart mcp` form instead, so nothing else needs installing.

### 2c. Codex

`whypart init` writes `.codex/config.toml` in the repo:

```toml
[mcp_servers.whypart]
command = "whypart"
args = ["mcp", "--repo-root", "/absolute/path/to/your-app"]
```

The file is git-ignored (it holds an absolute path). The rule goes to `AGENTS.md`. Codex
reads a project's config only once you have trusted the project: open the repo in Codex,
accept the trust prompt, and `codex mcp list` should show `whypart`.

Codex may ask you to approve whypart's tools. `codex exec` cannot show that prompt, so it
cancels the calls unless you allow them for the run:

```bash
codex exec -c 'mcp_servers.whypart.default_tools_approval_mode="approve"' "your task"
```

`init` does not write that setting; what Codex may run without asking is your choice.

Keep this entry out of the global `~/.codex/config.toml`: a fixed `--repo-root` there would
write every project's decisions into one repo.

### 3. Tools the agent must use

#### `query_decisions`

Call **before** a non-trivial design choice.

| Argument | Type | Notes |
|---|---|---|
| `query` | string | Natural language or keywords |
| `paths` | string[]? | Optional path filters, e.g. `["payments/**"]`. Ignored when `semantic` is `true` |
| `semantic` | bool? | `true` = rank by embedding similarity, so a paraphrase finds the record; default keeps records that contain every word of the query, in any order |
| `limit` | int? | Most hits to return (default 10) |
| `full` | bool? | `true` adds each record's `markdown`; default is compact |

**Output:** `total` (matches before the limit), `truncated`, `warnings`, and `decisions`: each with `id`, `context`, `choice`, `justifies`, `status`, `oversight`, `proposed_by`, `superseded_by` (plus `retired_reason` when retired, `superseded_reason` when a person chose its successor). Decisions in force come before retired and superseded ones.

**Which embedder answers `semantic: true`.** The same one `whypart status` uses: `embedding_provider` in the app repo's `.whypart/conflict.yml`, which `whypart init` sets to `local` (the bge model) whenever the embeddings extra is installed, else the `WHYPART_EMBEDDING_PROVIDER` environment variable, else the deterministic hash embedder. You do not need to put anything in the MCP config's `env`. The MCP server must run in an environment that has the extra (install `whypart[embeddings]`, since `whypart mcp` runs from it; see `whypart init`'s note).

If the configured embedder cannot start (extra missing, model download blocked), the call still answers on basic word matching and says so in `warnings`; an empty `warnings` means the configured embedder ran. Word matching is much weaker on paraphrases, so treat a warning as a reason to fix the install, not to trust the ranking. Decision vectors are cached in the gitignored `.whypart/cache/embeddings/`, so a decision is embedded once, not on every call; the first semantic call after a fresh clone is the slow one.

#### `decisions_for`

Call **before editing a file**: it returns the decisions that cover it.

| Argument | Type | Notes |
|---|---|---|
| `paths` | string[] | Repo-relative files about to change. A path outside the repo is refused |
| `line` | int? | Narrow to the code at this line |

**Output:** the decisions in force (compact, as above) each with `match` — `symbol`, `line`, `moved`, `file` or `lost` (the anchored code or symbol is no longer there) — and `out_of_force`, how many retired or superseded decisions also touch these files. No file contents are returned.

#### `record_decision`

Call **after** a meaningful choice is made (and before or with the PR).

| Argument | Required | Notes |
|---|---|---|
| `context` | yes | What problem was being decided |
| `choice` | yes | What was selected |
| `ai_tool` | yes | Free-form agent name, stored lowercase-hyphenated (`claude-code`, `cursor`, `copilot`, `grok`, `codex`, …); `claude` is an alias for `claude-code`; `none` for a human-made decision |
| `alternatives_rejected` | no | List of strings |
| `assumptions` | no | Free-text assumptions |
| `watchers` | no | Machine conditions, e.g. `postgres_version >= 15` (frontmatter) |
| `confidence` | no | e.g. `high` |
| `model` | yes unless `ai_tool` is `none` | Exact model id, e.g. `claude-sonnet-4-5` or `grok-4` |
| `effort` | no | The reasoning effort the agent ran at, as a short label such as `low`, `medium` or `high`. Anything else is left out with a warning |
| `oversight` | no | **Ignored.** A record written through MCP is always `pending`; a person gives the verdict with `whypart approve <id> [--as modified\|rejected]` or in the UI. Kept in the signature for one release so older rule files still work; passing it adds a warning |
| `proposed_by` | no, but warned if missing | `human` (the user stated or explicitly accepted the choice before it was made) \| `ai` (the agent chose or recommended it). Shown in the UI as **agreed** / **recommended**. Independent of `oversight`, which records whether a person reviewed the record afterwards |
| `approved_by` | no | **Ignored**, like `oversight`. The approver is the git `user.name` of the person who runs `approve` |
| `justifies` | no | Code loci, e.g. `["payments/retry.py::retry", "payments/retry.py:40-72"]` — needed for `why`; bare file paths are saved with a warning |
| `body` | no | Optional markdown body |
| `decision_id` | no | Stable id; auto-generated if omitted |
| `supersedes` | no | Id of the decision this one replaces, once a person approves this one |
| `narrows` | no | Ids of decisions that stay in force but that this one changes in part. Their hits gain `narrowed_by` |
| `review_by` | no | `YYYY-MM-DD` to check the decision still holds, for a reason that can end without a code change. Hits then carry `review_by` and `review_due`, and `owner` once a person sets one |

The result's `same_code`, when present, lists up to 8 decisions in force on the same `path::symbol` anchors, with `total`.

#### `link_decision`

Adds `narrows` or `supersedes` to a record that is still `pending`, after the user agrees.

| Argument | Required | Notes |
|---|---|---|
| `decision_id` | yes | The record to add the link to |
| `narrows` | no | Ids it changes in part |
| `supersedes` | no | The id it replaces |

**Output:** writes `.whypart/decisions/<id>.md` in the app repo. Commit it with the change. The
result also carries:

- `review`: `{"needed": bool, "level": "all"|"standard"|"minimal", "reasons": [{"kind", "detail"}]}`,
  whether to ask the user about this record now, at their review level
  ([user manual §4.3](user-manual.md#43-what-needs-your-review)).
- `unjudged_related`: how many related pairs involving the new record have no conflict verdict.
  `get_judging_task` accepts `decision_id` to fetch just those.

PII in the decision text is **rejected** by the linter (emails/phones/SSNs/keys in prose).

### 4. Suggested Cursor / agent rule

`whypart init` already writes this rule for you (see below); you only need the text to
adapt it for another agent:

```markdown
# whypart

Before editing a file, call MCP `decisions_for` with its path: it returns the decisions that
cover that code, so you change it knowing why it is the way it is. If one says `review_due`,
its review date has passed: tell the user, and ask whether it still holds before you rely on it.

When making a non-trivial architectural or behavioral choice:
1. Call MCP `query_decisions` with a short description (use `semantic: true` when available).
2. Prefer aligning with prior Decision records; if diverging, explain why in the new record
   and pass the old record's id as `supersedes` when the new one replaces it, or in `narrows`
   when the old one stands apart from an exception. A hit's `narrowed_by` says what changed.
3. After deciding, call `record_decision` with `ai_tool` set to the active tool (e.g.
   `claude-code`, `cursor`, `copilot`), `model` set to the exact model id, and `justifies`
   loci as `path::symbol` or `path:START-END`.
   Set `effort` to the reasoning effort you are running at, if you can tell (in Claude Code,
   `echo $CLAUDE_EFFORT`); leave it out rather than guess.
   Never pass `oversight` or `approved_by`: the record is saved `pending` and a person gives
   the verdict with `whypart approve` or in `whypart ui`.
   Set `proposed_by`: `human` only if the user stated or explicitly accepted the choice in
   chat before you acted, `ai` if you chose or recommended it. Never claim `human` to be safe.
4. If the `record_decision` result has `review.needed`, ask the user to review it before you
   finish: show its context, choice and rejected alternatives as written, say why from
   `review.reasons`, and give `whypart approve <id>` (`--as rejected` to refuse it). Do not run
   it, and do not change the review level (`whypart review-level`): both are the user's.
5. If `unjudged_related` is above 0, call `get_judging_task` with `decision_id` set to the new
   record, submit only the pairs that clash, and tell the user about each one.
6. Commit `.whypart/decisions/*.md` in the same PR as the code change.
7. Do not put secrets, customer PII, or source code dumps into decision bodies.
```

Where `init` puts it: Claude Code → `CLAUDE.md`, Cursor → `.cursor/rules/whypart.mdc`,
VS Code → `.github/copilot-instructions.md`, Codex and any other agent that reads it →
`AGENTS.md`. In a
shared file it is the block between `<!-- whypart:begin -->` and `<!-- whypart:end -->`.

### 5. Verify locally

```bash
# After the agent records a decision
ls your-app/.whypart/decisions/

# Which decision justifies a line, function, or file?
cd /absolute/path/to/your-app
whypart why payments/retry.py:55
```

---

## B. CLI — onboarding, `why`, and policy gate

### `whypart init`

Scaffold Decision record layout in an application repo (one-command onboarding):

```bash
cd /path/to/your-app
whypart init
```

Creates `.whypart/decisions/` (`.gitkeep`) and a `.whypart/policy.yml` stub when missing. Prints MCP config and a Cursor rule. **Idempotent** — never overwrites existing Decision records or an existing policy file.

### `whypart why`

```bash
whypart why path/to/file.py:42
whypart why path/to/file.py:42 --json
```

Human-readable output includes decision id, `choice`, and `oversight`. Clean message (exit 0) when nothing justifies the locus — `no decision justifies this line yet`.

### `whypart check`

Evaluates `.whypart/policy.yml` against a JSON change context (used by CI).

```bash
whypart check \
  --policy .whypart/policy.yml \
  --change /path/to/change-context.json \
  --json
```

Exit codes: `0` pass/warn, `1` fail, `2` usage/parse error.

### Import existing decisions

Bring your own model to extract decisions from docs already in the repo (`claude.md`, `docs/**`, etc.). Import **proposes** records only — nothing lands in the ledger until a human confirms.

**1. Configure the extractor** (non-secret settings only; API key stays in env):

```bash
whypart config \
  --provider anthropic \
  --model claude-sonnet-5 \
  --api-key-env ANTHROPIC_API_KEY
```

Optional connection check:

```bash
export ANTHROPIC_API_KEY=...   # never commit this
whypart config --test
```

**2. Run import** (offline demo with a recorded fixture — no live model in CI):

```bash
whypart import \
  --extracted-by anthropic/claude-sonnet-5 \
  --fixture /path/to/whypart/fixtures/golden/import/extractor_replay_conflict.json
```

With a configured provider (omit `--fixture`), import calls your endpoint and prints a **conflict-first** report, then a proposal summary. Staged files appear under `.whypart/proposed/`; review and confirm before they move to `.whypart/decisions/`.

**`.whypart/config.yml` shape** (committable — no secrets):

```yaml
extractor:
  provider: anthropic          # anthropic | openai_compatible | local | disabled
  model: claude-sonnet-5
  base_url: https://api.anthropic.com   # required for openai_compatible; local defaults to http://127.0.0.1:11434; https unless localhost
  api_key_env: ANTHROPIC_API_KEY        # env-var name only — value resolved at runtime
```

**Without a configured model: let your coding agent backfill.** Ask your agent to call the MCP tools `get_import_task` and `submit_candidates`. It reads the listed docs and commit messages itself and submits proposals, which a person still confirms. The agent only does this when you ask for a backfill.

What the PII/secret check covers here: a doc or commit message that matches is held back whole. A held doc is not listed, a held commit's text is never returned, and each is reported under `held` by path and rule name. Two limits remain:

- The check decides what the task offers, not what the agent can open. Your agent already reads files in your repo, and its provider sees what it reads; a held doc is still on disk. The agent is told not to open held paths, but whypart cannot enforce that.
- There is no consent prompt on this route, because whypart cannot see which model your agent uses. Consent applies to calls whypart makes itself (`import`, `catchup`, `judge`, `map`).

Example policy and PR contexts: `fixtures/sandbox/pr-workflows/` in this repo.  
Composite Action: `.github/actions/whypart-check/`.

---

## C. Policy file (application repo)

Create `.whypart/policy.yml` in the **app** repo. Example shape (see sandbox fixtures for a full sample):

```yaml
version: "1"
rules:
  - id: critical-path-needs-review
    when:
      paths: ["payments/**", "auth/**"]
      provenance: ai_assisted
    require:
      oversight: reviewed
    on_violation: fail
```

The same file decides which pending decisions a person is asked to review
([user manual §4.3](user-manual.md#43-what-needs-your-review)).

Keys under `when` are `provenance` (`ai_assisted`, `likely_ai`, `human` or `unknown`) and `paths`; keys under `require` are `oversight` (one of `reviewed`, `modified`, `merged_unreviewed`, `n/a`), `approver: codeowner` and `approver_not: author`. **Any other key is an error, not ignored**: `whypart check` exits `2` and names the rule, the key and the keys allowed there, so a condition you meant can never be silently dropped.

Wire CI to build a change-context JSON from the PR and invoke `whypart check` (or the composite action).

---

## E. Agent checklist (copy into a task)

- [ ] MCP server configured with `--repo-root` = application repo  
- [ ] Agent can list tools `record_decision` and `query_decisions`  
- [ ] Project rule instructs query-before / record-after  
- [ ] At least one Decision record committed under `.whypart/decisions/`  
- [ ] `justifies` paths match real files so `whypart why` works  
- [ ] (Optional) `.whypart/policy.yml` + CI check  

---

## F. Troubleshooting

| Symptom | Fix |
|---|---|
| MCP tools missing | Reload MCP; confirm `uv` on PATH; paths are absolute |
| `query_decisions` returns a `warnings` entry about word matching | The configured embedder could not start: install the embeddings extra into the environment `whypart mcp` runs in (`uv tool install --force "whypart[embeddings]"`), then reload MCP |
| Decisions written in wrong place | `--repo-root` must be the **app**, not whypart |
| `record_decision` returns PII error | Remove emails/phones/keys from context/body; use `approved_by` only for approver |

---

## G. What not to do

- Do not store source code or prompts in decision bodies.  
- Do not commit `.env` secrets.  
- Do not call live customer LLM endpoints from CI — use fixtures/stubs.  
- Do not treat the deterministic embedder as production semantic quality — install the embeddings extra (or plug a customer endpoint) and check that `query_decisions` returns no `warnings`.

---

*Integration guide for whypart. Keep in sync with `packages/mcp` tool signatures when they change.*
