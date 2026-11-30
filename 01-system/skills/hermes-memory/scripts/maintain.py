#!/usr/bin/env python3
"""
hermes maintain — the weekly self-review.

Hermes keeps memory healthy by never letting it grow without bound:

  1. prune    low-confidence entries that are old (nothing high-confidence is
              ever dropped automatically)
  2. archive  journal files older than the retention window
  3. curate   agent-made skills unused for 60+ days (archived, recoverable)
  4. digest   rebuild memory/DIGEST.md
  5. report   write .state/last-maintenance.md and print a short summary

Usage:
  maintain.py [--days 30] [--journal-days 90] [--skill-days 60] [--dry]
"""

from __future__ import annotations

import argparse
import gzip
import shutil
import subprocess
import sys
import time
from datetime import date, datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
MEM = ROOT / "memory"
ARCHIVE = MEM / "archive"
STATE = MEM / ".state"
JOURNAL = MEM / "journal"


def run(script: str, args: list[str], dry: bool = False) -> str:
    if dry:
        return f"[dry] {script} {' '.join(args)}"
    try:
        r = subprocess.run([sys.executable, str(HERE / script), *args],
                           capture_output=True, text=True, timeout=120)
        return (r.stdout + r.stderr).strip() or "(no output)"
    except Exception as e:
        return f"error running {script}: {e}"


def budget() -> str:
    return run("facts.py", ["budget"])


def archive_journal(days: int, dry: bool) -> str:
    if not JOURNAL.exists():
        return "journal: empty"
    cutoff = time.time() - days * 86400
    ARCHIVE.mkdir(parents=True, exist_ok=True)
    moved = 0
    for path in sorted(JOURNAL.glob("*.md")):
        if path.stat().st_mtime >= cutoff:
            continue
        year = datetime.fromtimestamp(path.stat().st_mtime).strftime("%Y")
        dest = ARCHIVE / f"journal-{year}.md.gz"
        if dry:
            moved += 1
            continue
        with open(path, "rb") as src, gzip.open(dest, "ab") as dst:
            dst.write(f"\n\n## archived {date.today().isoformat()} · {path.name}\n".encode())
            shutil.copyfileobj(src, dst)
        path.unlink()
        moved += 1
    return f"journal: archived {moved} file(s) older than {days} days"


def promote_lessons(dry: bool) -> str:
    """Lessons repeated 3+ times are promoted to the capped fact file."""
    sys.path.insert(0, str(HERE))
    try:
        import facts
        import memory
    except Exception as e:
        return f"promote: skipped ({e})"
    path = MEM / "lessons.md"
    try:
        entries = memory.parse_file(path)
    except Exception:
        return "promote: no lessons"
    promoted = 0
    for e in entries:
        if e.seen >= 3 and e.conf == "high" and not dry:
            res = facts.add("memory", e.text)
            if res.get("ok") and not res.get("note"):
                promoted += 1
    return f"lessons: {promoted} repeated lesson(s) promoted to MEMORY.md"


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="maintain.py")
    p.add_argument("--days", type=int, default=30, help="prune low-confidence entries older than N days")
    p.add_argument("--journal-days", type=int, default=90)
    p.add_argument("--skill-days", type=int, default=60)
    p.add_argument("--dry", action="store_true")
    a = p.parse_args(argv)

    lines = [f"# maintenance · {date.today().isoformat()}"]
    lines.append("## budget before\n" + budget())
    lines.append("## prune\n" + run("memory.py", ["prune", "--days", str(a.days)], a.dry))
    lines.append("## journal\n" + archive_journal(a.journal_days, a.dry))
    lines.append("## skills\n" + run("skills.py", ["curate", "--days", str(a.skill_days)], a.dry))
    lines.append("## promote\n" + promote_lessons(a.dry))
    lines.append("## digest\n" + run("memory.py", ["recall", "--write", "--brief"], a.dry))
    lines.append("## budget after\n" + budget())

    report = "\n\n".join(lines)
    if not a.dry:
        STATE.mkdir(parents=True, exist_ok=True)
        (STATE / "last-maintenance.md").write_text(report + "\n", encoding="utf-8")

    print(report)
    return 0


if __name__ == "__main__":
    sys.exit(main())
