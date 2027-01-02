# whypart — User Manual

**Never lose the why behind a line, function, or file of AI-written code.** Your coding agent records each real
design choice as a small markdown file in your repo. You review it. Months later you point at
a line, a function or a file and ask why it is there.

This manual gets you from nothing to a working loop in about ten minutes. Deeper references:
[`install.md`](install.md) · [`product-guide.md`](product-guide.md) ·
[`integration.md`](integration.md).

---

## 1. What it does

- **Records decisions.** While coding, your agent writes down what was being decided, what it
  chose, what it rejected, and which code the choice explains.
- **Keeps them in git.** One markdown file per decision in `.whypart/decisions/`. No
  database, no server, no account. `cat` and `git log` work.
- **Waits for you.** A decision an agent records is `pending` until a person approves it. You are
  asked about the ones with a reason to look (§4.3).
- **Answers "why".** `whypart why path/to/file.py:42` returns the decision behind that line, and `why` also
  takes a function (`file.py::name`) or a whole file.
- **Flags contradictions.** Two decisions that answer the same question differently can be
  surfaced as a conflict (optional, §5.2).

Nothing runs in the background and nothing leaves your machine unless you configure a model
and allow it (§7).

**whypart records reasoning; it never touches your code.** Approving, retiring or
superseding a decision updates that decision's file and nothing else. It does not change, merge,
revert or block any source file. Think `git blame`, not `git revert` (§4.4 spells out each verdict).

---

## 2. Install (once per machine)

