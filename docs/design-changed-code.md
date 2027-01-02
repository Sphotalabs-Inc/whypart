# Design: decisions that may be out of date

**Status:** `narrows`, the record-time matches and the review date are built. A decision also has
an `owner`, set by a person with the date.

## Problem

A decision can still read as valid after the code or the reason behind it has moved on. An
agent then follows it.

Missing files and symbols, moved or rewritten `path:START-END` ranges, broken `watchers`
conditions and conflicting pairs are already reported. A `path::symbol` anchor has no
fingerprint, so a rewritten function says nothing.

## Rejected: flag a decision when its code changed a lot

Measured on this repository's ledger: 118 decisions in force, 384 anchors compared between the
commit that added the record and `HEAD`.

| Lines of the anchored code removed or added | Decisions flagged |
|---|---|
| any | 47 |
| 25% or more | 16 |
| 50% or more | 10 |

Of the 16 at 25%, reading each change against the recorded choice:

- **1 was out of date.** It was a line range, already reported as lost, and a newer record
  already replaces it.
- **2 were partly out of date.** A later change widened what the function does.
- **13 still held.** Refactors, renames, added options, version bumps.

A warning that is wrong this often would be ignored. A higher threshold flags fewer but does not
tell a rewrite from a change of mind.

Limits of the measurement: one repository, about six weeks of history, and one reader's
judgement from the diffs. Decisions that were *not* flagged were not read, so how many it misses
is unknown. 30 symbol anchors could not be resolved and were left out.

## Measured: how often a new decision changes an older one

For each record, the earlier records that share a `path::symbol` anchor and were not already
replaced:

| Measure | Result |
|---|---|
| Records with at least one such match | 50 of 125 (29 had one, 13 had two, 8 had three or more, at most six) |
| Pairs | 87 |
| Pairs where the newer record replaces or narrows the older | 15 |
| Records that would lead to a question | 11 of 125 |
| Of the 15 pairs, already linked with `supersedes` | 4 |
| `supersedes` links in the ledger that share a symbol | 4 of 7 |

So eight older records read as fully current although a later one changed part of what they say.
Several later records say in their text that they narrow an older one, but there is no field for
that: `supersedes` takes the whole older record out of force.

### Can an agent pick the pairs?

A fresh agent was given the 87 pairs with both records' full `context` and `choice`, without the
existing links and with sentences naming the relationship removed. It flagged 15. These included
all 10 that a first manual pass had found, and 5 that the pass had missed because it read only the
start of each `choice`. On reading them, all 5 are real. It passed over both pairs the manual pass
had called borderline.

Limits: one repository and one run; the agent and the person checking it are not independent, as
both are AI models and the 5 extra pairs were checked after seeing its reasons; for 30 pairs
recorded in the same commit without timestamps, the order is a guess.

## Proposal

### Ask at the moment of change

When a decision is recorded, `record_decision` returns the decisions in force that share a
symbol with it. The agent reads them and asks the person only about those it thinks the new one
replaces or narrows. On this ledger about one match in six is real, so the person must not be
asked about every match.

- **Replaces:** `supersedes`, as now.
- **Narrows:** a new `narrows` field. The older record stays in force, and agent lookups show it
  together with the record that narrows it. Unlike `supersedes`, this shows while the newer record
  is still pending: it takes nothing out of force, and waiting would leave agents following the
  older record as if nothing had changed. A new `link_decision` tool adds either link to a
  pending record, since the matches are only known once the record is written.

Conflict judging does not cover this, because a decision that narrows another need not
contradict it.

### A review date

An optional `review_by` on a record, for decisions whose reason can expire without a code
change. Once it passes, `status` and the UI list the record, and agent lookups mark it so the
agent asks before relying on it. The date is set on purpose, so it cannot be noise.

## Not included

- Auto-retiring or auto-approving anything.
- Proving a decision was followed.
- Decisions that share no symbol: 3 of the 7 existing `supersedes` links would not have been
  found this way.

## Still open

Have a person label a sample of the pairs, as a check on the AI labels.
