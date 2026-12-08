"""Windows ConPTY shell. The reader socket can be polled with Winsock select."""

import shutil
from pathlib import Path

import pyte
from winpty import PtyProcess


class Shell:
    def __init__(self, rows, cols):
        executable = shutil.which("pwsh") or shutil.which("powershell") or "cmd.exe"
        self.name = Path(executable).stem
        argv = [executable] if self.name.lower() == "cmd" else [executable, "-NoLogo"]
        self.process = PtyProcess.spawn(argv, dimensions=(rows, cols))
        self.fd = self.process.fileno()
        self.screen = pyte.Screen(cols, rows)
        self.screen.write_process_input = self.send
        self.stream = pyte.Stream(self.screen)

    def resize(self, rows, cols):
        if (rows, cols) != (self.screen.lines, self.screen.columns):
            self.screen.resize(lines=rows, columns=cols)
            self.process.setwinsize(rows, cols)

    def read(self):
        try:
            self.stream.feed(self.process.read(65536))
            return True
        except EOFError:
            return False

    def send(self, data):
        if data:
            self.process.write(data)

    def close(self):
        self.process.close(force=True)
