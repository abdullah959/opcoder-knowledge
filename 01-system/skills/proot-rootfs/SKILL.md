---
name: proot-rootfs
description: The Ubuntu layer stack that powers OPcoder's terminal, Node, opencode CLI and web UI — download and verify the 7z layers, extract them in app-private storage, run proot with the right binds, and debug a rootfs that will not boot. Use for installer, agent service, terminal, tunnel or SSH work.
---

# proot rootfs — install, run, debug

## What runs where

```
APK (Kotlin)  ── proot ──►  Ubuntu rootfs (filesDir/rootfs)
                              ├── node 22
                              ├── opencode CLI
                              └── @openchamber/web 2.1.0
                                    ▲
                    WebView ────────┘  http://127.0.0.1:<port>/
```

No Docker, no VM, no root. `proot` fakes uid 0 with `ptrace` and path translation.

## Layers (from `opencode5.json`, schemaVersion 5)

| Rank | Layer | Compressed | Notes |
|---|---|---|---|
| 0 | ubuntu (base) | 21.0 MB | bare rootfs |
| 1 | lite | 405.6 MB | Node 22, git, openssh-server |
| 2 | openchamber | 484.0 MB | `@openchamber/web` 2.1.0 + opencode CLI |
| 3 | standard | 11.4 MB | **overlay**: node tools, MCP, Playwright API |
| 4 | full | 213.2 MB | **overlay**: chromium, browser/computer use |

Unpacked on disk: **~2.2–2.8 GB** (base+lite+openchamber) or **~2.9–3.6 GB** with standard+full.
Check free space before offering a layer choice; 4 GB free is the practical floor for Full.

Rules:

- Apply in rank order, base first. `standard`/`full` are overlays with a `requiresSha256` chain.
- Verify **sha256 and md5** before extracting; abort on mismatch and re-download once.
- Upgrades are one-way in the original app (no downgrade). In OPcoder allow re-extraction from
  scratch instead of shipping downgrade UI.
- Extraction must be resumable: extract each layer into a temp dir, then merge, so a kill mid-way
  does not brick the install.

## Storage layout

```
filesDir/rootfs/         layered rootfs
filesDir/root_home/      bind-mounted → /root
filesDir/workspace/      bind-mounted → /root/workspace
filesDir/web_ui_config/  settings.json mirror
cacheDir/captures/       camera output
```

Keep `root_home` **outside** the rootfs so a rootfs re-extract never deletes chats.

## proot invocation

```
proot -0 -r <filesDir>/rootfs -w / --link2symlink \
  -b /dev:/dev -b /proc:/proc -b /sys:/sys \
  -b <filesDir>/root_home:/root \
  -b <filesDir>/workspace:/root/workspace \
  /bin/bash -lc '<command>'
```

Environment to set before exec:

```
QROOT_TMP_DIR, QROOT_ANDROID_PACKAGE,
ANDROID_DATA=/data, ANDROID_ROOT=/system,
ANDROID_I18N_ROOT=/apex/com.android.i18n,
ANDROID_TZDATA_ROOT=/apex/com.android.tzdata,
ANDROID_ART_ROOT=/apex/com.android.art,
PATH, HOME=/root, TMPDIR=/tmp
```

`--link2symlink` is required: proot cannot hardlink across the app's storage boundary the way a real
rootfs does, and npm/apt rely on hardlinks.

## Health checks — in this order

```bash
# 1. the rootfs is usable at all
proot ... /bin/bash -lc 'echo ok'

# 2. the toolchain is present
proot ... /bin/bash -lc 'command -v node opencode openchamber; node -v'

# 3. the web UI answers
proot ... /bin/bash -lc 'openchamber --version'   # must print 2.1.0

# 4. the server is up (from Android, not inside)
curl -sf http://127.0.0.1:<port>/health
```

`AgentService` should poll `/health` with a timeout (`status_timeout` in the original) and surface
one of: `rootfs_missing`, `rootfs_incompatible`, `node_missing`, `port_in_use`, `status_timeout`.

## Starting the web UI (exactly as the agent does)

```bash
cd /root
export OPENCHAMBER_ALLOW_UNAUTHENTICATED_LAN=true
exec openchamber serve --foreground --host 0.0.0.0 \
     --port "$PORT" --ui-password="$PASSWORD"
```

`--host 0.0.0.0` is needed for the tunnel/SSH features; the WebView still uses `127.0.0.1`.

## Debugging playbook

| Symptom | Likely cause | Check |
|---|---|---|
| `proot: Permission denied` | proot binary not executable / wrong ABI | `file proot`, `chmod +x` |
| `bash: not found` | rootfs extracted at the wrong depth (nested dir) | `ls rootfs/bin/bash` |
| node runs but `openchamber` missing | openchamber layer not applied, or PATH unset | `command -v openchamber` |
| server starts then dies | missing `/root` bind or read-only path | check `-b` mounts, `ls -ld /root` |
| `EADDRINUSE` | previous agent still alive | kill by port, then restart |
| terminal opens but no output | pty missing (`libtermux` substitute) | test `bash -c 'echo hi'` without pty first |
| apt fails | DNS/network inside proot | `cat /etc/resolv.conf`, try `ping 1.1.1.1` |
| huge storage use | rootfs re-extracted per launch | ensure extraction is idempotent (marker file) |

## Notes for this build environment

- No Android device and no `proot` here; rootfs work is **code + review only**. Do not claim a
  rootfs boot was verified on-device unless the user reports it.
- The layer URLs live in `opencode5.json` and must be pinned with hashes in the app; do not fetch
  "latest" at runtime.
- A local copy of the built web UI is at `/tmp/opencode/ocweb` (54 MB) if the openchamber layer ever
  needs to be regenerated.
