#!/usr/bin/env python3
"""
hermes-memory - a tiny, human-readable memory store for OpenCode.

Memory lives as plain markdown bullets so the user can read and edit it.
Every bullet looks like:

- 2026-11-02 · pref · high · [tone, language] · likes Bangla-English mix

Kinds: profile | pref | project | lesson | journal

Usage:
  memory.py init
  memory.py add --kind pref --text "..." [--tags a,b] [--confidence high|med|low]
  memory.py add --kind journal --text "what happened today"
  memory.py search "bangla emoji"
  memory.py recall [--brief] [--write]
  memory.py stats
  memory.py prune [--days 90]
  memory.py changelog --note "promoted X to a rule"
  memory.py doctor
"""

from __future__ import annotations

import argparse
import datetime as dt
import difflib
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MEM = ROOT / "memory"
JOURNAL = MEM / "journal"
ARCHIVE = MEM / "archive"

KIND_FILES = {
    "profile": "profile.md",
    "pref": "preferences.md",
    "project": "projects.md",
    "lesson": "lessons.md",
}

HEADERS = {
    "profile.md": (
        "Profile",
        "Stable facts about the user. Rarely changes: who they are, what they do, "
        "how they learn, language, tools they use.",
    ),
    "preferences.md": (
        "Preferences",
        "How the user wants work done: tone, length, language, format, habits. "
        "high = confirmed more than once, med = seen once, low = guess.",
    ),
    "projects.md": (
        "Projects",
        "What the user is working on, current goals, open threads, where files live.",
    ),
    "lessons.md": (
        "Lessons",
        "What worked and what failed. Written after a correction so the same "
        "mistake is not repeated.",
    ),
}

SEP = " · "
TASKS = MEM / "TASKS.md"
TASK_RE = re.compile(
    r"^- (?P<status>open|done|parked|interrupted|queued) · (?P<when>\d{4}-\d{2}-\d{2} \d{2}:\d{2})"
    r" · (?P<text>.*?)(?: · next: (?P<next>.*))?$"
)
LINE_RE = re.compile(
    r"^- (?P<date>\d{4}-\d{2}-\d{2}) · (?P<kind>[a-z]+) · (?P<conf>high|med|low)"
    r" · \[(?P<tags>[^\]]*)\] · (?P<text>.*?)(?: \(x(?P<seen>\d+)\))?$"
)

SECRET_PATTERNS = [
    re.compile(r"sk-[A-Za-z0-9]{16,}"),
    re.compile(r"ghp_[A-Za-z0-9]{20,}"),
    re.compile(r"github_pat_[A-Za-z0-9_]{20,}"),
    re.compile(r"AKIA[0-9A-Z]{16}"),
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    re.compile(r"(?i)\b(password|passwd|api[_ ]?key|secret|token)\s*[:=]\s*\S{8,}"),
]


def die(msg: str, code: int = 1) -> "NoReturn":
    print(f"error: {msg}", file=sys.stderr)
    raise SystemExit(code)


def today() -> str:
    return dt.date.today().isoformat()


def norm(text: str) -> str:
    text = text.lower()
    text = re.sub(r"[^a-z0-9\u0980-\u09FF ]+", " ", text)
    return " ".join(text.split())


def looks_secret(text: str) -> bool:
    return any(p.search(text) for p in SECRET_PATTERNS)


# ---------------------------------------------------------------- storage ----

def file_for(kind: str, date: str | None = None):
    if kind == "journal":
        d = date or today()
        return JOURNAL / f"{d[:7]}.md"
    name = KIND_FILES.get(kind)
    if not name:
        die(f"unknown kind '{kind}' (profile|pref|project|lesson|journal)")
    return MEM / name


def init(force: bool = False) -> None:
    MEM.mkdir(parents=True, exist_ok=True)
    JOURNAL.mkdir(parents=True, exist_ok=True)
    ARCHIVE.mkdir(parents=True, exist_ok=True)
    for name, (title, blurb) in HEADERS.items():
        path = MEM / name
        if path.exists() and not force:
            continue
        path.write_text(
            f"# {title}\n\n<!-- managed by memory.py · {blurb} -->\n\n",
            encoding="utf-8",
        )
    if not TASKS.exists():
        TASKS.write_text(
            "# Tasks\n\n<!-- managed by memory.py · statuses: open, interrupted, parked, done -->\n\n",
            encoding="utf-8",
        )

def ensure(path: Path) -> None:
    if path.exists():
        return
    init()
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f"# {path.stem}\n\n", encoding="utf-8")


