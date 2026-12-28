# Deployment matrix

One place to see every supported path, its status, and what changes in
v2.0.0. Rule: nothing is removed without explicit approval; superseded paths
keep working until their replacement ships and are labelled here.
Source-build compatibility vs binary packaging are kept separate
(`COMPATIBILITY.md`).

## Current paths (v1.x)

| Path | Platform | Status | Where |
| --- | --- | --- | --- |
| One-line Linux installer (SHA256 verified, rollback) | Linux x86-64, glibc ≥ 2.39 | current, recommended Linux install; verified against v1.0.0 | `packaging/install-web.sh`, `README.md` |
| Offline bundle + `install.sh` (install/rollback, SHA256) | Linux x86-64, glibc ≥ 2.39 | current; offline install and rollback | `packaging/install.sh`, `docs/linux.md` |
| systemd user service (NoNewPrivileges, UMask 0077, control-group kill) | Linux | current, always-on option | `packaging/anywheremcp.service` |
| supervisor program (stopasgroup/killasgroup) | Linux/POSIX | current alternative to systemd | `packaging/supervisor.conf` |
| Bundle builder | Linux x86-64 only | maintainer tool, not a user path | `packaging/linux.py` |
| CI artifact exe (per commit) | Windows x86-64 | current; not a signed release package yet | Checks workflow artifact `anywheremcp-windows-x86_64` |
| Build from source | macOS, Linux ARM64, others | current; CI verifies these targets | `README.md`, `COMPATIBILITY.md` |
| Installable web console (PWA manifest + service worker) | any browser | current; **superseded in v2.0.0 (D2)** by the desktop app | `web/public/manifest.webmanifest`, `web/public/sw.js` |
| Python tray shortcut | Linux with XEmbed tray | current; **superseded in v2.0.0 (D2)** by the built-in desktop tray | `sdk/examples/tray.py`, `tests/tray.py` |
| Operator-managed HTTPS proxy / third-party tunnel | any | current remote-access path; stays optional | `docs/access.md` |

## Not a deployment path

- **Docker**: there is no deployment image. Docker is used only for optional
  job isolation (`src/container.rs`, unix socket; Linux/macOS with Docker).
  Do not advertise a Docker deployment.

## Prepared but not live

| Path | Platform | Status | Where |
| --- | --- | --- | --- |
| One-line installer scripts for Windows, macOS and Linux ARM64 | Windows, macOS, Linux ARM64 | scripts resolve the latest release and verify SHA256; v1.0.0 publishes no release asset for these targets | `packaging/install-web.sh`, `packaging/install-web.ps1` |
| npm installer wrapper (`npm i -g anywheremcp`) | any with Node | wrapper and 3-OS smoke jobs green; not published because the repository has no `NPM_TOKEN` secret (#5, D5) | `npm/`, `.github/workflows/release.yml` |

## Arriving in v2.0.0 (approved 2026-12-26)

| Path | Platform | Issue |
| --- | --- | --- |
| Desktop console (Tauri v2, tray, auto-key), primary local console | Windows, macOS, Linux | #1 (D1), #9 (D9) |
| Browser-served console, PWA and Python tray removed | — | #2 (D2), breaking |

## Arriving in v2.1.0

- Built-in self-hosted reverse tunnel (`tunnel serve` on your VPS +
  `tunnel connect` from the gateway), no mandatory third party — #13 (T1).

## Platform notes

- Current release: v1.0.0 publishes only the Linux x86-64 offline bundle and
  source zip. The release workflow defines assets for the other targets for
  future tags; build from source today.
- State directory: on Unix, `init` creates it as 0700 and writes
  `config.toml` and `admin.key` as 0600; startup tightens the directory and
  those files plus `service.env`. On Windows protect
  `%USERPROFILE%\.anywheremcp` with NTFS ACLs (hardening helper is P0 backlog).
- Headless/VPS administration after v2.0.0: use the CLI where it covers the
  task or call the loopback owner API directly; phone approvals via
  Telegram/WhatsApp/webhook/ntfy unchanged.
- Current paths are verified by the Checks matrix, the install smoke job,
  the dedicated tests (`tests/service.py`, `tests/installable.py`,
  `tests/tray.py`) or a linked run; prepared and planned rows are labelled
  and prove themselves through their linked gates (D5, D9).
