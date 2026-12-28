# Desktop app foundation

Tauri v2 shell in `desktop/src-tauri` wraps the Svelte console built in
`web/dist`. It is a separate Cargo workspace so root builds and the 5-OS Checks
matrix stay unchanged.

Current status: engineering foundation. The UI still renders the existing
Svelte console until the approved Figma frames are ported; the browser console,
PWA and Python tray are still present until D2 lands. The desktop workflow
builds unsigned binaries and runs a headless check, not a signed installer.

## Behaviour

- Reads `config.toml` (`admin_port`, `mcp_port`) and `admin.key` (64 hex) in
  Rust. The state directory is `AMCP_HOME` or `~/.anywheremcp`. The owner key
  stays in the Rust process and is never sent to the webview or IPC payloads.
- Frontend calls `desktop_status` and `owner_request` through Tauri invoke.
  `owner_request` accepts `[a-z0-9_]{1,48}` operation names and posts to the
  loopback owner API with the owner key. 401 and error bodies map to readable
  messages.
- If the owner API is not listening, the app looks for the gateway binary in
  `AMCP_DESKTOP_BIN`, next to the desktop executable, or on `PATH`. It spawns
  `anywheremcp --home <home> start --no-dashboard` without a shell, with a
  cleared environment plus `AMCP_HOME`, `PATH`, `HOME`/`USERPROFILE` and
  `SYSTEMROOT`. A spawned gateway is stopped on tray Quit; an already running
  gateway is left alone.
- Tray menu: Open console, Pause access, Resume access, Kill switch, Quit.
  Closing the window hides it and keeps the app in the tray.
- `--desktop-check` prints JSON status and exits 0 when config and owner key
  are valid, 1 otherwise. It does not open a window or spawn a gateway.

## Build

Prerequisites: Node 24, Rust stable, and the Tauri system libraries for your OS
(see `.github/workflows/desktop.yml` for the Ubuntu packages).

```sh
npm ci --prefix web
npm run build --prefix web
cargo fmt --manifest-path desktop/src-tauri/Cargo.toml -- --check
cargo clippy --manifest-path desktop/src-tauri/Cargo.toml --all-targets --locked -- -D warnings
cargo build --release --manifest-path desktop/src-tauri/Cargo.toml --locked
python desktop/smoke.py desktop/src-tauri/target/release/anywheremcp-desktop
```

The binary is `anywheremcp-desktop.exe` on Windows. `desktop/smoke.py` creates
disposable state, checks valid loading, rejects an invalid key, and rejects a
missing key.

## Still open

- Port the approved Figma frames into the desktop frontend after D8 approval.
- Remove the browser console, PWA and Python tray in D2, and update tests.
- Signed installers/bundles, an open-window launch smoke on all three OSes,
  a real tray test replacing `tests/tray.py`, startup/idle-RAM evaluation and
  D10 sign-off.
