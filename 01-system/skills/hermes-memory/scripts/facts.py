#!/usr/bin/env python3
"""
hermes facts — the two small prompt-stable memory files, Hermes style.

Plane 1 of the memory system: a tiny, hand-curated cache that is injected into
every turn. Everything large belongs somewhere else (transcript DB, skills,
journal archive).

  memory/USER.md    cap 1,375 chars  -> who the user is, how they want answers
  memory/MEMORY.md  cap 2,200 chars  -> durable environment/project facts

Rules copied from Hermes:
  * entries are separated by a line containing only §
  * when a write would exceed the cap, the write FAILS and returns the current
    entries so the agent consolidates itself (no silent data loss)
  * writes are atomic (temp file + rename) and keep a .bak of the previous file

Usage:
  facts.py list   [--target user|memory]
  facts.py budget
  facts.py add    --target user|memory --text "..." [--force]
  facts.py replace --target user|memory --old "unique substring" --text "..."
  facts.py remove --target user|memory --old "unique substring"
  facts.py render [--target user|memory]   # text ready for a system prompt
"""

from __future__ import annotations

import argparse
import os
import sys
import tempfile
from pathlib import Path

MEM_DIR = Path(__file__).resolve().parent.parent / "memory"
CAPS = {"user": 1375, "memory": 2200}
FILES = {"user": MEM_DIR / "USER.md", "memory": MEM_DIR / "MEMORY.md"}
TITLES = {"user": "USER PROFILE", "memory": "MEMORY (personal notes)"}
SEP = "§"


# ------------------------------------------------------------------ storage

def load(target: str) -> list[str]:
    path = FILES[target]
    if not path.exists():
        return []
    raw = path.read_text(encoding="utf-8", errors="replace")
    entries = []
    for block in raw.split(SEP):
        text = " ".join(line.strip() for line in block.splitlines() if line.strip())
        if text:
            entries.append(text)
    return entries


def used(entries: list[str]) -> int:
    return len(f"\n{SEP}\n".join(entries))


def save(target: str, entries: list[str]) -> None:
    path = FILES[target]
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        Path(str(path) + ".bak").write_text(path.read_text(encoding="utf-8", errors="replace"), encoding="utf-8")
    body = f"\n{SEP}\n".join(entries) + "\n"
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), prefix=".facts-", text=True)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(body)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def result(target: str, entries: list[str], extra: dict | None = None) -> dict:
    n = used(entries)
    out = {"target": target, "usage": f"{n}/{CAPS[target]} chars ({round(100 * n / CAPS[target])}%)",
           "ok": True, "entries": entries}
    if extra:
        out.update(extra)
    return out


def overflow(target: str, entries: list[str], candidate: str) -> dict:
    n = used(entries)
    return {
        "ok": False,
        "target": target,
        "error": (f"{TITLES[target]} at {n}/{CAPS[target]} chars. This entry ({len(candidate)} chars) "
                  f"would exceed the limit. Consolidate now: merge or remove entries so the total fits, "
                  f"then add this again."),
        "usage": f"{n}/{CAPS[target]}",
        "current_entries": entries,
    }


# ------------------------------------------------------------------ actions

def add(target: str, text: str, force: bool = False) -> dict:
    text = " ".join(text.split()).strip()
    if not text:
        return {"ok": False, "error": "empty text"}
    entries = load(target)
    if any(text.lower() in e.lower() for e in entries):
        return result(target, entries, {"ok": True, "note": "already present"})
    if not force and used(entries) + len(text) + len(SEP) + 2 > CAPS[target]:
        return overflow(target, entries, text)
    entries.append(text)
    save(target, entries)
    return result(target, entries)


def replace(target: str, old: str, text: str) -> dict:
    entries = load(target)
    hits = [i for i, e in enumerate(entries) if old.lower() in e.lower()]
    if len(hits) != 1:
        return {"ok": False, "target": target, "error": f"'{old}' matched {len(hits)} entries; need exactly 1",
                "current_entries": entries}
    i = hits[0]
    new = entries[:i] + [" ".join(text.split()).strip()] + entries[i + 1:]
    if used(new) > CAPS[target]:
        return overflow(target, entries, text)
    save(target, new)
    return result(target, new)


def remove(target: str, old: str) -> dict:
    entries = load(target)
    hits = [i for i, e in enumerate(entries) if old.lower() in e.lower()]
    if len(hits) != 1:
        return {"ok": False, "target": target, "error": f"'{old}' matched {len(hits)} entries; need exactly 1",
                "current_entries": entries}
    new = entries[:hits[0]] + entries[hits[0] + 1:]
    save(target, new)
    return result(target, new)


def render(target: str) -> str:
    entries = load(target)
    if not entries:
        return ""
    n = used(entries)
    pct = round(100 * n / CAPS[target])
    body = "\n".join(f"- {e}" for e in entries)
    return f"{TITLES[target]} [{pct}% — {n}/{CAPS[target]} chars]\n{body}"


def budget() -> str:
    lines = []
    for target in ("user", "memory"):
        entries = load(target)
        n = used(entries)
        pct = round(100 * n / CAPS[target]) if CAPS[target] else 0
        lines.append(f"{TITLES[target]}: {n}/{CAPS[target]} chars ({pct}%), {len(entries)} entries")
    lessons = MEM_DIR / "lessons.md"
    if lessons.exists():
        lines.append(f"lessons.md: {lessons.stat().st_size} bytes (cap 1800 chars target)")
    journal = MEM_DIR / "journal"
    if journal.exists():
        total = sum(f.stat().st_size for f in journal.glob("*.md"))
        lines.append(f"journal: {total/1024:.1f} KB ({len(list(journal.glob('*.md')))} files, 90-day retention)")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="facts.py", description="Hermes-style small fact memory")
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("list")
    s.add_argument("--target", choices=["user", "memory"])

    sub.add_parser("budget")

    s = sub.add_parser("add")
    s.add_argument("--target", required=True, choices=["user", "memory"])
    s.add_argument("--text", required=True)
    s.add_argument("--force", action="store_true")

    s = sub.add_parser("replace")
    s.add_argument("--target", required=True, choices=["user", "memory"])
    s.add_argument("--old", required=True)
    s.add_argument("--text", required=True)

    s = sub.add_parser("remove")
    s.add_argument("--target", required=True, choices=["user", "memory"])
    s.add_argument("--old", required=True)

    s = sub.add_parser("render")
    s.add_argument("--target", choices=["user", "memory"])

    a = p.parse_args(argv)

    if a.cmd == "budget":
        print(budget())
        return 0
    if a.cmd == "list":
        for target in ([a.target] if a.target else ["user", "memory"]):
            print(render(target) or f"{TITLES[target]}: (empty)")
        return 0
    if a.cmd == "render":
        for target in ([a.target] if a.target else ["user", "memory"]):
            block = render(target)
            if block:
                print(block)
        return 0
    if a.cmd == "add":
        out = add(a.target, a.text, a.force)
    elif a.cmd == "replace":
        out = replace(a.target, a.old, a.text)
    else:
        out = remove(a.target, a.old)

    if not out.get("ok"):
        print(out.get("error", "failed"))
        if out.get("current_entries"):
            print("\ncurrent entries:")
            for e in out["current_entries"]:
                print(f"  - {e}")
        return 2
    print(out.get("note") or f"saved to {TITLES[out['target']]} — {out['usage']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