class Entry:
    __slots__ = ("path", "line_no", "date", "kind", "conf", "tags", "text", "seen", "raw")

    def __init__(self, path, line_no, date, kind, conf, tags, text, seen, raw):
        self.path = path
        self.line_no = line_no
        self.date = date
        self.kind = kind
        self.conf = conf
        self.tags = tags
        self.text = text
        self.seen = seen
        self.raw = raw

    def format(self) -> str:
        return (
            f"- {self.date}{SEP}{self.kind}{SEP}{self.conf}{SEP}"
            f"[{', '.join(self.tags)}]{SEP}{self.text}"
            + (f" (x{self.seen})" if self.seen > 1 else "")
        )


def parse_file(path: Path) -> list[Entry]:
    out: list[Entry] = []
    if not path.exists():
        return out
    for i, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        m = LINE_RE.match(line.strip())
        if not m:
            continue
        out.append(
            Entry(
                path,
                i,
                m["date"],
                m["kind"],
                m["conf"],
                [t.strip() for t in m["tags"].split(",") if t.strip()],
                m["text"].strip(),
                int(m["seen"] or 1),
                line,
            )
        )
    return out


def all_entries() -> list[Entry]:
    out: list[Entry] = []
    for name in KIND_FILES.values():
        out += parse_file(MEM / name)
    for p in sorted(JOURNAL.glob("*.md")):
        out += parse_file(p)
    return out


def read_tasks() -> list[dict]:
    if not TASKS.exists():
        return []
    out: list[dict] = []
    for line in TASKS.read_text(encoding="utf-8").splitlines():
        m = TASK_RE.match(line.strip())
        if not m:
            continue
        out.append(
            {
                "status": m["status"],
                "when": m["when"],
                "text": m["text"].strip(),
                "next": (m["next"] or "").strip(),
            }
        )
    return out


def write_tasks(tasks: list[dict]) -> None:
    header = (
        "# Tasks\n\n"
        "<!-- managed by memory.py · statuses: open, queued, interrupted, parked, done -->\n"
    )
    body = "\n".join(
        f"- {t['status']} · {t['when']} · {t['text']}"
        + (f" · next: {t['next']}" if t["next"] else "")
        for t in tasks
    )
    TASKS.write_text(header + "\n" + body + ("\n" if body else ""), encoding="utf-8")


def now_stamp() -> str:
    return dt.datetime.now().strftime("%Y-%m-%d %H:%M")


def append_line(path: Path, line: str) -> None:
    ensure(path)
    with path.open("a", encoding="utf-8") as fh:
        text = path.read_text(encoding="utf-8")
        if text and not text.endswith("\n"):
            fh.write("\n")
        fh.write(line + "\n")


# --------------------------------------------------------------- commands ----

def cmd_init(a) -> None:
    init()
    print(f"initialized {MEM}")
    print(f"files: {', '.join(sorted(p.name for p in MEM.glob('*.md')))}")


def cmd_add(a) -> None:
    kind = a.kind
    text = " ".join(a.text.split())
    if not text:
        die("empty --text")
    if looks_secret(text):
        if not a.force:
            die(
                "looks like a secret/credential; refusing to store it. "
                "Rephrase it (e.g. 'uses an API key in .env') or pass --force."
            )
    conf = a.confidence
    tags = [t.strip() for t in (a.tags or "").split(",") if t.strip()]
    date = a.date or today()

    # Hermes-style plane 1: durable facts live in the two small capped files.
    if kind in ("pref", "profile", "project"):
        try:
            import facts as facts_mod
            target = "user" if kind in ("pref", "profile") else "memory"
            res = facts_mod.add(target, text)
            if not res.get("ok"):
                print(res.get("error", "fact memory full"))
                for e in res.get("current_entries", []):
                    print(f"  - {e}")
                sys.exit(2)
            print(f"remembered [{kind}/{conf}] -> {facts_mod.TITLES[target]} ({res['usage']}): {text}")
            return
        except SystemExit:
            raise
        except Exception as exc:  # fall back to the old file store
            print(f"facts store unavailable ({exc}); using markdown store")

    path = file_for(kind, date)
    ensure(path)
    entries = parse_file(path)

    if kind != "journal":
        key = norm(text)
        for e in entries:
            same_kind = e.kind == kind or kind in ("pref", "lesson", "profile")
            if not same_kind:
                continue
            ratio = difflib.SequenceMatcher(None, key, norm(e.text)).ratio()
            if ratio >= 0.82:
                rank = {"low": 1, "med": 2, "high": 3}
                if rank[conf] > rank[e.conf]:
                    e.conf = conf
                for t in tags:
                    if t not in e.tags:
                        e.tags.append(t)
                e.seen += 1
                rewrite(path, entries)
                print(f"merged into existing memory (x{e.seen}): {e.text}")
                return

    entry = Entry(path, 0, date, kind, conf, tags, text, 1, "")
    append_line(path, entry.format())
    if kind == "lesson":
        enforce_lesson_cap(path)
    print(f"remembered [{kind}/{conf}] {text}")


