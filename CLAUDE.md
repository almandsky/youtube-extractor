@AGENTS.md

<!-- Claude Code reads AGENTS.md by itself and also reads this file. The import above keeps older versions
     working; Claude Code loads AGENTS.md only once either way (tested with 2.1.346). Add only Claude-specific notes below. -->

## Claude Code

- `.claude/skills/<name>` are symlinks into `.agents/skills/`. Edit the canonical copy and run `.agents/sync-skills.sh`.
- Your auto memory (`~/.claude/projects/.../memory/`) is private to this machine. Use it for preferences about the user. Project knowledge goes in `MEMORY.md` and `memory/`, which every agent and every person reads.
