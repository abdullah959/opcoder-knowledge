# The phone and Termux

One phone, two Linux environments. They are not the same machine and they do not share a home
directory.

| | OPcoder's runtime | Termux |
|---|---|---|
| What it is | proot Ubuntu 24.04, started by `AgentService` | a real Android app with its own Linux |
| Where | app-private storage, bound to `/root` | `/data/data/com.termux/files/home` |
| User | `root` (faked by proot) | `u0_a410` |
| Has | node 22, opencode CLI, openchamber, git | OmniRoute, zen-proxy, sshd, helper scripts |
| Home | `/root` | `/data/data/com.termux/files/home` |

## A. From the build machine to Termux (how the assistant does it today)

The phone is reached over the LAN with a key. Nothing is installed on the phone for this.

```bash
/root/bin/phone 'uname -a'                    # run one command in Termux
/root/bin/phone 'pm2 list'                    # OmniRoute / zen-proxy status
/root/bin/phone 'cat ~/start-omniroute.sh'
/root/bin/phone 'ifconfig wlan0 | grep "inet "'  # current LAN IP
```

What that helper is:

| Piece | Value |
|---|---|
| Target | `/root/.phone-target`, format `user@host:port` — currently `u0_a410@192.168.32.13:8022` |
| Key | `/root/.ssh/termux_ed25519` (build machine only — **never** in a repository) |
| Port | `8022` (Termux `sshd` default) |
| Options | `BatchMode=yes`, `ConnectTimeout=8`, host key checking off for this host |

Raw equivalent, for a copy or a tunnel:

```bash
ssh -i /root/.ssh/termux_ed25519 -p 8022 u0_a410@<lan-ip> 'command'
scp -i /root/.ssh/termux_ed25519 -P 8022 file u0_a410@<lan-ip>:~/
ssh -i /root/.ssh/termux_ed25519 -p 8022 -N -L 8790:127.0.0.1:8787 u0_a410@<lan-ip>
```

The last one is how the `zenfree` provider on the build machine reaches zen-proxy in Termux.

## B. From inside OPcoder to Termux (same phone)

proot does not create a network namespace, so `127.0.0.1` from the app **is** the phone's loopback:

```bash
ssh -p 8022 u0_a410@127.0.0.1 'echo ok'
```

Requirements:

1. Termux `sshd` is running: the user opens Termux and types `sshd` (or installs Termux:Boot so it
   starts on boot).
2. The app's key is in Termux: `~/.ssh/authorized_keys` on the Termux side.
3. `openssh-client` exists in the proot rootfs (`ssh -V`).

Inside OPcoder the useful targets are:

| Service | Port | Note |
|---|---|---|
| OmniRoute | `20128` | must start with `DATA_DIR=.../rootfs/root/.omniroute`, or the route list is empty |
| zen-proxy | `8787` | bun + pm2, 10 free models |
| sshd | `8022` | Termux itself |

## C. When it does not connect

| Symptom | Cause | Fix |
|---|---|---|
| `Connection timed out` | LAN IP changed (new Wi-Fi), phone asleep, or different network | ask the user to open Termux and run `ifconfig wlan0`; update `/root/.phone-target` |
| `Connection refused` | `sshd` is not running (it does not survive a reboot) | user runs `sshd` in Termux |
| `Permission denied (publickey)` | key not in Termux's `~/.ssh/authorized_keys` | append `/root/.ssh/termux_ed25519.pub` (from the build machine) to it |
| works on phone, not from machine | phone on mobile data, or AP isolation on the router | same Wi-Fi, no client isolation |
| `ssh: command not found` in the app | rootfs layer without openssh-client | `apt-get install -y openssh-client` inside proot |

## D. Rules

- The private key never leaves `/root/.ssh` on the build machine. Not in this repo, not in chat.
- `sshd` stays on the LAN. Never port-forward 8022 to the internet.
- Do not change the Termux user or port without updating `/root/.phone-target` and this file.
- A phone that cannot be reached is a fact to report, not something to work around by guessing.