LESSON_CAP = 1800


def enforce_lesson_cap(path: Path) -> None:
    """Keep lessons.md small: highest confidence + newest survive, the rest move
    to memory/archive/lessons-overflow-<date>.md. Nothing is deleted."""
    try:
        entries = parse_file(path)
    except Exception:
        return
    rank = {"low": 1, "med": 2, "high": 3}
    scored = sorted(entries, key=lambda e: (rank.get(e.conf, 2), e.date), reverse=True)
    keep, drop, used = [], [], 0
    for e in scored:
        line = e.format().rstrip()
        if used + len(line) + 1 <= LESSON_CAP or not keep:
            keep.append(e)
            used += len(line) + 1
        else:
            drop.append(e)
    if not drop:
        return
    arch = MEM / "archive" / f"lessons-overflow-{today()}.md"
    ensure(arch)
    with open(arch, "a", encoding="utf-8") as fh:
        for e in drop:
            fh.write(e.format() + "\n")
    rewrite(path, keep)


def rewrite(path: Path, entries: list[Entry]) -> None:
    """Rewrite a memory file keeping its header and any non-bullet text."""
    original = path.read_text(encoding="utf-8").splitlines()
    keep = [ln for ln in original if not LINE_RE.match(ln.strip())]
    while keep and not keep[-1].strip():
        keep.pop()
    body = "\n".join(keep)
    lines = [e.format() for e in entries]
    path.write_text(
        body + "\n\n" + "\n".join(lines) + "\n",
        encoding="utf-8",
    )


def cmd_search(a) -> None:
    q = norm(a.query)
    if not q:
        die("empty query")
    tokens = q.split()
    scored = []
    for e in all_entries():
        hay = norm(e.text + " " + " ".join(e.tags) + " " + e.kind)
        hits = sum(1 for t in tokens if t in hay)
        if not hits:
            continue
        score = hits / len(tokens)
        if q in hay:
            score += 0.75
        score += {"high": 0.3, "med": 0.15, "low": 0.0}[e.conf]
        score += min(e.seen, 5) * 0.05
        scored.append((score, e))
    if not scored:
        print("no matches")
        return
    scored.sort(key=lambda x: (-x[0], x[1].date), reverse=False)
    top = scored[: a.limit]
    for _, e in top:
        print(f"{e.path.name}:{e.line_no}  [{e.kind}/{e.conf}] {e.text}")


def parse_date(s: str) -> dt.date:
    return dt.date.fromisoformat(s)


def section(title: str, entries: list[Entry]) -> str:
    if not entries:
        return ""
    lines = [f"## {title}"]
    for e in entries:
        tags = f" ({', '.join(e.tags)})" if e.tags else ""
        seen = f" x{e.seen}" if e.seen > 1 else ""
        lines.append(f"- {e.text}{tags}{seen}")
    return "\n".join(lines) + "\n"


