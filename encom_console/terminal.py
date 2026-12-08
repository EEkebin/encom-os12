"""A login user's interactive shell, sized to the console's inset window."""

import errno
import fcntl
import os
import pty
import pwd
import struct
import termios
from pathlib import Path

import pyte


def winsize(fd, rows, columns):
    fcntl.ioctl(fd, termios.TIOCSWINSZ, struct.pack("HHHH", rows, columns, 0, 0))


class ShellScreen(pyte.Screen):
    def write_process_input(self, data):
        self.reply(data)


class Shell:
    def __init__(self, rows, cols):
        self.screen = ShellScreen(cols, rows)
        self.stream = pyte.ByteStream(self.screen)
        self.pid, self.fd = pty.fork()
        if self.pid == 0:
            try:
                winsize(0, rows, cols)
                os.environ["TERM"] = "vt100"
                shell = os.environ.get("SHELL") or pwd.getpwuid(os.getuid()).pw_shell or "/bin/sh"
                os.execl(shell, shell, "-i")
            except OSError as error:
                os.write(2, f"{error}\r\n".encode())
                os._exit(126)
        self.pending = bytearray()
        self.name = os.path.basename(os.environ.get("SHELL") or pwd.getpwuid(os.getuid()).pw_shell or "/bin/sh")
        self.screen.reply = self.send
        os.set_blocking(self.fd, False)
        # The film opens on a device listing. Show this host's real TTY entries.
        devices = sorted(Path("/sys/class/tty").glob("tty[0-9]*"),
                         key=lambda entry: int(entry.name[3:]) if entry.name[3:].isdigit() else -1)
        for entry in devices[:min(19, max(1, rows-3))][::-1]:
            self.stream.feed((str(entry.resolve()) + "\r\n").encode())

    def resize(self, rows, cols):
        if (rows, cols) != (self.screen.lines, self.screen.columns):
            self.screen.resize(lines=rows, columns=cols)
            winsize(self.fd, rows, cols)

    def read(self):
        try:
            data = os.read(self.fd, 65536)
        except BlockingIOError:
            return True
        except OSError as error:
            if error.errno == errno.EIO:
                return False
            raise
        self.stream.feed(data)
        return bool(data)

    def send(self, data):
        self.pending.extend(data.encode())

    def flush(self):
        try:
            written = os.write(self.fd, self.pending)
        except BlockingIOError:
            return
        del self.pending[:written]

    def close(self):
        os.close(self.fd)
        os.waitpid(self.pid, os.WNOHANG)
