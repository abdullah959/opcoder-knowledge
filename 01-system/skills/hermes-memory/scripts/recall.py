#!/usr/bin/env python3
"""
hermes recall — evidence search over OpenCode's own records.

Why this exists
---------------
The memory markdown files are a *cache*. The truth is the transcript database,
the shell outputs and the log. Before claiming something about the past
("X was deleted", "Y was never installed", "you told me Z"), the agent must
look here first and quote the line it found.

Sources
-------
  db     ~/.local/share/opencode/opencode.db  (session_message: user/assistant turns,
         tool calls, tool outputs)                     -> the transcript
  shell  ~/.local/share/opencode/shell/*/*.out          -> raw command output
  log    ~/.local/share/opencode/log/opencode.log        -> server errors/events
  mem    <memory dir>/*.md                               -> what the cache says

Usage
-----
  recall.py search "omniroute" [--limit 20] [--days 365] [--json]
  recall.py verify "omniroute uninstall" [--limit 20]
  recall.py timeline "omniroute" [--limit 40]
  recall.py cite "ses_xxx" [--limit 5]

Exit codes: 0 = hits found, 1 = no hits, 2 = usage/source error.
Stdlib only. Read-only. Never writes to the database.
"""

from __future__ import annotations

import glob
import json
import os
import re
import sqlite3
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

OPENCODE_HOME = Path(os.environ.get("OPENCODE_DATA_HOME") or (Path.home() / ".local/share/opencode"))
DB_PATH = OPENCODE_HOME / "opencode.db"
SHELL_GLOB = str(OPENCODE_HOME / "shell" / "*" / "*.out")
LOG_PATH = OPENCODE_HOME / "log" / "opencode.log"
MEM_DIR = Path(__file__).resolve().parent.parent / "memory"

MAX_UNIT = 400          # characters kept per evidence unit
MAX_OUTPUT_UNIT = 300   # tool output excerpts are shorter
STOP = {
    "the", "and", "was", "were", "for", "with", "that", "this", "from", "have",
    "has", "had", "not", "you", "your", "are", "but", "all", "any", "can", "did",
    "does", "how", "why", "what", "when", "who", "will", "would", "there", "then",
    "amar", "tumi", "tomar", "kore", "koro", "koro", "ki", "ar", "na", "nei",
    "ache", "ase", "hoye", "hoy", "korbo", "korte", "kotha", "bolo", "bolsi",
}


# ---------------------------------------------------------------- formatting

def fmt_time(ms: int) -> str:
    try:
        return datetime.fromtimestamp(ms / 1000).strftime("%m-%d %H:%M")
    except Exception:
        return "??-?? ??:??"


def clean(text: str, limit: int = MAX_UNIT) -> str:
    text = re.sub(r"\s+", " ", str(text or "")).strip()
    return text[:limit] + ("…" if len(text) > limit else "")


def tokens_of(query: str) -> list[str]:
    raw = re.findall(r"[0-9A-Za-z_\u0980-\u09FF./:-]+", query.lower())
    toks = [t for t in raw if len(t) >= 3 and t not in STOP]
    return toks or [query.lower()]


# ---------------------------------------------------------------- db reading

def db_connect() -> sqlite3.Connection | None:
    if not DB_PATH.exists():
        return None
    try:
        con = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True, timeout=5)
        con.execute("PRAGMA busy_timeout=5000")
        return con
    except Exception:
        return None


def as_obj(value):
    if isinstance(value, (dict, list)):
        return value
    if isinstance(value, str) and value.strip().startswith(("{", "[")):
        try:
            return json.loads(value)
        except Exception:
            try:  # python-repr style dicts stored by some versions
                import ast
                return ast.literal_eval(value)
            except Exception:
                return None
    return None


