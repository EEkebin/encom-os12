"""Exercise two real terminal clients against an installed console in isolation."""

import os
import platform
import subprocess
import tempfile
import time


def main():
    with tempfile.TemporaryDirectory() as tmp:
        env = dict(os.environ, TMUX_TMPDIR=tmp, SHELL="/bin/sh", LANG="en_US.UTF-8")
        env.pop("TMUX", None)

        def tmux(*args, server="test", check=True):
            return subprocess.run(["tmux", "-L", server, *args], env=env, text=True,
                                  capture_output=True, check=check).stdout

        def wait_for(session, needle):
            for _ in range(100):
                screen = tmux("capture-pane", "-pt", session)
                if needle in screen:
                    return
                time.sleep(.05)
            raise AssertionError(f"Missing {needle!r} in {session}:\n{screen}")

        try:
            tmux("new", "-d", "-x", "145", "-y", "40", "-s", "host", "encom-os12", "--share")
            title = "ENCOM MACOS CONSOLE" if platform.system() == "Darwin" else "ENCOM LINUX CONSOLE"
            wait_for("host", title)
            tmux("new", "-d", "-x", "145", "-y", "40", "-s", "viewer",
                 "encom-os12", "--attach", "--view-only")
            wait_for("viewer", title)
            tmux("send-keys", "-t", "viewer", "echo UNEXPECTED-INPUT", "Enter")
            tmux("send-keys", "-t", "host", "echo ENCOM-$((6*7))", "Enter")
            wait_for("viewer", "ENCOM-42")
            assert "UNEXPECTED-INPUT" not in tmux("capture-pane", "-pt", "host")
            tmux("send-keys", "-t", "host", "F2")
            wait_for("viewer", "PREV")
            print(f"{platform.system()}: shell, shared output, file index and view-only input passed")
        finally:
            for server in ("test", "encom"):
                tmux("kill-server", server=server, check=False)


if __name__ == "__main__":
    main()
