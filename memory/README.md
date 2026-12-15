# Memory

How agents and people keep project memory in this repo. `AGENTS.md` has the short version. This file has the formats and the upkeep rules.

## Layers

| Layer | Path | What goes in | Loaded |
|---|---|---|---|
| Index | `MEMORY.md` | One line per topic, plus the current focus | Every session (keep it short) |
| Topics | `memory/topics/<slug>.md` | One durable fact, convention, decision, gotcha or correction per file | When its index line is relevant |
| Logs | `memory/log/YYYY-MM-DD-<slug>.md` | Raw notes from one session | Only when distilling |
| Ledger | `memory/ledger.md` | Changes to instructions and skills, and whether they worked | When changing instructions |
| Decisions | `docs/decisions.md` | Open questions for the owner, and decisions made | When a task touches one |

## What belongs in memory

Ask: will the next session, starting cold, need this, and is it impossible to get from the code, the tests or `git log`?

Keep:
- conventions and invariants that aren't obvious from the code
- gotchas, meaning things that wasted time once (environment quirks, flaky checks, misleading names)
- decisions and their reasons, or a link to `docs/decisions.md`
- corrections from the user that will apply again
- pointers to external resources (dashboards, tickets, runbooks)

Leave out:
- progress status ("phase 3 done", "PR #42 merged", "deployed abc123"). Git, PRs and issues hold that, and it goes stale within days.
- anything the code already says
- secrets, tokens or keys (record where they are kept instead)
- personal details about people
- long narratives. A topic says what is true now, not how we got here.

## Topic format

```markdown
---
name: <slug, same as the file name>
description: <one line; agents use it to decide whether to open the file>
type: convention | gotcha | decision | feedback | reference | preference
status: active | superseded
updated: YYYY-MM-DD
evidence: <commit, PR, log file, or "user, YYYY-MM-DD">
---

<The fact, in a few sentences.>

**Why:** <the reason, or the incident that taught it>
**How to apply:** <when it matters and what to do>
**Applies when:** <the situations it covers, and any it doesn't; required for `feedback` topics>
```

Link related topics with `[[slug]]`.

A `feedback` topic must say when it applies. A correction given for one task tends to get applied everywhere afterwards, and the scope line is what stops that. `check_memory.py` reports a `feedback` topic without one.

## Log format

One file per session, so parallel sessions never write to the same file. Append only. About 30 lines at most.

```markdown
# YYYY-MM-DD: <task in a few words>
agent: <claude | codex | antigravity | person>

- Did: <what changed, with file or PR references>
- Learned: <anything worth a topic; mark it "-> topic?">
- Open: <what the next session should know or pick up>
```

## Corrections: checks before prose

A note can be skipped; a check can't. When a mistake could happen again, fix it at the highest level that works, and write prose only for what needs judgment:

1. **Structure:** one supported way to do the task, one owner for each piece of state, internals that can't be imported from outside, and no old way left to copy.
2. **Types**, so the wrong value can't be written.
3. **A lint rule or check script** whose error names the fix: the file, function or pattern to use instead. If the pattern is already common, fail only when a change adds more (a baseline or ratchet). An allowed exception sits on its line, with a marker and the reason.
4. **A test** of the behavior, one that fails when the behavior breaks.
5. **Prose:** a rule in `AGENTS.md` or a `feedback` topic, with when it applies.

Prove a new check fails on the mistake it is meant to stop. A check that changes code goes into the task's change, or is proposed as a follow-up if it falls outside the task. In `AGENTS.md`, each rule ends with what enforces it (`Enforced by: <check>`), or with `Not enforced` and why it needs judgment. Once a check enforces a rule, shorten the rule to its reason and the pointer.

## Writing rules

1. Write to the log during the work, not only at the end. Long sessions get compacted, and notes kept only in context are lost.
2. Before creating a topic, look for an existing one that covers it, and update that instead.
3. When a fact changes, edit the topic and bump `updated`. If it no longer holds, delete the file and its index line. Git keeps the history, so don't keep "superseded" notes in the text.
4. Use absolute dates ("2026-12-12"), never "yesterday" or "last week".
5. Repo memory is for the project. If your agent has its own private memory (Claude Code auto memory, Codex memories), keep preferences about the user there, and don't copy the same fact into both places.

## Distilling

Distill when `MEMORY.md` passes 150 lines, when about 10 logs have piled up since "Last distilled", or when the `learning-loop` skill asks for it. That skill and `project-init` come from project-initializer and are installed per machine, not in this repo; if they aren't installed, distill by hand with the steps below. One pass:

1. Read the logs written since "Last distilled", and the topics they touch. Don't read the rest.
2. For each "Learned" item, apply the test above: keep it as a new topic, merge it into an existing topic, or drop it.
3. Check each changed topic against its evidence (the commit, the code, the user's words). Fix or delete what is wrong.
4. Make small edits topic by topic. Never rewrite the whole memory in one pass: summaries of summaries lose the details that made the memory useful.
5. Delete logs that are fully distilled (git keeps them). Update "Last distilled" in `MEMORY.md`.
6. If the index is still over budget, merge related topics, or move rarely needed ones under a single "reference" line.

## Checking memory

`python3 .agents/check_memory.py` reports an index over budget, too many undistilled logs, topics with broken frontmatter or an unknown type, `feedback` topics without an "Applies when" line, index lines without topics, and stray files in `memory/`. Nothing runs it automatically unless the repo installed the Claude Code SessionStart hook (`init_project.py --hooks`). Run it after you change memory, and before opening a PR that touches `memory/` (`--strict` exits 1 on any problem).

