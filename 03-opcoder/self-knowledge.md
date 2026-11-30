# Can OPcoder see inside itself?

Short answer: **partly, and the missing part is fixable — that is what this repository is for.**

## What the app can already see, from inside

The agent in OPcoder is a real OpenCode process with a shell inside a proot Ubuntu. From there it
can honestly inspect **its own runtime**:

- its filesystem: `/root`, `/root/workspace`, `/root/chat`, the config under `/root/.config/opencode`
- its processes: `openchamber`, `opencode`, `node`, and their logs (`filesDir/agent.log`)
- its network: the local server port, the MCP servers it spawned
- its workspace files: the project the user is working on

This is the same kind of access the build-machine agent has, one layer lower in the stack.

## What it cannot see

- **The APK's own internals.** The Android package, its resources and the native Kotlin code are
  not mounted inside proot. The agent cannot decompile the app that is running it.
- **The Android UI layer.** WebView DOM yes; native screens (hub, settings, browser pane) no.
- **The source repository**, unless someone clones it into the workspace.

## So we give it eyes

Design, in three parts, none of which requires the app to reverse engineer itself:

1. **A knowledge repo it can clone.** `abdullah959/opcoder-knowledge` is public, so no token is
   needed. At agent start, `AgentService` ensures `/root/.opcoder/knowledge` is a shallow clone and
   fast-forwards it when the network allows, with a short timeout so a bad network cannot block
   startup.
2. **A pointer the agent cannot miss.** A short block in the runtime's global instructions
   (`/root/.config/opencode/AGENTS.md`) saying: the product documentation, roadmap, backlog and
   worklog live in that directory, read them before changing OPcoder, and append a worklog entry
   when a task finishes.
3. **A source checkout on demand.** The source repo is public too, so an agent that needs the
   actual Kotlin can clone it into the workspace instead of guessing.

## What this does *not* claim

It does not make OPcoder omniscient about itself. It makes the product's documentation and history
readable from inside the product, which is the useful half of "seeing itself" and the half that
survives upgrades. Real introspection of the APK remains a job for REA on a build machine.