def build_digest(brief: bool = False, limit_chars: int = 6000) -> str:
    entries = all_entries()
    today_s = today()
    by_kind = {k: [] for k in KIND_FILES}
    for e in entries:
        if e.kind in by_kind:
            by_kind[e.kind].append(e)
    for v in by_kind.values():
        v.sort(key=lambda e: (e.date, e.conf == "high"), reverse=True)

    journal = [e for e in entries if e.kind == "journal"]
    journal.sort(key=lambda e: e.date, reverse=True)

    prof = by_kind["profile"][: 8 if brief else 20]
    prefs = [e for e in by_kind["pref"] if e.conf != "low"][: 10 if brief else 30]
    projs = by_kind["project"][: 6 if brief else 15]
    lessons = by_kind["lesson"][: 6 if brief else 15]
    recent = journal[: 2 if brief else 6]

    parts = [
        f"# Memory digest · {today_s}\n",
        f"{len(entries)} entries · profile {len(by_kind['profile'])}, "
        f"pref {len(by_kind['pref'])}, project {len(by_kind['project'])}, "
        f"lesson {len(by_kind['lesson'])}, journal {len(journal)}\n",
        section("Profile", prof),
        section("Preferences", prefs),
        section("Projects", projs),
        section("Lessons", lessons),
    ]
    if recent:
        parts.append("## Recent journal")
        for e in recent:
            parts.append(f"- {e.date}: {e.text}")
        parts.append("")

    tasks = [t for t in read_tasks() if t["status"] in ("open", "interrupted", "queued")]
    if tasks:
        parts.append("## Work ledger")
        for t in tasks[:8]:
            flag = {"interrupted": "INTERRUPTED", "queued": "QUEUED"}.get(t["status"], "open")
            nxt = f" · next: {t['next']}" if t["next"] else ""
            parts.append(f"- [{flag}] {t['when']} · {t['text']}{nxt}")
        parts.append("")

    text = "\n".join(parts)
    text = re.sub(r"\n{3,}", "\n\n", text)
    if len(text) > limit_chars:
        cut = text[:limit_chars]
        text = cut[: cut.rfind("\n")] + "\n… (truncated, run `memory.py search`)\n"
    return text


def cmd_recall(a) -> None:
    text = build_digest(brief=a.brief, limit_chars=a.limit_chars)
    if a.write:
        (MEM / "DIGEST.md").write_text(text, encoding="utf-8")
        print(f"wrote {MEM / 'DIGEST.md'}")
        if not a.echo:
            return
    print(text)


def cmd_stats(a) -> None:
    entries = all_entries()
    if not entries:
        print("memory is empty")
        return
    kinds: dict[str, int] = {}
    confs: dict[str, int] = {}
    for e in entries:
        kinds[e.kind] = kinds.get(e.kind, 0) + 1
        confs[e.conf] = confs.get(e.conf, 0) + 1
    oldest = min(e.date for e in entries)
    newest = max(e.date for e in entries)
    print(f"entries : {len(entries)}")
    print(f"kinds   : " + ", ".join(f"{k}={v}" for k, v in sorted(kinds.items())))
    print(f"conf    : " + ", ".join(f"{k}={v}" for k, v in sorted(confs.items())))
    print(f"range   : {oldest} .. {newest}")
    files = sorted(p for p in MEM.rglob("*.md") if p.name != "DIGEST.md")
    print(f"files   : {len(files)}")
    for p in files:
        print(f"  {p.relative_to(MEM)}  ({len(parse_file(p))} entries)")


def cmd_prune(a) -> None:
    cutoff = dt.date.today() - dt.timedelta(days=a.days)
    moved = 0
    for name in KIND_FILES.values():
        path = MEM / name
        entries = parse_file(path)
        if not entries:
            continue
        keep, drop = [], []
        for e in entries:
            try:
                old = parse_date(e.date) < cutoff
            except ValueError:
                old = False
            if old and e.conf == "low":
                drop.append(e)
            else:
                keep.append(e)
        if not drop:
            continue
        ARCHIVE.mkdir(parents=True, exist_ok=True)
        apath = ARCHIVE / "pruned.md"
        ensure(apath)
        with apath.open("a", encoding="utf-8") as fh:
            for e in drop:
                fh.write(e.format() + "\n")
        rewrite(path, keep)
        moved += len(drop)
    print(f"pruned {moved} low-confidence entries older than {a.days} days")


def cmd_changelog(a) -> None:
    path = ROOT / "CHANGELOG.md"
    ensure(path)
    skill = ROOT / "SKILL.md"
    version = None
    if skill.exists():
        text = skill.read_text(encoding="utf-8")
        m = re.search(r'(?m)^(\s*version:\s*")(\d+)(")', text)
        if m:
            version = int(m.group(2)) + 1
            text = text[: m.start(2)] + str(version) + text[m.end(2) :]
            skill.write_text(text, encoding="utf-8")
    line = f"- {today()} · v{version or '?'} · {a.note}"
    with path.open("a", encoding="utf-8") as fh:
        fh.write(line + "\n")
    print(f"skill evolved → v{version or '?'}: {a.note}")


