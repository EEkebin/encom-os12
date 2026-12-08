#!/usr/bin/python3
"""ENCOM OS-12 terminal interface."""

import argparse
import os
import select
import shutil
import subprocess
import sys
import time
from pathlib import Path

from .touch import Touch, console_name, detected_screens


def console(win, args, tty):
    import curses
    from .display import Display, geometry
    windows = os.name == "nt"
    if windows:
        from .windows import Shell
    else:
        from .terminal import Shell

    curses.raw()
    curses.noecho()
    try:
        curses.curs_set(0)
    except curses.error:
        pass
    if hasattr(curses, "set_escdelay"):
        curses.set_escdelay(35)
    win.keypad(True)
    win.nodelay(True)
    curses.mouseinterval(0)
    curses.mousemask(curses.BUTTON1_PRESSED)
    view = Display(win, bool(tty) or os.environ.get("TERM") == "linux")
    touch = None
    paths = [args.touch] if args.touch else detected_screens()
    if tty and not args.no_touch:
        for path in paths:
            try:
                touch = Touch(path, args.rotate)
                break
            except (ImportError, OSError, ValueError) as error:
                if args.touch:
                    raise SystemExit(f"{path}: {error}") from error
                view.notice = f"Touch: {error}"
    rows, cols = win.getmaxyx()
    x, y, right, bottom = geometry(max(20, rows), max(60, cols))
    shell = Shell(bottom-y-2, right-x-1)
    keymap = {curses.KEY_UP:"\x1b[A", curses.KEY_DOWN:"\x1b[B", curses.KEY_RIGHT:"\x1b[C",
              curses.KEY_LEFT:"\x1b[D", curses.KEY_BACKSPACE:"\x7f", curses.KEY_DC:"\x1b[3~",
              curses.KEY_HOME:"\x1b[H", curses.KEY_END:"\x1b[F", curses.KEY_ENTER:"\r",
              curses.KEY_PPAGE:"\x1b[5~", curses.KEY_NPAGE:"\x1b[6~", curses.KEY_IC:"\x1b[2~"}
    try:
        redraw = True
        next_clock = 0
        while True:
            if redraw or time.monotonic() >= next_clock:
                view.draw(shell)
                next_clock = time.monotonic()+1
                redraw = False
            readers = [shell.fd] if windows else [0, shell.fd]
            if touch:
                readers.append(touch.device.fd)
            writers = [shell.fd] if not windows and shell.pending else []
            ready, writable, _ = select.select(readers, writers, [], .02 if windows else .08)
            if shell.fd in ready:
                if not shell.read():
                    return
                redraw = True
            if writable:
                shell.flush()
            if touch and touch.device.fd in ready:
                try:
                    rows, cols = win.getmaxyx()
                    for x, y in touch.taps(cols, rows, tty, args.session):
                        shell.send(view.tap(x,y))
                except OSError as error:
                    view.notice = f"Touch: {error.strerror}"
                    touch.device.close()
                    touch = None
                redraw = True
            # ncurses may buffer a resize or additional decoded keys internally.
            while True:
                try:
                    key = win.get_wch()
                except curses.error:
                    break
                redraw = True
                if key == curses.KEY_MOUSE:
                    try:
                        _, x, y, _, state = curses.getmouse()
                    except curses.error:
                        continue
                    if state & curses.BUTTON1_PRESSED:
                        shell.send(view.tap(x,y))
                elif key == curses.KEY_F2:
                    view.toggle_files()
                elif key == curses.KEY_RESIZE:
                    view.draw(shell)
                elif view.files:
                    view.file_key(key)
                elif isinstance(key, str):
                    shell.send("\r" if windows and key == "\n" else key)
                else:
                    shell.send(keymap.get(key,""))
    finally:
        shell.close()
        if touch:
            touch.device.close()


def multiplexer():
    if os.name != "nt":
        return shutil.which("tmux")
    installed = shutil.which("psmux")
    portable = Path(os.environ["LOCALAPPDATA"]) / "ENCOM-OS12/tools/psmux.exe"
    return installed or (str(portable) if portable.is_file() else None)


def run_terminal_command(argv):
    if os.name == "nt":
        # The calling Windows terminal must remain attached until the client exits.
        raise SystemExit(subprocess.call(argv))
    os.execvp(argv[0], argv)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--share", action="store_true", help="start or rejoin a shared session")
    mode.add_argument("--attach", action="store_true", help="join an existing shared session")
    mode.add_argument("--connect", metavar="USER@HOST", help="join the host's session using OpenSSH")
    p.add_argument("--view-only", action="store_true", help="read-only attachment with --attach or --connect")
    p.add_argument("--session", action="store_true", help=argparse.SUPPRESS)
    p.add_argument("--touch", metavar="DEVICE", help="use this Linux touchscreen event device")
    p.add_argument("--no-touch", action="store_true", help="use only terminal input")
    p.add_argument("--list-touch", action="store_true", help="list touchscreens detected by udev")
    p.add_argument("--rotate", type=int, choices=(0,90,180,270), default=0,
                   help="rotate touch coordinates clockwise in degrees")
    args = p.parse_args()
    if args.view_only and not (args.attach or args.connect):
        p.error("--view-only requires --attach or --connect")
    if args.list_touch:
        print("\n".join(detected_screens()) or "No udev touchscreen found.")
        return
    if not sys.stdin.isatty() or not sys.stdout.isatty():
        p.exit(2,"ENCOM needs an interactive terminal. For SSH, use ssh -t.\n")
    if (os.name == "nt" or os.environ.get("SSH_TTY")) and os.environ.get("TERM", "") in ("", "dumb"):
        # OpenSSH for Windows can allocate a VT-capable console without naming it.
        os.environ["TERM"] = "xterm-256color"
    if args.connect:
        ssh = shutil.which("ssh")
        if not ssh:
            p.exit(2, "Install the OpenSSH client to connect.\n")
        cmd = [ssh, "-t", "--", args.connect, "encom-os12", "--attach"]
        if args.view_only:
            cmd.append("--view-only")
        run_terminal_command(cmd)
    tty = os.environ.get("ENCOM_LOCAL_VT") if args.session else console_name()
    if args.touch and not tty:
        p.exit(2,"Start on a Linux virtual console to use a physical event device.\n")
    if args.share or args.attach:
        mux = multiplexer()
        if not mux:
            p.exit(2, "Install psmux on Windows or tmux on macOS/Linux to share a session.\n")
        base = Path(__file__).resolve()
        cmd = [mux, "-L", "encom"]
        if args.attach:
            cmd += ["attach", "-r"] if args.view_only else ["attach", "-f", "ignore-size"]
            run_terminal_command(cmd + ["-t", "os12"])
        cmd += ["-f", str(base.with_name("tmux.conf")), "new-session", "-A", "-s", "os12"]
        if tty:
            cmd += ["-e", f"ENCOM_LOCAL_VT={tty}"]
        launcher = base.parent.parent / "encom-os12"
        child = [sys.executable, str(launcher)] if launcher.is_file() else [sys.executable, "-m", "encom_console"]
        child += ["--session", "--rotate", str(args.rotate)]
        if args.touch:
            child.extend(["--touch",args.touch])
        if args.no_touch:
            child.append("--no-touch")
        cmd.extend([subprocess.list2cmdline(child)] if os.name == "nt" else child)
        run_terminal_command(cmd)
    try:
        import curses
        curses.wrapper(console, args, tty)
    except ModuleNotFoundError as error:
        p.exit(2,f"Missing {error.name}. Install the dependencies listed in README.md.\n")


if __name__ == "__main__":
    main()
