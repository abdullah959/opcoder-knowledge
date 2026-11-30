# Publishing this repository

The user does not use GitHub. This tree is generated and pushed by the agent on the build machine
after every work block. Nothing here is edited in the web UI.

## The two repositories

| Repo | Visibility | Contents |
| --- | --- | --- |
| `abdullah959/opcoder-knowledge` | public | the whole tree except `04-memory/` |
| `abdullah959/opcoder-brain` | private | the same tree **plus** `04-memory/` |

Public exists so OPcoder on the phone can `git clone` it with no credential. Private exists so the
personal memory has a home that is not public.

## Steps (build machine)

1. Update the docs that changed — usually `03-opcoder/worklog.md` plus the roadmap or architecture
   file the work touched. Worklog is newest-first and append-only at the top.
2. Secret scan the tree before committing. Patterns worth blocking: `gh[pousr]_…`, `sk-…`,
   `sk-ant-…`, `AKIA…`, `xox[baprs]-…`, `-----BEGIN … PRIVATE KEY-----`, `AIza…`, `eyJ….eyJ….…`,
   and any `api_key`/`secret`/`password`/`token` assignment with a long literal.
3. A hit that is real (a live key, a password) is replaced in place with a marker such as
   `sk-REDACTED-<what-it-was>`. A hit that is a documentation example is left alone.
4. Commit and push `opcoder-knowledge` first, then copy the tree into the private checkout and add
   `04-memory/` from `~/.config/opencode/skills/hermes-memory/memory/`, then push
   `opcoder-brain`. Public first means private can never lag behind it.
5. Verify from the remote, not the working tree: file counts, `04-memory` present only in private,
   and a `grep` of the pushed `TASKS.md` for the redacted marker.

## Rules

- No binaries: skills go in as text only. Fonts, images, model weights and `scripts/bin` are
  excluded.
- No secrets, ever. Not in a filename, not in a code block, not in a journal line.
- Never rewrite history to hide a mistake — rotate the credential, then redact.
- `README.md` and `00-index/map.md` must stay accurate; a wrong map is worse than no map.

## Cloning on the phone

```
git clone --depth 1 https://github.com/abdullah959/opcoder-knowledge /root/.opcoder/knowledge
```

No token, no login. The private repo is not readable there and does not need to be.
