---
name: opcoder-project
description: Master context for the OPcoder Android app (package app.opcoder) — a faithful rebuild of the OpenCode/OpenChamber mobile app with all Pro features always on. Use whenever working on OPcoder source, build, branding, Pro gating, providers, skills, MCP, or deciding what belongs in the clone.
---

# OPcoder — project master context

Read this before touching OPcoder code. It replaces re-reading the 129 KB reconstruction
blueprint for everyday work; the blueprint stays the deep reference.

Source of truth (read-only reference):

- `/tmp/opencode/OPENCODE_APP_RECONSTRUCTION_BLUEPRINT.md` — full 14-section spec
- `/tmp/opencode/UI-COPY-DECK.md` — 811 exact UI strings
- `/tmp/opencode/UI-RESOURCE-APPENDIX.md` — colours, styles, drawables, layouts
- `/tmp/opencode/opencode5.json` — runtime versions, layer hashes/URLs
- `/tmp/opencode/OPcoder-branding/` — logo assets (after cleanup, verify it still exists)

A future session may find these gone (they live in /tmp). If missing, ask the user for the repo copy —
the same files are pushed to the private GitHub repo under `docs/`.

## What OPcoder is

An Android app that runs a full OpenCode + OpenChamber agent stack on the phone:

1. a native Kotlin shell (installer, agent service, WebView, file/terminal bridge)
2. an Ubuntu rootfs inside app-private storage, executed with `proot`
3. inside it: Node 22 + `@openchamber/web` 2.1.0 + the `opencode` CLI
4. the WebView points at `http://127.0.0.1:<port>/` — the real chat UI

The UI is **not** reimplemented. `@openchamber/web@2.1.0` (MIT) is vendored as-is. Only the
native shell and the Pro logic are ours.

## Hard rules

- **Never patch or repackage the official Play Store app.** Build our own APK from source.
- Pro is **always ON** in OPcoder. There is no purchase flow, no billing screen, no HMAC
  entitlement check, no TTL expiry. `isPro` is a constant `true` at the gate.
- Paid AI models still need the **user's own API key**. "Pro unlocked" removes the lock, it does
  not supply credits. Free default stays `opencode/big-pickle`.
- Keep `minSdk 32`, `targetSdk 36`, `compileSdk 36`, `arm64-v8a` only.
- Keep `cleartextTrafficPermitted="true"` — the WebView talks to localhost HTTP.
- Never commit keystores, tokens, API keys, or `local.properties`.

## Identity

| Item | Value |
|---|---|
| App name | `OPcoder` |
| Package / applicationId | `app.opcoder` |
| Accent (chat UI) | `#da7c47` (original orange — do not change) |
| Gold (brand) | `#EDB449`, gradient `#F8D07A → #EDB449 → #B87A22` |
| Background | `#151313` / `#0B0B0B` |
| Surface | `#1C1B1A` |
| Theme | `openchamber-dark` |

Newer Android versions may require an `applicationId` that differs from the Kotlin namespace; the
namespace may stay `app.opcoder` and that is fine.

## Pro feature matrix (all unlocked)

| # | Feature | Runtime dependency |
|---|---|---|
| 1 | Ubuntu full terminal (bash, apt, python, node, git) | rootfs + `proot` + pty |
| 2 | Cloudflare tunnel (public URL) | `cloudflared` binary in rootfs |
| 3 | SSH remote access | `openssh-server` (Lite layer) |
| 4 | Custom web console password | `openchamber serve --ui-password` |
| 5 | All models selectable | the model gate returns true always |
| 6 | Black-gold icon/theme | our own icon set |

Free-tier rule from the original (for reference only): only `opencode/big-pickle`. We delete the
gate, we do not fake it.

## Native shell shape

Order of work (each step independently testable):

1. theme + resources
2. prefs layer (`opcoder_prefs`)
3. `InstallerService` — download layers, verify sha256+md5, extract 7z
4. `AgentService` — proot exec + `/health` poll + foreground notification + wake lock
5. `MainActivity` state machine — splash → install → start → auth → WebView
6. WebView + session cookie injection
7. JS bridge (`@JavascriptInterface`, token-checked)
8. hub sheet, settings, files, terminal
9. Pro UI (badges hidden, no upgrade CTA)

## Storage layout

```
filesDir/rootfs/         ubuntu base + overlays (rank order)
filesDir/root_home/      bind-mounted to /root  (chats, config, workspace)
filesDir/workspace/      bind-mounted to /root/workspace
filesDir/web_ui_config/  settings.json mirror
cacheDir/captures/       camera
```

## Pre-seeded config inside `root_home/.config/opencode/`

Ship these so the app works on first launch:

- `opencode.json` with `mcp.servers` = context7 (remote), playwright (local), rea if present
- `skills/` — the skills the user expects (see repo `skills/`)
- provider entries are added by the user; never pre-seed someone else's API key

## Related skills

`android-apk-release` (build + signing + Actions), `opcoder-ui` (brand/copy/verification),
`proot-rootfs` (layer stack + proot debugging).
