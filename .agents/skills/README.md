# Project skills

A skill is a folder with a `SKILL.md` that an agent loads only when the task matches its description.
Put here any procedure that only some tasks need. It costs nothing until it is used, unlike text in `AGENTS.md`.

## Layout

```
.agents/skills/<name>/
  SKILL.md         required: frontmatter + instructions
  scripts/         optional: helpers the skill runs (keep them executable, and show how to call them)
  references/      optional: detail loaded only when the skill says so
  agents/openai.yaml   optional: Codex UI metadata
```

`SKILL.md` must start with:

```yaml
---
name: <name, same as the folder>
description: <what it does and when to use it, in words a user would say. Without this, the skill never triggers.>
---
```

## Which agent reads what

| Agent | Reads |
|---|---|
| Codex | `.agents/skills/` |
| Antigravity | `.agents/skills/` (also `.agent/skills/`) |
| Claude Code | `.claude/skills/` only, so each skill gets a symlink there |

After you add, rename or remove a skill, run `.agents/sync-skills.sh`. It creates the `.claude/skills/<name>` symlinks and removes broken ones.
On Windows without symlink rights, run it with `--copy`, and re-run it after each edit.

## When to write a skill

- You (or the user) repeated the same multi-step procedure in several sessions.
- A section of `AGENTS.md` applies only to some tasks.
- A procedure needs a script to be reliable.

Write it for an agent that reads it cold, mid-task: exact commands, real paths, how to tell it worked, and how to clean up.