def units_from_message(msg_type: str, data: dict) -> list[tuple[str, str]]:
    """Turn one stored message into [(KIND, text)] evidence units."""
    out: list[tuple[str, str]] = []

    if msg_type == "user":
        text = data.get("text") or ""
        if text:
            out.append(("USER", clean(text)))
        return out

    if msg_type in ("assistant",):
        content = data.get("content")
        if isinstance(content, list):
            for part in content:
                ptype = part.get("type")
                if ptype == "text":
                    t = part.get("text") or ""
                    if t.strip():
                        out.append(("AI", clean(t)))
                elif ptype == "tool":
                    name = part.get("name") or "tool"
                    state = as_obj(part.get("state")) or {}
                    inp = as_obj(state.get("input")) or {}
                    bits = []
                    if isinstance(inp, dict):
                        for key in ("command", "filePath", "path", "pattern", "description", "query", "url", "text"):
                            if inp.get(key):
                                bits.append(str(inp[key]))
                    if bits:
                        out.append(("TOOL", clean(f"{name}: " + " ".join(bits))))
                    output = state.get("content")
                    if isinstance(output, list):
                        joined = " ".join(
                            str(p.get("text", "")) for p in output if isinstance(p, dict) and p.get("text")
                        )
                        if joined.strip():
                            out.append(("OUT", clean(joined, MAX_OUTPUT_UNIT)))
        else:
            t = data.get("text") or ""
            if t:
                out.append(("AI", clean(t)))
        return out

    # synthetic / system / compaction / idle / model-switched ...
    text = data.get("text") or ""
    if not text:
        meta = data.get("metadata") or {}
        if isinstance(meta, dict):
            text = meta.get("text") or meta.get("summary") or ""
    if text:
        out.append((msg_type.upper(), clean(text)))
    return out


