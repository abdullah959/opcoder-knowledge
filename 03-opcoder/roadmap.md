# Roadmap

## Shipped: 0.3.32 (versionCode 38)

- Computer panel: line-art computer FAB, lighter shadows, closes on an outside tap, one Browser row
  with its own ✕ (closing the panel leaves the browser open)
- Hub renamed to OPcoder Hub; background activity protection is a flat row with a real state, and
  its dialog carries the wake-lock switch, the two permission steps and the battery settings button
- Providers, MCP servers and Skills reachable from the hub
- A finished turn posts one notification, only when the chat is not on screen
- Haptics became a design system (19 interactions, capability-aware fallback ladder)

## Next: 0.3.33

1. **Accent colour** — an `accent_hex` preference, `Ui.ACCENT`/`Ui.ON_ACCENT` derived from it, an
   Appearance section in Settings, and `--primary/--primary-hover/--ring` injected into the web UI
   (re-inject on theme switch).
2. **Self-knowledge sync** — clone `opcoder-knowledge` into `/root/.opcoder/knowledge` at agent
   start and point the agent at it (see `self-knowledge.md`).
3. **Release notes that match the release** — the 0.3.32 notes only describe haptics; the panel and
   hub work is missing from them.

## After that

See `backlog.md`. Nothing there is promised; it is a parking lot with reasons.