def cmd_task(a) -> None:
    tasks = read_tasks()
    current = next((t for t in tasks if t["status"] in ("open", "interrupted")), None)

    if a.action == "start":
        text = " ".join((a.text or "").split())
        if not text:
            die("--text is required for start")
        for t in tasks:
            if t["status"] == "open":
                t["status"] = "parked"
        tasks.insert(0, {"status": "open", "when": now_stamp(), "text": text, "next": ""})
        write_tasks(tasks[:240])
        print(f"started: {text}")
        return

    if a.action == "list":
        open_tasks = [t for t in tasks if t["status"] in ("open", "interrupted", "queued")]
        if not open_tasks:
            print("nothing unfinished")
            return
        for t in open_tasks:
            flag = {"interrupted": "INTERRUPTED", "queued": "QUEUED"}.get(t["status"], t["status"])
            nxt = f" · next: {t['next']}" if t["next"] else ""
            print(f"[{flag}] {t['when']} · {t['text']}{nxt}")
        return

    if not current:
        die("no open or interrupted task")

    if a.action == "step":
        current["next"] = " ".join((a.text or current["next"]).split())
        current["status"] = "open"
        write_tasks(tasks)
        print(f"next step: {current['next']}")
    elif a.action == "resume":
        current["status"] = "open"
        write_tasks(tasks)
        print(f"resuming: {current['text']}")
    elif a.action in ("done", "park"):
        current["status"] = "done" if a.action == "done" else "parked"
        current["next"] = ""
        write_tasks(tasks)
        print(f"{a.action}: {current['text']}")


def cmd_doctor(a) -> None:
    ok = True
    if not MEM.exists():
        print("memory dir missing -> run: memory.py init")
        ok = False
    for name in KIND_FILES.values():
        p = MEM / name
        if not p.exists():
            print(f"missing file: memory/{name}")
            ok = False
    if not TASKS.exists():
        print("missing file: memory/TASKS.md")
        ok = False
    entries = all_entries()
    bad = 0
    for p in MEM.rglob("*.md"):
        if p.name in ("TASKS.md", "DIGEST.md") or "session-imports" in p.parts:
            continue
        for i, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
            s = line.strip()
            if s.startswith("- ") and not LINE_RE.match(s) and " · " in s:
                print(f"unparsable entry {p.relative_to(MEM)}:{i} -> {s[:60]}")
                bad += 1
    dupes = 0
    keys: dict[str, str] = {}
    for e in entries:
        k = norm(e.text)
        if k in keys:
            dupes += 1
            print(f"possible duplicate: {e.text}")
        keys[k] = e.text
    print(
        f"ok={ok} entries={len(entries)} unparsable={bad} duplicates={dupes} "
        f"skill_dir={ROOT}"
    )


# ------------------------------------------------------------------ main ----

def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="memory.py", description="hermes-memory store")
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("init", help="create memory files")
    s.add_argument("--force", action="store_true")
    s.set_defaults(func=cmd_init)

    s = sub.add_parser("add", help="remember something")
    s.add_argument("--kind", required=True, choices=["profile", "pref", "project", "lesson", "journal"])
    s.add_argument("--text", required=True)
    s.add_argument("--tags", default="")
    s.add_argument("--confidence", default="med", choices=["high", "med", "low"])
    s.add_argument("--date", default=None, help="YYYY-MM-DD (journal backfill)")
    s.add_argument("--force", action="store_true", help="store even if it looks like a secret")
    s.set_defaults(func=cmd_add)

    s = sub.add_parser("search", help="find entries")
    s.add_argument("query")
    s.add_argument("--limit", type=int, default=12)
    s.set_defaults(func=cmd_search)

    s = sub.add_parser("recall", help="print the memory digest")
    s.add_argument("--brief", action="store_true")
    s.add_argument("--write", action="store_true", help="also refresh memory/DIGEST.md")
    s.add_argument("--echo", action="store_true", help="print even when --write is used")
    s.add_argument("--limit-chars", type=int, default=6000)
    s.set_defaults(func=cmd_recall)

    s = sub.add_parser("stats", help="counts and files")
    s.set_defaults(func=cmd_stats)

    s = sub.add_parser("prune", help="archive stale low-confidence entries")
    s.add_argument("--days", type=int, default=90)
    s.set_defaults(func=cmd_prune)

    s = sub.add_parser("changelog", help="record a skill self-update and bump version")
    s.add_argument("--note", required=True)
    s.set_defaults(func=cmd_changelog)

    s = sub.add_parser("task", help="interruption-safe work ledger")
    s.add_argument("action", choices=["start", "step", "next", "done", "park", "resume", "list"])
    s.add_argument("text", nargs="?")
    s.set_defaults(func=cmd_task)

    s = sub.add_parser("doctor", help="validate the store")
    s.set_defaults(func=cmd_doctor)

    a = p.parse_args(argv)
    a.func(a)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