def iter_db(days: int | None, tokens: list[str] | None = None):
    con = db_connect()
    if con is None:
        return
    where, args = [], []
    if days:
        where.append("time_created >= ?")
        args.append(int((time.time() - days * 86400) * 1000))
    # Cheap pre-filter: the raw JSON must contain every token before we parse it.
    for tok in (tokens or []):
        where.append("lower(data) LIKE ? ESCAPE '\\'")
        args.append("%" + tok.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%")
    sql = "SELECT id, session_id, type, time_created, data FROM session_message"
    if where:
        sql += " WHERE " + " AND ".join(where)
    sql += " ORDER BY time_created ASC"
    try:
        for mid, sid, mtype, tc, raw in con.execute(sql, args):
            data = as_obj(raw) or {}
            if not isinstance(data, dict):
                continue
            for kind, text in units_from_message(mtype, data):
                yield {"src": "db", "kind": kind, "text": text, "time": tc,
                       "session": sid, "ref": mid}
    finally:
        con.close()


def iter_shell(days: int | None):
    cutoff = (time.time() - days * 86400) if days else 0
    for path in glob.glob(SHELL_GLOB):
        try:
            st = os.stat(path)
            if st.st_mtime < cutoff:
                continue
            with open(path, "r", errors="replace") as fh:
                body = fh.read()
        except Exception:
            continue
        yield {"src": "shell", "kind": "SHELL", "text": clean(body),
               "time": int(st.st_mtime * 1000), "session": Path(path).parent.name,
               "ref": Path(path).name}


def iter_log(days: int | None):
    if not LOG_PATH.exists():
        return
    cutoff = (time.time() - days * 86400) if days else 0
    stamp_re = re.compile(r"timestamp=(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?)Z")
    try:
        if LOG_PATH.stat().st_mtime < cutoff:
            return
        with open(LOG_PATH, "r", errors="replace") as fh:
            for line in fh:
                when = None
                m = stamp_re.search(line)
                if m:
                    try:
                        when = int(datetime.fromisoformat(m.group(1) + "+00:00").timestamp() * 1000)
                    except Exception:
                        when = None
                if when and when < cutoff * 1000:
                    continue
                yield {"src": "log", "kind": "LOG", "text": clean(line, 300),
                       "time": when or int(LOG_PATH.stat().st_mtime * 1000),
                       "session": "-", "ref": "opencode.log"}
    except Exception:
        return


def iter_mem(days: int | None):
    if not MEM_DIR.exists():
        return
    for path in sorted(MEM_DIR.glob("*.md")):
        try:
            body = path.read_text(errors="replace")
        except Exception:
            continue
        for line in body.splitlines():
            if line.strip():
                yield {"src": "mem", "kind": "MEM", "text": clean(line, 300),
                       "time": int(path.stat().st_mtime * 1000), "session": "-", "ref": path.name}


# ---------------------------------------------------------------- searching

def search(query: str, days: int | None, limit: int, sources: str = "db,shell,log,mem") -> list[dict]:
    toks = tokens_of(query)
    phrase = query.strip().lower()
    hits: list[dict] = []

    streams = []
    if "db" in sources:
        streams.append(lambda d: iter_db(d, toks))
    if "shell" in sources:
        streams.append(iter_shell)
    if "log" in sources:
        streams.append(iter_log)
    if "mem" in sources:
        streams.append(iter_mem)

    noise = ("recall.py", "hermes.recall", 'evidence for "', 'timeline for "')
    # Primary sources (user words, command output, server log) outrank tool noise.
    weight = {"USER": 2, "AI": 2, "OUT": 1, "SHELL": 1, "LOG": 1, "TOOL": 0, "MEM": 0}
    for stream in streams:
        for unit in stream(days):
            low = unit["text"].lower()
            if any(n in low for n in noise):
                continue
            if phrase and phrase in low:
                score = 3
            elif all(t in low for t in toks):
                score = 2
            elif len(toks) == 1 and toks[0] in low:
                score = 1
            else:
                continue
            unit["score"] = score * 10 + weight.get(unit["kind"], 0)
            hits.append(unit)

    hits.sort(key=lambda u: (u["score"], u["time"]), reverse=True)
    return hits[:limit]


def render(hits: list[dict], query: str, mode: str) -> str:
    if not hits:
        return (f'No evidence found for "{query}".\n'
                "=> Do NOT guess a cause. Say you could not verify it and what you need.")
    lines = [f'Evidence for "{query}" ({len(hits)} hit(s), newest first):' if mode != "timeline"
             else f'Timeline for "{query}" ({len(hits)} hit(s), oldest first):']
    ordered = sorted(hits, key=lambda u: u["time"]) if mode == "timeline" else hits
    counts: dict[str, int] = {}
    for h in ordered:
        counts[h["kind"]] = counts.get(h["kind"], 0) + 1
        sid = (h["session"] or "-")[:12]
        lines.append(f'  {fmt_time(h["time"])}  {h["kind"]:<6} {sid:<12} {h["text"]}')
    summary = ", ".join(f"{k}={v}" for k, v in sorted(counts.items()))
    lines.append("")
    lines.append(f"  sources: {summary}")
    if mode == "verify":
        lines.append("  RULE: quote one of the lines above, or say it is unverified. "
                     "A cause ('because X') needs a line that literally says it.")
    return "\n".join(lines)


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        print(__doc__.strip())
        return 2
    mode = argv[1]
    args = argv[2:]
    query_parts, limit, days, as_json, sources = [], 20, None, False, "db,shell,log,mem"
    i = 0
    while i < len(args):
        a = args[i]
        if a == "--limit" and i + 1 < len(args):
            limit = int(args[i + 1]); i += 2; continue
        if a == "--days" and i + 1 < len(args):
            days = int(args[i + 1]); i += 2; continue
        if a == "--json":
            as_json = True; i += 1; continue
        if a == "--sources" and i + 1 < len(args):
            sources = args[i + 1]; i += 2; continue
        query_parts.append(a); i += 1

    query = " ".join(query_parts).strip()
    if not query:
        print("query required")
        return 2
    if mode not in ("search", "verify", "timeline", "cite"):
        print(f"unknown mode: {mode}")
        return 2
    if mode == "verify" and limit == 20:
        limit = 30

    hits = search(query, days, limit, sources)
    if as_json:
        print(json.dumps({"query": query, "mode": mode, "count": len(hits), "hits": hits},
                         ensure_ascii=False, indent=1))
    else:
        print(render(hits, query, mode))
    return 0 if hits else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
