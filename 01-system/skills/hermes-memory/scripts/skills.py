#!/usr/bin/env python3
"""
hermes skills — procedural memory (Hermes plane 5).

Facts answer "what is true". Skills answer "how to do this kind of task".
They are files, loaded only when needed (progressive disclosure), so they cost
no prompt space until used.

Layout:
  ~/.config/opencode/skills/<slug>/SKILL.md      frontmatter + body
  ~/.config/opencode/skills/.archive/<slug>-<date>/   archived skills (recoverable)
  memory/.state/skills.json                      usage stats, pins, ownership

Usage:
  skills.py list [--agent]
  skills.py view <name>
  skills.py create --name "X" --description "when to use it" --body-file path|--body "..."
  skills.py patch  --name "X" --body-file path|--body "..."
  skills.py use    --name "X"        # bump usage counter (called when a skill is loaded)
  skills.py pin    --name "X" / unpin
  skills.py archive --name "X"
  skills.py curate [--days 60] [--dry]
  skills.py stats
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import sys
import tempfile
import time
from datetime import date
from pathlib import Path

SKILLS = Path.home() / ".config/opencode/skills"
ARCHIVE = SKILLS / ".archive"
STATE = Path(__file__).resolve().parent.parent / "memory" / ".state"
STATS = STATE / "skills.json"


# ------------------------------------------------------------------ helpers

def slugify(name: str) -> str:
    s = name.strip().lower()
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return s or "skill"


def load_stats() -> dict:
    if STATS.exists():
        try:
            return json.loads(STATS.read_text())
        except Exception:
            return {}
    return {}


def save_stats(data: dict) -> None:
    STATE.mkdir(parents=True, exist_ok=True)
    tmp = STATS.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=1, sort_keys=True))
    os.replace(tmp, STATS)


def read_front_matter(path: Path) -> tuple[dict, str]:
    text = path.read_text(encoding="utf-8", errors="replace")
    if not text.startswith("---"):
        return {}, text
    end = text.find("\n---", 3)
    if end == -1:
        return {}, text
    raw = text[3:end].strip("\n")
    body = text[end + 4 :].lstrip("\n")
    meta: dict = {}
    for line in raw.splitlines():
        if ":" in line and not line.startswith(" "):
            key, _, value = line.partition(":")
            meta[key.strip()] = value.strip().strip('"')
    return meta, body


def write_skill(slug: str, name: str, description: str, body: str, agent: bool = True) -> Path:
    folder = SKILLS / slug
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / "SKILL.md"
    if path.exists():
        backup = path.with_suffix(f".md.bak-{int(time.time())}")
        shutil.copy2(path, backup)
    front = ["---", f"name: {name}", f"description: {description}"]
    if agent:
        front.append("metadata:")
        front.append("  agent: true")
    front.append("---")
    content = "\n".join(front) + "\n\n" + body.strip() + "\n"
    fd, tmp = tempfile.mkstemp(dir=str(folder), prefix=".skill-", text=True)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(content)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)
    data = load_stats()
    entry = data.setdefault(slug, {"uses": 0, "created": date.today().isoformat()})
    entry.update({"name": name, "agent": agent, "updated": date.today().isoformat()})
    save_stats(data)
    return path


def find_skill(name: str) -> Path | None:
    slug = slugify(name)
    direct = SKILLS / slug / "SKILL.md"
    if direct.exists():
        return direct
    if (SKILLS / name).is_dir() and (SKILLS / name / "SKILL.md").exists():
        return SKILLS / name / "SKILL.md"
    wanted = name.strip().lower()
    for path in SKILLS.glob("*/SKILL.md"):
        meta, _ = read_front_matter(path)
        if meta.get("name", "").strip().lower() == wanted:
            return path
    return None


def slug_of(path: Path) -> str:
    return path.parent.name


# ------------------------------------------------------------------ actions

def cmd_list(agent_only: bool) -> None:
    stats = load_stats()
    rows = []
    for path in sorted(SKILLS.glob("*/SKILL.md")):
        meta, _ = read_front_matter(path)
        slug = slug_of(path)
        st = stats.get(slug, {})
        if agent_only and not (meta.get("agent") or st.get("agent")):
            continue
        rows.append((slug, meta.get("name", slug), (meta.get("description") or "")[:110], st.get("uses", 0), st.get("pinned", False)))
    if not rows:
        print("(no skills)")
        return
    for slug, name, desc, uses, pinned in rows:
        flag = "*" if pinned else " "
        print(f"{flag} {slug:<34} uses={uses:<3} {name} — {desc}")


def cmd_stats() -> None:
    data = load_stats()
    print(f"skills tracked: {len(data)}")
    for slug, st in sorted(data.items(), key=lambda kv: kv[1].get("uses", 0), reverse=True)[:15]:
        print(f"  {slug:<34} uses={st.get('uses',0):<3} agent={st.get('agent',False)} pinned={st.get('pinned',False)} last={st.get('last','-')}")


def cmd_use(name: str) -> None:
    path = find_skill(name)
    if not path:
        print(f"unknown skill: {name}")
        return
    data = load_stats()
    slug = slug_of(path)
    entry = data.setdefault(slug, {"uses": 0})
    entry["uses"] = entry.get("uses", 0) + 1
    entry["last"] = date.today().isoformat()
    save_stats(data)
    print(f"use recorded: {slug} (uses={entry['uses']})")


def cmd_create(name: str, description: str, body: str) -> None:
    if find_skill(name):
        print(f"skill already exists: {name} (use patch)")
        return
    path = write_skill(slugify(name), name, description, body)
    print(f"created {path}")


def cmd_patch(name: str, body: str) -> None:
    path = find_skill(name)
    if not path:
        print(f"unknown skill: {name}")
        return
    meta, old = read_front_matter(path)
    path = write_skill(slug_of(path), meta.get("name", name), meta.get("description", ""), body, agent=bool(meta.get("agent")))
    print(f"patched {path} ({len(old)} -> {len(body)} chars)")


def cmd_pin(name: str, pinned: bool) -> None:
    path = find_skill(name)
    if not path:
        print(f"unknown skill: {name}")
        return
    data = load_stats()
    entry = data.setdefault(slug_of(path), {"uses": 0})
    entry["pinned"] = pinned
    save_stats(data)
    print(f"{'pinned' if pinned else 'unpinned'} {slug_of(path)}")


def cmd_archive(name: str) -> None:
    path = find_skill(name)
    if not path:
        print(f"unknown skill: {name}")
        return
    slug = slug_of(path)
    ARCHIVE.mkdir(parents=True, exist_ok=True)
    dest = ARCHIVE / f"{slug}-{date.today().isoformat()}"
    shutil.move(str(path.parent), str(dest))
    data = load_stats()
    if slug in data:
        data[slug]["archived"] = date.today().isoformat()
    save_stats(data)
    print(f"archived {slug} -> {dest}")


def cmd_curate(days: int, dry: bool) -> None:
    """Archive agent-created skills that have not been used for `days`."""
    stats = load_stats()
    cutoff = time.time() - days * 86400
    moved = 0
    for path in sorted(SKILLS.glob("*/SKILL.md")):
        meta, _ = read_front_matter(path)
        slug = slug_of(path)
        st = stats.get(slug, {})
        agent = bool(meta.get("agent") or st.get("agent"))
        if not agent or st.get("pinned"):
            continue
        last = st.get("last") or st.get("updated") or st.get("created")
        stamp = 0.0
        if last:
            try:
                stamp = time.mktime(time.strptime(last, "%Y-%m-%d"))
            except Exception:
                stamp = 0.0
        if stamp and stamp > cutoff:
            continue
        if not stamp:
            stamp = path.stat().st_mtime
            if stamp > cutoff:
                continue
        print(f"{'[dry] would archive' if dry else 'archiving'} {slug} (last used {last or 'never'})")
        if not dry:
            cmd_archive(slug)
        moved += 1
    print(f"curator: {moved} skill(s) {'candidates' if dry else 'archived'} (>{days} days unused, agent-made, unpinned)")


def body_from(args) -> str:
    if getattr(args, "body_file", None):
        return Path(args.body_file).read_text(encoding="utf-8")
    return args.body or ""


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="skills.py", description="procedural memory (skills)")
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("list")
    s.add_argument("--agent", action="store_true")
    sub.add_parser("stats")

    s = sub.add_parser("view")
    s.add_argument("name")

    s = sub.add_parser("use")
    s.add_argument("--name", required=True)

    s = sub.add_parser("create")
    s.add_argument("--name", required=True)
    s.add_argument("--description", required=True)
    s.add_argument("--body")
    s.add_argument("--body-file")

    s = sub.add_parser("patch")
    s.add_argument("--name", required=True)
    s.add_argument("--body")
    s.add_argument("--body-file")

    for cmd in ("pin", "unpin", "archive"):
        s = sub.add_parser(cmd)
        s.add_argument("--name", required=True)

    s = sub.add_parser("curate")
    s.add_argument("--days", type=int, default=60)
    s.add_argument("--dry", action="store_true")

    a = p.parse_args(argv)

    if a.cmd == "list":
        cmd_list(a.agent)
    elif a.cmd == "stats":
        cmd_stats()
    elif a.cmd == "view":
        path = find_skill(a.name)
        print(path.read_text(encoding="utf-8") if path else f"unknown skill: {a.name}")
    elif a.cmd == "use":
        cmd_use(a.name)
    elif a.cmd == "create":
        cmd_create(a.name, a.description, body_from(a))
    elif a.cmd == "patch":
        cmd_patch(a.name, body_from(a))
    elif a.cmd == "pin":
        cmd_pin(a.name, True)
    elif a.cmd == "unpin":
        cmd_pin(a.name, False)
    elif a.cmd == "archive":
        cmd_archive(a.name)
    else:
        cmd_curate(a.days, a.dry)
    return 0


if __name__ == "__main__":
    sys.exit(main())
