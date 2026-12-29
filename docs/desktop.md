# Share a virtual desktop

The optional Linux worker opens one application on a dedicated Xvfb display.
It never attaches to the screen you are using. This isolates the display and
the temporary home directory. **The application still runs with the gateway
user's file and network permissions.** Use an unprivileged test account and
a program you trust. Avoid browsers signed in to personal accounts.

## Start with a sample window

Install Xvfb, xmessage (Debian packages `xvfb` and `x11-utils`) and a
Python 3.12 virtual environment with `python-xlib`. The worker
must be on a trusted path outside the agent workspace. In the private state
directory, create `desktop.toml` with the actual paths on your host.

```toml
python = "/opt/desk/bin/python"
worker = "/opt/anywheremcp/sdk/examples/desktop.py"
program = "/usr/bin/xmessage"
args = ["-geometry", "600x280+60+100", "A sample window"]
```

1. Restart the gateway. In the desktop console open **Settings** and select
   **Start desktop**. Confirm that the preview shows the expected application.
   You have control initially.
2. Click the preview or use the key buttons. **Save PNG** downloads the
   current frame to your device. Treat screenshots like workspace data.
3. To share, set `desktop` to **Ask** in **Policies**. Issue a dedicated agent
   token with `--write --tool desktop --minutes 5`. Select **Share with agents**
   and give that client the displayed session ID.
4. Keep the tab and preview visible. Each action needs a live owner preview.
   **Take over** rotates the session ID immediately. A five-second gap in
   preview updates also invalidates a shared ID. After returning, wait for a
   fresh preview, check the window and explicitly share again if needed.
5. **Stop desktop** closes the worker. Close sessions when finished. A hidden
   tab stops the preview and agent input, but the application may stay open.

## MCP actions

Send the `desktop` tool one action at a time. All values are strings.
Replace `SESSION` with the current 24-character ID. A request set to Ask
must be resumed after local approval. A capture returns a base64 PNG.

```json
{"session":"SESSION","action":"capture"}
```
```json
{"session":"SESSION","action":"click","x":"125","y":"203"}
```
```json
{"session":"SESSION","action":"key","key":"Tab"}
```

The display is 960 by 600. The top-left pixel is `0,0`. Keys are `Tab`,
`Return`, `Escape`, the four arrow directions (`Up`, `Down`, `Left`, `Right`)
and `space`. Arbitrary text, shortcuts and clipboard access are unavailable.

## Owner console

The owner console is the Tauri desktop app in `desktop/`. On Linux, the
gateway also exposes the virtual desktop under **Settings**. The gateway no
longer serves a browser console, PWA manifest, service worker or Python tray
(D2). On a phone or headless server, administer through the CLI, the loopback
owner API or messaging approval buttons. Do not publish the owner port.
