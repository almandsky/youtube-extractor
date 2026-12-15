#!/usr/bin/env python3
"""Check the repo's agent memory against its budgets.

Prints nothing when everything is within budget, so it is safe to run from a
Claude Code SessionStart hook, a pre-commit hook or CI. Prints one line per
problem otherwise. Exit code is 0 unless --strict is given.

Checks:
  - MEMORY.md line count (budget 150)
  - logs written since "Last distilled:" in MEMORY.md (budget 10)
  - log files longer than 60 lines
  - topic files with missing or malformed frontmatter
  - index lines that point at missing topic files, and topics with no index line
  - stray files directly in memory/ (often written by an auto-logger hook)
  - TODO(init) markers left in AGENTS.md

Usage: .agents/check_memory.py [--strict] [--index-budget N] [--log-budget N]
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REQUIRED = ("name", "description", "type", "status", "updated")
TYPES = ("convention", "gotcha", "decision", "feedback", "reference", "preference")  # as memory/README.md lists them


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--strict", action="store_true", help="exit 1 when there are problems")
    ap.add_argument("--index-budget", type=int, default=150)
    ap.add_argument("--log-budget", type=int, default=10)
    args = ap.parse_args()
    problems: list[str] = []

    index = ROOT / "MEMORY.md"
    text = index.read_text(encoding="utf-8") if index.is_file() else ""
    if not text:
        problems.append("MEMORY.md is missing.")
    lines = len(text.splitlines())
    if lines > args.index_budget:
        problems.append(f"MEMORY.md has {lines} lines (budget {args.index_budget}). Distill before adding more: see memory/README.md.")

    m = re.search(r"Last distilled:\s*(\d{4}-\d{2}-\d{2})", text)
    last = m.group(1) if m else "0000-00-00"
    logs = sorted((ROOT / "memory" / "log").glob("*.md"))
    pending = [p for p in logs if p.name[:10] > last]
    if len(pending) > args.log_budget:
        problems.append(f"{len(pending)} logs written since the last distill ({last}); budget {args.log_budget}. Distill them.")
    for p in logs:
        n = p.read_text(encoding="utf-8", errors="replace").count("\n")
        if n > 60:
            problems.append(f"{p.relative_to(ROOT)} has {n} lines; logs should be short notes (about 30 lines).")

    mem = ROOT / "memory"
    if mem.is_dir():
        stray = [p.name for p in mem.glob("*.md") if p.name not in ("README.md", "ledger.md")]
        if stray:
            problems.append(f"memory/ has {len(stray)} files outside topics/ and log/ (e.g. {stray[0]}). If an auto-logger "
                            "wrote them (a Codex `notify` hook, a Stop hook), turn it off for this repo; distill anything useful into topics.")

    topics_dir = ROOT / "memory" / "topics"
    topics = {p.stem: p for p in topics_dir.glob("*.md")} if topics_dir.is_dir() else {}
    for slug, p in topics.items():
        t = p.read_text(encoding="utf-8", errors="replace")
        if not t.startswith("---"):
            problems.append(f"{p.relative_to(ROOT)} has no frontmatter.")
            continue
        fm = t.split("---", 2)[1] if t.count("---") >= 2 else ""
        missing = [k for k in REQUIRED if not re.search(rf"^{k}:\s*\S", fm, re.M)]
        if missing:
            problems.append(f"{p.relative_to(ROOT)} frontmatter lacks: {', '.join(missing)}.")
        kind = re.search(r"^type:\s*(\S+)", fm, re.M)
        if kind and kind.group(1) not in TYPES:
            problems.append(f"{p.relative_to(ROOT)} has type '{kind.group(1)}'; use one of {', '.join(TYPES)}.")
        if kind and kind.group(1) == "feedback" and not re.search(r"applies when:", t, re.I):
            problems.append(f"{p.relative_to(ROOT)} is a feedback topic without an \"**Applies when:**\" line. Add one that says "
                            "which situations the correction covers, so it isn't applied everywhere (memory/README.md, Topic format).")

    linked = set(re.findall(r"\]\(memory/topics/([A-Za-z0-9][\w.-]*)\.md\)", text))
    for slug in sorted(linked - set(topics)):
        problems.append(f"MEMORY.md links memory/topics/{slug}.md, which does not exist.")
    for slug in sorted(set(topics) - linked):
        problems.append(f"memory/topics/{slug}.md has no line in MEMORY.md.")

    agents = ROOT / "AGENTS.md"
    if agents.is_file() and "TODO(init)" in agents.read_text(encoding="utf-8"):
        problems.append("AGENTS.md still has TODO(init) sections to fill in.")

    for line in problems:
        print(f"memory check: {line}")
    return 1 if (problems and args.strict) else 0


if __name__ == "__main__":
    sys.exit(main())
