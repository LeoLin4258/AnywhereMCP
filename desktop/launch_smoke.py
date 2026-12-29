"""Open the desktop window under Xvfb and confirm the app stays alive.

Run with xvfb-run (and a session bus when available). Uses xwininfo from
x11-utils to look for the AnywhereMCP window. Does not spawn a gateway: the
AMCP_DESKTOP_BIN override points at a missing path so discovery stops early.
"""

import os
import pathlib
import subprocess
import sys
import tempfile
import time

binary = pathlib.Path(sys.argv[1]).resolve()
if not binary.is_file():
    raise SystemExit(f"desktop binary missing: {binary}")

with tempfile.TemporaryDirectory() as tmp:
    root = pathlib.Path(tmp)
    workspace = root / "workspace"
    state = root / "state"
    workspace.mkdir()
    state.mkdir()
    (state / "config.toml").write_text(
        f'workspace = "{workspace.as_posix()}"\nadmin_port = 18932\nmcp_port = 18931\n'
    )
    (state / "admin.key").write_text("a" * 64)
    if os.name != "nt":
        os.chmod(state / "admin.key", 0o600)
    env = {
        **os.environ,
        "AMCP_HOME": str(state),
        "AMCP_DESKTOP_BIN": str(root / "no-gateway-binary"),
        "WEBKIT_DISABLE_COMPOSITING_MODE": "1",
        "WEBKIT_DISABLE_DMABUF_RENDERER": "1",
    }
    started = time.monotonic()
    proc = subprocess.Popen(
        [str(binary)],
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    try:
        deadline = time.monotonic() + 25
        tree = ""
        while time.monotonic() < deadline:
            code = proc.poll()
            if code is not None:
                out = proc.stdout.read() if proc.stdout else ""
                raise SystemExit(f"desktop exited early with {code}: {out[-2000:]}")
            info = subprocess.run(
                ["xwininfo", "-root", "-tree"],
                capture_output=True,
                text=True,
                env=env,
                timeout=5,
            )
            tree = info.stdout
            if "AnywhereMCP" in tree:
                elapsed = time.monotonic() - started
                rss_kib = None
                try:
                    status = pathlib.Path(f"/proc/{proc.pid}/status").read_text()
                    for line in status.splitlines():
                        if line.startswith("VmRSS:"):
                            rss_kib = int(line.split()[1])
                            break
                except OSError:
                    pass
                print(
                    f"Desktop window opened in {elapsed:.2f}s, idle RSS {rss_kib} KiB"
                )
                break
            time.sleep(0.4)
        else:
            raise SystemExit(f"no AnywhereMCP window appeared: {tree[-2000:]}")
        time.sleep(1)
        assert proc.poll() is None, "desktop exited after opening its window"
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()
