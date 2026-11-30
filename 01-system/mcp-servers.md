# MCP servers

Ten servers are configured. Environment values are **named only** — no secret is stored in this
repository.

| Server | Type | Command / URL | What it is for |
| --- | --- | --- | --- |
| `github` | local | `mcp-server-github` | issues, pull requests, commits, code search, comments. Reads the token from `GITHUB_PERSONAL_ACCESS_TOKEN` |
| `filesystem` | local | `mcp-server-filesystem /root/workspace /root/chat /tmp/opencode` | file access outside the shell sandbox |
| `rea` | local | `node .../rea-agents/scripts/rea.mjs mcp` | reverse engineering: APKs, native binaries, managed code, browser pages, runtimes (229 tools) |
| `playwright` | local | `playwright-mcp --isolated --headless --no-sandbox --browser chromium` | drive a headless Chromium and inspect a web UI |
| `context7` | remote | `https://mcp.context7.com/mcp` | up-to-date library documentation |
| `figma` | remote | `https://mcp.figma.com/mcp` | Figma files |
| `shadcn` | local | `npx -y shadcn@latest mcp` | component registry, project audit |
| `memory` | local | `mcp-server-memory` | knowledge-graph scratch memory |
| `sequential-thinking` | local | `mcp-server-sequential-thinking` | structured multi-step reasoning |
| `everything` | local | `mcp-server-everything` | test/demo server (echo, images, resources) |

## Notes

- `rea` is the reason APK analysis is possible at all: it opens a shipped artifact and answers
  questions about resources, manifest, code and native libraries without a full decompiler.
- `github` is the only server with a secret, and the secret lives in the harness environment, not
  in a file that is ever committed.
- `playwright` runs headless with `--no-sandbox` because the build machine is itself a container.
