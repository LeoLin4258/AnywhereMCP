"""Headless smoke check for the desktop binary: load a disposable state dir.

Uses the binary's --desktop-check mode so CI can validate config and owner-key
loading on Windows, macOS and Linux without opening a window.
"""

import json
import os
import pathlib
import subprocess
import sys
import tempfile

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
    env = {**os.environ, "AMCP_HOME": str(state)}

    def check():
        return subprocess.run(
            [str(binary), "--desktop-check"],
            capture_output=True,
            text=True,
            env=env,
            timeout=30,
        )

    valid = check()
    assert valid.returncode == 0, valid.stderr or valid.stdout
    report = json.loads(valid.stdout)
    assert report["ready"] is True, report
    assert report["admin_port"] == 18932 and report["mcp_port"] == 18931, report
    assert pathlib.Path(report["home"]) == state, report

    (state / "admin.key").write_text("not-a-valid-key")
    invalid = check()
    assert invalid.returncode != 0, invalid.stdout
    report = json.loads(invalid.stdout)
    assert report["ready"] is False, report
    assert "admin.key" in (report.get("error") or ""), report

    (state / "admin.key").unlink()
    missing = check()
    assert missing.returncode != 0, missing.stdout
    report = json.loads(missing.stdout)
    assert report["ready"] is False, report
    assert "admin.key" in (report.get("error") or ""), report

print("desktop smoke passed")