You need Python 3.12+, [uv](https://docs.astral.sh/uv/) and git. There is nothing to install
first: `uvx` fetches whypart from PyPI the first time you run it (§3). To keep it on your
`PATH` instead:

```bash
uv tool install whypart
```

**Do not install whypart, or uv, into your app's virtual environment.** Its dependencies can
upgrade or overwrite your app's libraries, JWT libraries among them. See
[`install.md`](install.md#keep-it-out-of-your-apps-environment).

This puts `whypart` on your `PATH`; the MCP server is `whypart mcp`. Check
with `whypart --version`. If the command is not found, run `uv tool update-shell` and open
a new terminal. Working on whypart itself, or installing from a checkout? See the
contributors section of [`install.md`](install.md). It runs on macOS, Linux and Windows.

---

## 3. Set up your repo

```bash
cd /path/to/your-app
uvx whypart init        # or just `whypart init` if you installed it
```

`init` creates `.whypart/` and, for each agent, writes the MCP config **and** the rule
that tells the agent to use it. There is nothing to paste:

| Agent | MCP config | Rule |
|---|---|---|
| Claude Code | `.mcp.json` | `CLAUDE.md` |
| Cursor | `.cursor/mcp.json` | `.cursor/rules/whypart.mdc` |
| VS Code (Copilot agent mode) | `.vscode/mcp.json` | `.github/copilot-instructions.md` |
| Codex | `.codex/config.toml` | `AGENTS.md` |
| Any agent that reads it | — | `AGENTS.md` |

The MCP configs hold a path specific to your machine, so they are git-ignored and never
overwritten if you already have one (`init` prints the entry to merge instead). The rule files
are meant to be committed. In a file you share (`CLAUDE.md`, `AGENTS.md`,
`copilot-instructions.md`) the rule sits between `<!-- whypart:begin -->` and
`<!-- whypart:end -->`; `init` replaces that block in place and never touches a line
outside it. Running `init` again changes nothing.

Codex reads `.codex/config.toml` only in a project you have trusted. Open the repo in Codex,
accept the trust prompt, and `codex mcp list` should show `whypart`. For `codex exec`, see
[integration.md](integration.md#2c-codex).

`--agents claude-code,cursor,vscode,codex` names the agents (default: the ones `init` finds in the repo or
on your `PATH`, or every one when it finds none; `--agents all` forces every one), and `--no-rules` writes
only the MCP configs. Codex is also found by its home folder (`~/.codex`), since its editor
extensions put no `codex` on your `PATH`. Windsurf keeps its config in your home directory and is
not written to; `init` prints where theirs goes.

Then **restart your agent** so it picks up the MCP server. Claude Code asks you to approve the
project server the first time.

### 3.1 Your first ten minutes

The quickest way to see the whole loop is to make one real decision and follow it through.

1. **Give your agent a small task that involves a real choice.** Naming whypart in the
   prompt makes the first run certain; the rule `init` wrote already asks the agent to record
   real choices on its own.

   ```text
   Add retry handling to the webhook sender in src/payments. Choose a backoff strategy and
   record the decision with whypart.
   ```

2. **See what it recorded.**

   ```bash
   whypart status      # one pending decision: either it needs your review, or it is unreviewed
   ```

3. **Review it.** Run `whypart ui`, open the **Review** tab and press **Review** on the
   decision. If there was no reason to ask you about it, it is in the closed **Unreviewed**
   group (§4.3). You see the whole record: the question, the choice, the alternatives it rejected,
   and the code it explains. Press **Approve reasoning** if you agree. This writes your name and
   the time into the decision file under `.whypart/decisions/`. Your code is not touched.
4. **Ask why.** Pick a line the agent wrote:

   ```bash
   whypart why src/payments/retry.ts:4
   ```

5. **Commit the decision file with the code it explains,** in the same pull request.

If `status` shows nothing, the agent did not record. Check that you restarted it and approved
the project server (§3), then ask it directly to record the decision it just made. An agent that
records nothing is worth reporting: that is the most useful thing to learn from a trial (§10).

---

## 4. The loop

### 4.1 Your agent records a decision

Work as usual. Before editing a file the agent calls `decisions_for` with its path, to see the
decisions that already cover it. When it chooses between real alternatives, it calls
`query_decisions` to see whether this was already decided (at most 10 compact hits, decisions
in force first; `limit` and `full` change that), then records the choice:

```
record_decision(
  context="How should failed payment webhook deliveries be retried?",
  choice="Exponential backoff with full jitter, capped at 30 seconds",
  alternatives_rejected=[
    "Fixed delay: synchronised retries hammer a recovering endpoint",
    "Linear backoff: too slow to back off under sustained failure"
  ],
  justifies=["src/payments/retry.ts:1-6"],
  ai_tool="claude-code",
  model="claude-sonnet-5",
  proposed_by="ai"
)
```

That writes `.whypart/decisions/dec_dhzm4x.md` (the id is generated):

```markdown
---
id: dec_dhzm4x
ai_tool: claude-code
model: claude-sonnet-5
oversight: pending
status: active
proposed_by: ai
justifies:
- src/payments/retry.ts:1-6
context: How should failed payment webhook deliveries be retried?
choice: Exponential backoff with full jitter, capped at 30 seconds
alternatives_rejected:
- 'Fixed delay: synchronised retries hammer a recovering endpoint'
- 'Linear backoff: too slow to back off under sustained failure'
---
```

Three fields are worth knowing:

| Field | Meaning |
|---|---|
| `justifies` | The code this decision explains: `path:START-END` or `path::function_name`. This is what `why` matches against. |
| `oversight` | `pending` until a person looks; then `reviewed`, `modified` or `rejected`. An agent cannot set it: a record written through MCP is always `pending`, whatever the agent passes. |
| `proposed_by` | `ai` if the agent chose it, `human` if you stated or accepted the choice before the agent acted. |

A record can also carry `effort`, the reasoning effort the agent says it ran at.

### 4.2 You review it

```bash
whypart status                          # lists what needs your review, and why
whypart approve dec_dhzm4x              # add --as modified or --as rejected if that is the honest verdict
```

Or run `whypart ui`, press **Review** on the decision and choose **Approve reasoning** in
the dialog, which shows the whole record first (§6). Commit the decision file in the same PR as the code it explains.

**Who you are.** Nothing asks for your name. An approval is recorded under the `user.name` git
has for this checkout, the same name your commit of the decision file carries, along with the
time. The browser cannot send a different name; with no `user.name` set the UI refuses and tells
you to run `git config user.name "Your Name"`. On the command line `--by <name>` overrides it.

### 4.3 What needs your review

Approving every record one by one turns into a chore, and then into a rubber stamp. So whypart
asks you only about pending decisions where it can say why:

| Reason shown | When |
|---|---|
| `replaces dec_…` | It replaces a decision that is still in force |
| `narrows dec_…` | It changes part of a decision that stays in force (§8) |
| `touches <path> (your rule <id>)` | Code it explains matches one of your team's rules (below) |
| `touches <path> (sensitive path)` | A file it explains has one of these in its path: `auth`, `login`, `password`, `secret`, `credential`, `token`, `crypt`, `consent`, `privacy`, `security`, `permission`, `payment`, `billing`, `migration`; or it is under `.github/workflows/` |
| `conflicts with dec_…` | It was judged to clash with another decision (§5.2) |
| `built on by <path>` | Later code uses the function or class it explains |
| `the team's policy file cannot be read` | Every pending decision is asked about until the file is fixed |

Everything else is **unreviewed**. It is still `pending`, your agent is still given it, labelled
pending, and you can review it whenever you like. "Unreviewed" is not a verdict and nothing is
written to the file. The price of the shorter list is that a risky decision with none of these
reasons is not put in front of you.

```text
note: 2 decision(s) need your review (level: standard); 5 more are unreviewed
  dec_abc123  replaces dec_def456
  dec_ghi789  touches src/auth/session.py (sensitive path)
```

**Built on** works for Python, TypeScript and JavaScript, and only for a decision anchored to a
function or class (`path::name`, not a line range or a method). The use must come in a later
commit on your default branch, or in a commit on your current branch, from a file that imports
that name; tests do not count. It is approximate and errs toward staying quiet, so do not rely on
it to catch everything.

**Your review level** sets how much you are asked:

| Level | You are asked about |
|---|---|
| `all` | Every pending decision |
| `standard` (default) | Every pending decision with one of the reasons above |
| `minimal` | Only replacements, narrowings, conflicts, your team's rules and an unreadable policy file. A sensitive change that no team rule names is not asked about, and neither is one that was built on |

```bash
whypart review-level            # show your level
whypart review-level minimal    # change it
```

The **Review** tab has the same choice. The level is yours alone, for this checkout: it is kept in
`.whypart/review.local.yml`, which git ignores. It changes who is asked and nothing else: not the
records, and not `whypart check`. If the file cannot be understood, you are asked about
everything and told so.

**Adding a team rule.** To have your own paths asked about, at every level and for everyone, add a
rule that requires `oversight` to `.whypart/policy.yml` and commit it:

```yaml
rules:
  - id: reports-need-review
    when:
      paths: ["src/reports/**"]
    require:
      oversight: reviewed
```

If the file already has a `rules:` list, add the item to it. A rule with no `paths` asks about
every decision, but only when it has `on_violation: fail`. A `provenance` condition does not
narrow who is asked. `whypart check` reads the same file: a rule like the one above
warns there without failing the check.

### 4.4 What your verdicts do, and when a decision stops applying

Every verdict is about the *reasoning*, not the code. This is what each one writes, and what it
leaves alone:

| You do this | The decision file gets | Your source code |
|---|---|---|
| **Approve** (`whypart approve`, or **Approve reasoning** in the UI) | `oversight: reviewed`, your name and the time. `--as modified` or `--as rejected` records the other honest verdicts. | Unchanged |
| **Retire** (`whypart retire`, or **No longer applies** in the UI) | `status: retired`, who, when and your reason | Unchanged |
| **Supersede** (agent records a replacement, or `whypart supersede`) | `status: superseded`, pointing at the decision that stands | Unchanged |

**Why bother, if nothing changes in the code?** Because the record is what `why` reads, and what
the next person or agent trusts. Until you approve, a decision is the agent's claim and is
labelled pending; once you approve, `why` shows who vouched for it and when. When code is removed
or a choice is reversed, retiring or superseding the decision stops anyone following reasoning
that no longer holds: the decision stays as history, but drops out of conflicts, coverage and
the waiting list, and `why` labels it.

**What retiring leaves behind.** Before you confirm **No longer applies**, the dialog lists the
places the decision explained that would have no other decision in force behind them, and the
places other decisions still explain. `whypart retire` prints the same list afterwards:

```text
dec_dhzm4x: retired by sam (The cache layer was removed)
Your code was not changed. These places now have no decision in force explaining them:
  src/payments/retry.ts:1-6
```

Use that list as your to-do: record a replacement decision, or leave the code as it is. A place
whose file no longer exists is not listed; there is nothing left to explain.

**If retiring a decision means the code should change too,** change the code yourself (or ask
your agent to) and commit both together. whypart will not do it for you, by design: it is
the record of why, so it can still tell you why after the code has moved on.

An approved decision is not approved forever. Two ways take one out of force, and both keep the
record and its original approval as history:

```bash
whypart retire dec_dhzm4x --reason "The cache layer was removed"   # nothing replaces it
```

- **Retire** (the command above, or **No longer applies** on the card in the UI): status becomes `retired`,
  with who, when and the reason you must give.
- **Supersede**: have the agent record the replacement with `supersedes: dec_dhzm4x`. The old
  record becomes `superseded` and points at its successor once a person approves the new one.
  Until then both are in force: the new record shows which one it would replace.
- **Conflicts reach your agent**: once a pair is judged to clash, `decisions_for` and
  `query_decisions` mark both sides with `conflicts_with`, and the agent rule tells the agent to ask
  you which to follow. Telling the agent your answer records nothing: it gives you the command, and
  you run it. `whypart dismiss` removes the mark for a pair that does not really clash;
  `whypart supersede` retires the one that lost.
- **Choose between two that clash**: when both decisions already exist, run
  `whypart supersede dec_dhzm4x --successor dec_9k2m1p --reason "Covers both cases"`, or
  click **Keep** on the one that stands in the conflict on the Conflicts tab. The other becomes
  `superseded` with who chose, when and the reason; the one that stands is not changed.

When a new decision changes only part of an older one, for example by adding an exception, the
agent records it with `narrows`. The older decision stays in force, and agents, `why` and the UI
show it together with the decision that narrows it. This applies as soon as the new record is
written, before approval, because it takes nothing out of force; rejecting or retiring the new
record removes it.

When a decision is recorded, the agent is also given the other decisions on the same functions
and classes. It asks you about any the new one replaces or narrows, and links them if you agree.

Retired and superseded decisions stay visible, labelled, and drop out of conflicts, coverage and
the waiting list.

**Review date.** Some reasons end without any code changing: a trial, a deadline, a temporary
limit. Give such a decision a date and an owner:

```bash
whypart review-by dec_dhzm4x 2027-03-01                # you are the owner
whypart review-by dec_dhzm4x 2027-03-01 --owner sam    # someone else is
whypart review-by dec_dhzm4x none                      # remove both
```

Once the date has passed, `whypart status` and the Review tab list the decision, and your agent
is told to ask whether it still holds before relying on it. Nothing is retired or hidden, and no
one is notified: you see it the next time you look. Your agent can propose a date when it records
a decision, but only this command sets an owner. The date says when to look, not whether the
decision is still true.

### 4.5 Ask why

`why` works on a file, a line, or a function:

```bash
whypart why src/payments/retry.ts             # the whole file
whypart why src/payments/retry.ts:4           # one line
whypart why src/payments/retry.ts::withRetry  # one function
```

```text
dec_dhzm4x
  choice: Exponential backoff with full jitter, capped at 30 seconds
  oversight: reviewed
```

Add `--json` for scripting. If nothing explains the line yet, `why` says so and exits `0`, so
it is safe to run speculatively.

**Anchors survive edits.** When a decision is recorded, whypart stores a short hash of the
lines it pointed at (never the code itself). Insert 20 lines above them and `why` on the new
line still finds the decision, labelled *anchor moved*. If the code was rewritten, or two
identical copies exist, the decision still matches the file and is labelled *anchor lost*.
A `path::name` anchor whose name the file no longer declares is labelled *anchor lost* too.
`whypart status` and the UI list moved and lost anchors, and line ranges that run past the end
of their file, beside orphaned ones. Reading
never rewrites a decision file. Symbols (`path::name`) work for Python, TypeScript and
JavaScript; other languages use fingerprinted line ranges.

---

## 5. Optional extras

Each of these is independent. Skip them on a first try.

### 5.1 Backfill decisions from docs you already have

Most repos have decisions buried in `CLAUDE.md`, `.cursorrules`, `.cursor/rules/*.mdc` or
`docs/*.md`. `import` reads them with a model you choose and stages **proposals**; nothing
reaches the ledger until you confirm.

```bash
whypart config --provider anthropic --model claude-sonnet-5 --api-key-env ANTHROPIC_API_KEY
whypart import --extracted-by anthropic/claude-sonnet-5
whypart status
whypart confirm --all --confirmed-by sam
```

Only the *name* of the environment variable is stored, never the key. A local model (Ollama or
similar) works too and keeps everything on your machine:

```bash
whypart config --provider local --model llama3.1
```

Without `--base-url`, `local` calls Ollama's default address, `http://127.0.0.1:11434`, and asks
for no consent. For a model on another port or host, pass `--base-url`; one that is not on this
machine needs `https` and your consent. `openai_compatible` always needs `--base-url`.

Later, `whypart catchup` imports
only what changed since the last run (`--dry-run` shows the delta without calling a model).

### 5.2 Check for contradictions

Similar wording is not a contradiction, so this takes two steps:

1. **Related.** Each decision is compared with its nearest neighbours by context. `status` and
   the UI list these pairs as *related, not judged yet*.
2. **Judged.** A model decides whether each related pair answers the same question with
   answers that cannot both hold. Only those are called **conflicts**.

```bash
whypart judge --dry-run     # how many pairs would be judged; no model call
whypart judge               # verdicts land in .whypart/verdicts.yml
```

No model configured? Ask your coding agent to call the MCP tool `get_judging_task` and answer
with `submit_verdicts`; the result lands in the same file. Commit `verdicts.yml` so teammates
and CI reuse it.

If a flagged pair is a false alarm, dismiss it once for the whole team:

```bash
whypart dismiss dec_abc123 dec_def456 --reason "different subsystems, coincidental wording"
```

Editing either decision re-opens the pair, so a dismissal cannot hide a contradiction that
appears later. To fail a pull request on a judged conflict, add
`whypart check --decisions --base origin/main` to CI.

### 5.3 Map decisions to modules

```bash
whypart map --scan          # no model, nothing sent
```

This proposes a module map from the structure of your repo into `.whypart/modules.yml`. Once you
confirm modules, the UI shows which decisions cover each module and which modules have none.

**What the map is for.** `why` starts from a line and finds its decision. The map answers the
opposite question: *which parts of my app have recorded reasoning, and which have none?*

- Each **tile** is a module, a part of your code. Its **bar** shows how many of its files a
  decision explains.
- **Open a tile** to see the decisions behind that module. A decision that touches several
  modules is listed in each tile, and counted once in the total.
- A tile with an empty bar is code nobody has explained yet: a good place to look before a
  refactor, or to check that an agent's new work was recorded.
- **Edit map** moves files between modules and places decisions. It edits
  `.whypart/modules.yml` only, never your code.
Your agent can build a better map with the MCP tools `get_mapping_task` and
`submit_module_map`.

### 5.4 Fix the map when the first guess is wrong

`map --scan` reads folders, file names and git history, so it guesses. It may give one feature
two modules because it lives in two folders, or leave a file in the wrong one. Nothing counts
until you confirm it, and you can change anything. In the UI, open **Map**, then **Edit map**:

1. **Confirm or reject proposals.** The **Inbox** lists each proposed module, most trusted first.
   **Confirm** accepts it. **Reject** drops it, and it stays dropped when the map is rebuilt.
   **Skip for now** leaves it for later.
2. **Merge two modules that are really one.** Open the one to fold away (say `billing`), choose
   **Merge into…**, type the module that stays (`payments`) and press **Merge**. Its files and
   decisions move with it.
3. **Rename** a module from the same screen.
4. **Move files.** Open the module they are in, tick the files, type the module to move them to
   and press **Move**. Before you do, it tells you how many files move and which decisions change
   module. **New module from selection** starts a module from the ticked files.
5. Every change shows an **Undo** link until you do something else.

All of this edits `.whypart/modules.yml` and nothing else: your code is never touched.
Files you place by hand stay where you put them when you run `map --scan` again. Commit
`modules.yml` so your team shares one map.

The same from a terminal:

```bash
whypart modules                                  # confirmed, proposed, buckets
whypart modules confirm api payments reports     # accept proposals
whypart modules merge payments billing           # keep payments, fold billing into it
whypart modules label src/api/webhookRoutes.ts payments   # move a file
whypart modules rename payments "Payments and billing"
whypart modules reject reports --reason "not a feature"
whypart modules place dec_abc123 payments        # file a decision whose code anchor is gone
```

---

## 6. The review UI

```bash
whypart ui      # serves on 127.0.0.1 until you press Ctrl+C
```

| Tab | Shows | Fills in when |
|---|---|---|
| **Overview** | How many decisions are judged and pending, whose idea each was, coverage by module, and a box to ask why about a file or line | Any time |
| **Review** | A getting-started checklist, your review level, the proposals and decisions waiting on you with the reason for each, and a closed **Unreviewed** group (§4.3) | Your agent records a decision, or you `import` |
| **Conflicts** | Pairs of decisions that may disagree, and your verdicts on them | Related decisions exist (§5.2) |
| **Ask** | Search for a decision, or browse them by folder; the place to choose **No longer applies** | Any time |
| **Map** | Your modules and the decisions that cover them. **Edit map** switches this tab to a workbench: confirm, merge and rename modules, move files, place decisions (§5.4) | A map exists (§5.3) |
| **Settings** | The model for `import` and `judge`, and what may be sent to it | Any time; the default is no model |

An empty tab means nothing has been recorded yet, not that something is broken.

The page checks every few seconds whether your agent, git or the command line changed the
ledger, and redraws when it did. It waits while a dialog is open, you are typing, or you are
editing the map. **↻ Refresh** forces a redraw.

---

## 7. What leaves your machine

By default, nothing: no model is configured, and capture, review and `why` need none. A local
model never leaves your machine. A model elsewhere gets nothing until you allow each kind of
data, per repo:

| Kind | Sent by | What it is |
|---|---|---|
| `decision_text` | `judge` | The context and choice of your decisions |
| `paths` | `map` | File and route paths, your module hints, and module names and descriptions; never file contents |
| `repo_text` | `import`, `catchup` | Your docs, and your commit messages with their bodies; never diffs or authors |
| `api_key` | every call and `config --test`, when `api_key_env` is set | The secret in the named environment variable, sent as an auth header |

The key is allowed for one address and one variable name together. `.whypart/config.yml` is
committed, so a repo you cloned can name any variable and any host; whypart shows both and asks
before it sends the key, including for **Test connection**. A model on this machine needs no
consent, so no key is ever sent to `127.0.0.1:11434`, the default `local` address: a local server
that needs a key must listen on another port. Calls to this machine skip `HTTP_PROXY`.

The first time a command needs a kind you have not allowed, it shows what it would send and
asks. In CI it refuses instead. Manage this with `whypart consent` or in **Settings**. The
choice is stored in your user config, not in the repo. `whypart consent --preview repo_text`
prints how many docs and commit messages would go, which are held back, and one message exactly
as it is sent.

A choice is tied to the address it was given for: its scheme, host and port. Pointing the repo at
another provider, or the same host on another port, asks again. (Choices recorded by earlier
versions named only a host and are asked for once more.) A base URL must use `https` unless the
model is on this machine (`localhost`, `127.0.0.1`, `::1`), must not carry a user name, password
or query string, and a provider that answers with a redirect is refused rather than followed, so
your API key only ever goes to the address you configured.

Embeddings are always computed on your machine; decision text is never sent anywhere to embed it.

**Local counts (optional).** With `metrics: true` in `.whypart/config.yml`, whypart appends counts
to `.whypart/metrics.jsonl` on your machine and never sends them. Among them: each record flagged
for review, with its id, the reason and your level, and each verdict, with its id, the verdict and
your level. No decision text or file paths.

**What is and is not checked.** Decision text is free text that people and agents write, and
`repo_text` is your docs and commit messages as they are. whypart checks both for common
patterns only (email addresses, phone numbers, US SSNs, card-like numbers, private-key headers
and a few API key shapes such as `sk-`, `AKIA` and `ghp_`). A decision record that matches is
refused. A doc or commit message that matches is held back whole before anything goes to a model
elsewhere: `import` and `catchup` list it by path and pattern, never the match, and `catchup`
leaves its watermark where it was so the next run reads it again once you fix it. That catches
accidents, not everything: a secret or personal detail in another shape passes. Keep such details
out of decision text and out of the docs you import, and treat what you allow in the table above
as including whatever those fields contain. A doc that is a symlink to a file outside the repo is
never read.

If your coding agent does the judging or mapping over MCP, whypart itself sends nothing;
the agent sees only what it can already see in your repo.

---

## 8. Commands you will use

| Command | Does |
|---|---|
| `whypart init` | Set up `.whypart/` and the MCP config in a repo (`--dry-run` to preview) |
| `whypart ui` | Review in the browser |
| `whypart status` | What needs your review, and what is stale, related or in conflict |
| `whypart review-level [all\|standard\|minimal]` | Show or change how much you are asked to review (§4.3) |
| `whypart approve <id>` | Give a pending decision a verdict, as your git identity |
| `whypart retire <id> --reason <why>` | Take a decision that no longer applies out of force |
| `whypart review-by <id> <date\|none> [--owner <who>]` | Set when to check a decision still holds (§4.4) |
| `whypart supersede <id> --successor <id> --reason <why>` | Settle two decisions that clash: the first is kept as history and points at the one that stands |
| `whypart why <path[:line\|::function]>` | Which decision explains this line, function, or file |
| `whypart import` / `catchup` | Propose decisions from docs and commits |
| `whypart confirm` / `reject` | Accept or drop a proposal |
| `whypart judge` / `dismiss` | Judge related pairs; mark a false alarm |
| `whypart map --scan` | Propose the module map without a model |
| `whypart modules` | Confirm, rename, merge or reject modules and move files between them (§5.4) |
| `whypart consent` | Show or change what may be sent to a model |

`whypart <command> --help` lists every flag. The policy gate (`check --policy`), the
HTML snapshot and the rest are in [`product-guide.md`](product-guide.md).

---

## 9. Use cases

### 9.1 "Why is this here?" before you change it

You are about to simplify `withRetry`. Ask first:

```bash
whypart why src/payments/retry.ts::withRetry
```

You get the choice, the alternatives that were rejected and why, and who approved it. If the
reason still holds, you have saved yourself from re-trying a rejected idea. If it no longer
holds, you know exactly what changed.

### 9.2 Reviewing an agent's pull request

The agent's pull request carries decision files next to the code. As reviewer you read the
reasoning before the diff:

```bash
whypart status        # what needs your review, and why
whypart ui            # Review tab: read each record, then Approve reasoning
```

Your approval is written into the decision file, so it ships with the code in the same PR.

### 9.3 Keeping an agent from re-deciding settled questions

Before it chooses, the agent asks `query_decisions` whether the question was already decided,
and `decisions_for` for the file it is about to edit (§4.1). If a decision covers it, the agent
follows it, or records a new decision that supersedes the old one with a reason. Either way the
change of mind is on the record instead of silently drifting.

### 9.4 A feature is removed

The code is gone, but its decisions are still in the ledger. `status` and the UI list them as
orphaned. Close them out with the reason:

```bash
whypart status
whypart retire dec_dhzm4x --reason "The cache layer was removed"
```

The record stays as history, so `why` can still explain what the old code was for.

### 9.5 Two decisions disagree

Run the judge (it needs a configured model, or your coding agent over MCP, §5.2), then settle
each conflict it finds:

```bash
whypart judge
whypart supersede dec_dhzm4x --successor dec_9k2m1p --reason "Covers both cases"
```

Or press **Keep** on the one that stands, in the Conflicts tab. To fail a pull request on a
judged conflict, add `whypart check --decisions --base origin/main` to CI (§5.2).

### 9.6 Finding the parts of your app nobody has explained

```bash
whypart map --scan
whypart ui            # Map tab: tiles with an empty bar have no recorded reasoning
```

Use it before a refactor, or after an agent session, to see where reasoning is thin (§5.3).

If the tiles look wrong, fix the map first (§9.8).

### 9.7 Backfilling a repo that already has history

Your decisions may already be written down in `CLAUDE.md`, `docs/` or commit messages. Stage
them as proposals and confirm what is right (§5.1). Nothing reaches the ledger until you do.

### 9.8 The first map is not quite right

The scan proposed `payments` and `billing` as two modules, but they are one feature, and a
webhook route under `api/` really belongs with payments. Confirm what is right, then fix the rest:

```bash
whypart map --scan
whypart modules confirm api payments reports
whypart modules merge payments billing
whypart modules label src/api/webhookRoutes.ts payments
whypart ui            # Map: the tiles now show where the reasoning actually is
```

The same steps are in **Map → Edit map** (§5.4). Your code is not touched: only
`.whypart/modules.yml` changes, so commit it and your team shares the corrected map.

---

## 10. If you are trying this for someone

For your own trial:

The most useful test is on your own repo, during real work:

1. Do §2 and §3 (the first ten minutes in §3.1 are the fastest start), then work with your agent for a session or two.
2. Review what it recorded (§4.2).
3. A few days later, run `why` on a line, function or file the agent wrote.

What the author most wants to know:

- Did the agent record decisions without being reminded? Were they real decisions or noise?
- Was reviewing them a chore?
- Did `why` point at the right decision? Did you reach for it again unprompted?
- Where did you get stuck, and what would make you stop using it?
