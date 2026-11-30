# OPcoder architecture

A native Android shell around the OpenCode/OpenChamber web UI, with a real Linux runtime inside.

```
MainActivity (WebView + bridges)
   |  http://127.0.0.1:<port>
   v
openchamber serve  (inside proot Ubuntu 24.04)
   |  spawns
   v
opencode CLI  (v2, Bun single-file ELF)
   |  uses
   +--> providers (OpenAI-compatible endpoints)
   +--> MCP servers (filesystem, playwright, device, …)
   +--> workspace (/root/workspace, bound to app files dir)
```

## Layers on disk

| Layer | Path | Notes |
| --- | --- | --- |
| APK | `/data/app/app.opcoder-*` | native shell only, ~13 MB |
| rootfs | app-private storage | Ubuntu 24.04, installed from 7z layers |
| proot root home | bound to `/root` | `node`, `opencode`, `openchamber`, config |
| workspace | bound to `/root/workspace` | project files, survives app updates |
| chats | `/root/chat` | OpenChamber session storage |

## Native pieces

| Component | Responsibility |
| --- | --- |
| `AgentService` | foreground service that launches proot, supervises the runtime, holds the agent alive |
| `InstallerService` | downloads and extracts the 7z layers, recreates symlinks from `xermes-layer-links/*.tsv` |
| `MainActivity` | WebView, JS bridges (`OPcoderApp`, `OPcoderHaptics`), lifecycle, notification permission |
| `BrowserSession` / `BrowserPane` | shared Chromium page in a second WebView, agent/user mode chip |
| `NativeTools` | Android-side tools exposed to the agent (device info, notifications, files) |
| `Notifications` | three channels: runtime setup, agent alive, finished turn |
| `AppWake` | partial wake lock taken only while a turn runs (30 min cap) |
| `core/haptics` | spec model, capability probe, engine, preferences, 19 interactions |
| `Ui` / `HubSheet` / screens | the native chrome: hub sheet, settings, providers, MCP, skills, files, terminal, SSH, tunnel |

## The web-side layer

`app/src/main/assets/opcoder/*.js` is injected into the official web UI. It does not reimplement
anything: it observes the DOM and calls the native bridges.

| Asset | Job |
| --- | --- |
| `agent-live.js` | the "Computer" panel: live reasoning, status, one Browser row, a small FAB |
| `haptics.js` | detects send / stop / done / error and reports turns to the app |
| `browser-mcp.js` | the browser bridge for the agent |
| `session-menu.js` | session actions in the web UI |

## Design constraints that keep biting

- The web UI is the official OpenChamber app; every selector is a guess that can break on upgrade.
- Anything injected must be idempotent (`window.__opcoderX` guard) because injection repeats.
- Android cannot be asked for a notification without `POST_NOTIFICATIONS` from API 33.
- A wake lock that is not released is a battery bug; every acquisition is time-boxed.
