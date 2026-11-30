#!/usr/bin/env python3
"""
Read past OpenCode sessions so memory can learn across conversations.

Uses the local OpenCode API through `opencode api get`, which already handles
authentication and server discovery.

Usage:
  sessions.py list [--limit 20] [--days 7]
  sessions.py show <sessionID> [--chars 3000]
  sessions.py import [--days 3] [--max-sessions 8] [--chars 2500]
  sessions.py search "query" [--days 30] [--max-sessions 30]
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import subprocess
import sys
import urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MEM = ROOT / "memory"
IMPORTS = MEM / "session-imports"
CACHE = MEM / ".state" / "session-cache"


def die(msg: str, code: int = 1) -> "NoReturn":
    print(f"error: {msg}", file=sys.stderr)
    raise SystemExit(code)


def api(path: str) -> dict:
    try:
        r = subprocess.run(
            ["opencode", "api", "get", path],
            capture_output=True,
            text=True,
            timeout=120,
        )
    except FileNotFoundError:
        die("`opencode` CLI not found on PATH")
    except subprocess.TimeoutExpired:
        die(f"timed out calling {path}")
    if r.returncode != 0:
        die(f"api {path} failed: {(r.stderr or r.stdout).strip()[:300]}")
    try:
        return json.loads(r.stdout)
    except json.JSONDecodeError:
        die(f"api {path} returned non-JSON: {r.stdout[:200]!r}")


def sessions(limit: int = 50) -> list[dict]:
    out, cursor = [], None
    while len(out) < limit:
        path = f"/api/session?limit={min(50, limit - len(out))}"
        if cursor:
            path += f"&cursor={urllib.parse.quote(cursor, safe='')}"
        page = api(path)
        out += page.get("data", [])
        cursor = (page.get("cursor") or {}).get("next")
        if not cursor:
            break
    return out[:limit]


def days_ago(n: int) -> int:
    return int((dt.datetime.now().timestamp() - n * 86400) * 1000)


def updated_ms(s: dict) -> int:
    return int((s.get("time") or {}).get("updated") or 0)


def context(session_id: str) -> list[dict]:
    CACHE.mkdir(parents=True, exist_ok=True)
    path = CACHE / f"{session_id}.json"
    if path.exists():
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            pass
    data = api(f"/api/session/{session_id}/context").get("data", [])
    path.write_text(json.dumps(data), encoding="utf-8")
    return data


def clean(text: str) -> str:
    text = re.sub(r"<system-reminder>.*?</system-reminder>", " ", text, flags=re.S)
    text = re.sub(r"<hermes-memory>.*?</hermes-memory>", " ", text, flags=re.S)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def transcript(items: list[dict], budget: int = 3000) -> str:
    lines: list[str] = []
    used = 0
    for item in items:
        kind = item.get("type")
        if kind == "user":
            text = clean(item.get("text", ""))
            if not text:
                continue
            line = f"U: {text[:700]}"
        elif kind == "assistant":
            parts = [
                clean(p.get("text", ""))
                for p in item.get("content", [])
                if p.get("type") == "text" and p.get("text")
            ]
            text = " ".join(p for p in parts if p)
            if not text:
                continue
            line = f"A: {text[:900]}"
        else:
            continue
        if used + len(line) > budget:
            break
        lines.append(line)
        used += len(line)
    return "\n".join(lines)


def session_label(s: dict) -> str:
    when = dt.datetime.fromtimestamp(updated_ms(s) / 1000).strftime("%Y-%m-%d %H:%M")
    return f"{when}  {s.get('id')}  {(s.get('title') or '(untitled)')[:70]}"


def cmd_list(a) -> None:
    rows = sessions(a.limit)
    cutoff = days_ago(a.days)
    for s in rows:
        if updated_ms(s) < cutoff:
            continue
        print(session_label(s))


def cmd_show(a) -> None:
    items = context(a.session)
    print(transcript(items, budget=a.chars) or "(no text in this session)")


def cmd_import(a) -> None:
    IMPORTS.mkdir(parents=True, exist_ok=True)
    cutoff = days_ago(a.days)
    chosen = [s for s in sessions(max(a.max_sessions * 3, 20)) if updated_ms(s) >= cutoff][
        : a.max_sessions
    ]
    if not chosen:
        print("no sessions in range")
        return
    stamp = dt.date.today().isoformat()
    path = IMPORTS / f"{stamp}.md"
    body = [f"# Session import · {stamp}\n", f"Source: {len(chosen)} recent sessions\n"]
    for s in chosen:
        body.append(f"\n## {session_label(s)}")
        body.append(transcript(context(s["id"]), budget=a.chars) or "(empty)")
    path.write_text("\n".join(body) + "\n", encoding="utf-8")
    print(f"wrote {path}")
    print("Now read it and save the durable facts with memory.py add (kind=profile|pref|project|lesson).")


def cmd_search(a) -> None:
    q = a.query.lower()
    cutoff = days_ago(a.days)
    rows = [s for s in sessions(max(a.max_sessions, 20)) if updated_ms(s) >= cutoff][
        : a.max_sessions
    ]
    hits = 0
    for s in rows:
        text = transcript(context(s["id"]), budget=20000)
        low = text.lower()
        idx = low.find(q)
        if idx < 0:
            continue
        hits += 1
        start = max(0, idx - 120)
        print(f"\n{session_label(s)}")
        print(f"  …{text[start:idx + 220]}…")
    if not hits:
        print("no matches")


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="sessions.py", description="read past OpenCode sessions")
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("list", help="recent sessions")
    s.add_argument("--limit", type=int, default=20)
    s.add_argument("--days", type=int, default=30)
    s.set_defaults(func=cmd_list)

    s = sub.add_parser("show", help="print a session transcript")
    s.add_argument("session")
    s.add_argument("--chars", type=int, default=3000)
    s.set_defaults(func=cmd_show)

    s = sub.add_parser("import", help="dump recent sessions to memory/session-imports")
    s.add_argument("--days", type=int, default=3)
    s.add_argument("--max-sessions", type=int, default=8)
    s.add_argument("--chars", type=int, default=2500)
    s.set_defaults(func=cmd_import)

    s = sub.add_parser("search", help="search across recent transcripts")
    s.add_argument("query")
    s.add_argument("--days", type=int, default=30)
    s.add_argument("--max-sessions", type=int, default=25)
    s.set_defaults(func=cmd_search)

    a = p.parse_args(argv)
    a.func(a)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
