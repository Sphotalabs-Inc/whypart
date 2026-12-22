# whypart

[![CI](https://github.com/Sphotalabs-Inc/whypart/actions/workflows/ci.yml/badge.svg)](https://github.com/Sphotalabs-Inc/whypart/actions/workflows/ci.yml) [![PyPI](https://img.shields.io/pypi/v/whypart?include_prereleases&label=PyPI)](https://pypi.org/project/whypart/)

**Never lose the *why* behind AI-written code.** `whypart` is the command-line
surface of [whypart](https://github.com/Sphotalabs-Inc/whypart): it captures the
decisions behind your codebase as reviewable records, tells you which decision justifies
a line, function, or file, and checks changes against a policy in CI.

Everything it manages lives in a `.whypart/` directory inside your own repo. There
is no database, no daemon, no account, and nothing runs in the background.

> **Alpha (`0.3.0a14`).** Expect rough edges. Found one? [Open an issue](https://github.com/Sphotalabs-Inc/whypart/issues/new/choose) with `whypart --version`,
> your OS and your coding agent.

## Watch the demo

[![Watch the whypart demo: init, review in the UI, why](https://raw.githubusercontent.com/Sphotalabs-Inc/whypart/main/docs/media/demo-poster.png)](https://github.com/user-attachments/assets/327e4579-b3b9-41db-8c6a-1b1fe03e3111)

[Watch the demo](https://github.com/user-attachments/assets/327e4579-b3b9-41db-8c6a-1b1fe03e3111) (init, review in the UI, why).

## The loop

```bash
cd /path/to/your-app
uvx whypart init                      # .whypart/, the MCP config and the agent rule
uvx whypart ui                        # approve what your agent recorded, on 127.0.0.1
uvx whypart why payments/retry.py:55  # which decision justifies this line?
```

`why` works on a file, a line, or a function:

```bash
uvx whypart why payments/retry.py             # the whole file
uvx whypart why payments/retry.py:55          # one line
uvx whypart why payments/retry.py::with_retry # one function
```

`init` writes the MCP config and the agent rule for Claude Code, Cursor, VS Code and Codex. Your agent
then records decisions as it works; each lands as `pending` until a person approves it in the UI
or with `whypart approve <id>`. To keep the command on your `PATH`:

```bash
uv tool install whypart
whypart --version
```

Do not `pip install whypart` into your app's virtual environment: its dependencies can upgrade or
overwrite your app's libraries, JWT libraries among them. `uvx`, `uv tool install` and
`pipx install` keep them apart.

To work on whypart itself, use a checkout of the
[monorepo](https://github.com/Sphotalabs-Inc/whypart) (see its [`docs/install.md`](https://github.com/Sphotalabs-Inc/whypart/blob/main/docs/install.md)).

## Backfill from the docs you already have

If you would rather propose decisions from existing docs than wait for your agent, `import`
reads them with a model you configure:

```bash
whypart config --provider anthropic \
    --model <id> --api-key-env ANTHROPIC_API_KEY
whypart import --root . \
    --extracted-by anthropic/<id>          # propose decisions from your docs
whypart ui                            # review, confirm, reject — on localhost
```

`import` proposes; it never writes to the ledger directly. A human confirms every record
that lands — that oversight step is the evidence the product exists to produce. To try the
loop with no model account at all, replay a fixture:
`whypart import --fixture candidates.json --extracted-by fixture`.

## Bring your own model

Extraction uses whichever provider you configure — Anthropic, any OpenAI-compatible
endpoint, or a local model. **The API key itself is never written to disk.** Config stores
only the *name* of the environment variable that holds it, so `.whypart/config.yml`
is structurally incapable of leaking a secret.

An Anthropic Console API key is billed separately from a Claude Pro/Max subscription.

## `whypart ui`

A localhost review app, stdlib-only, bound to `127.0.0.1`. It starts when you run the
command and stops when you press Ctrl-C — it is not a service. The UI ships inside this
package; only the `.whypart/` data lives in your repo.

It is a per-developer, per-repo tool. There is no hosted team layer yet: teams share
decisions through git.

## Console scripts

`whypart` is the console script; `whypart mcp` starts the MCP server.

## Extras

```bash
uv tool install "whypart[embeddings]"   # real embeddings for conflict detection
```

Without the extra, conflict detection uses a deterministic stub embedder — fine for tests
and demos, noisier on real prose.

---

Part of the whypart workspace: [`whypart-core`](https://pypi.org/project/whypart-core/)
(domain logic) · [`whypart-mcp`](https://pypi.org/project/whypart-mcp/) (editor-spawned MCP server).
