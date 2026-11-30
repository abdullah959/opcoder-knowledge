# GitHub without `gh`

`gh` is a convenience wrapper. It is not how GitHub works. Every operation in this repository is
plain HTTPS plus `git`, and `git` is already inside the app's rootfs.

So: **"there is no gh" is not a blocker.** Reading needs no credential at all. Writing needs a
token — and that is GitHub's rule, not `gh`'s: `gh` without a token cannot push either.

## Read — no token, no gh

```bash
git clone --depth 1 https://github.com/abdullah959/opcoder-knowledge ~/.opcoder/knowledge
# or, with the helper that ships in this repo:
tools/kb sync
```

The repository is public on purpose, so the phone can always read it. If a clone already exists,
`git pull --ff-only` (or `kb sync`) is enough.

## Write — three honest paths

### 1. A token on the device (fully automatic)

1. GitHub → Settings → Developer settings → **Fine-grained tokens** → Generate new token.
2. Repository access: **only** `abdullah959/opcoder-knowledge`.
3. Permissions: **Contents → Read and write**. Nothing else.
4. Expiry: 90 days is plenty.
5. On the device:

```bash
mkdir -p ~/.opcoder && chmod 700 ~/.opcoder
printf '%s' 'github_pat_...' > ~/.opcoder/gh-token
chmod 600 ~/.opcoder/gh-token
tools/kb push
```

`kb push` passes the token to `git` through an askpass helper, so it never appears in the URL, in
`ps`, or in an error message. If the token is missing, `kb push` writes a patch instead and says so.

### 2. No token: publish a patch, push it elsewhere

```bash
tools/kb log "0.3.33 accent colour: ..."
tools/kb export
# -> ~/.opcoder/outbox/knowledge-YYYYmmdd-HHMMSS.patch  (+ .bundle)
```

Send that file to the build machine (the workspace is shared with it), then there:

```bash
git -C <clone> am <file>.patch && git push
```

This is the right default for the phone: the device writes history, the machine that already has a
credential publishes it. No long-lived secret has to live on the phone.

### 3. Through a small workflow (no token on device either)

A `repository_dispatch` workflow can accept a payload and commit it — but triggering it also needs
a token, so it moves the problem rather than solving it. Only worth it if several devices write.

## If someone insists on `gh`

Inside proot Ubuntu: `apt-get update && apt-get install -y gh` (needs network and the GitHub apt
repo), or download the release binary. Then `gh auth login --with-token < ~/.opcoder/gh-token`.
It works — it just adds 20 MB and a second auth path for no new capability. **Not installed here,
by choice.**

## Rules

- Never commit a token, never paste one into chat, never put one in a filename.
- One token, one repository, `Contents: read and write`, short expiry.
- Leaked token → revoke it first, then redact the file. Revoking is the fix; deleting the line is
  not.
- The private repository (`opcoder-brain`) is never pushed from the phone. It has no token there.

## Quick check

```bash
tools/kb status                     # clone? token? pending changes?
git ls-remote https://github.com/abdullah959/opcoder-knowledge refs/heads/main
```
