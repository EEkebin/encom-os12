"""Single-finger input on a foreground Linux virtual console."""

import glob
import os
import re
import subprocess
import sys
from pathlib import Path


def console_name():
    if sys.platform != "linux":
        return None
    name = os.ttyname(0) if os.isatty(0) else ""
    return Path(name).name if re.fullmatch(r"/dev/tty[1-9][0-9]*", name) else None


def detected_screens():
    for path in sorted(glob.glob("/dev/input/event*")):
        try:
            device = os.stat(path).st_rdev
            record = Path(f"/run/udev/data/c{os.major(device)}:{os.minor(device)}")
            if "E:ID_INPUT_TOUCHSCREEN=1" in record.read_text().splitlines():
                yield path
        except OSError:
            continue


class Touch:
    def __init__(self, path, rotation):
        from evdev import InputDevice, ecodes

        self.codes = ecodes
        self.device = InputDevice(path)
        try:
            self.x_axis = self.device.absinfo(ecodes.ABS_X)
            self.y_axis = self.device.absinfo(ecodes.ABS_Y)
            keys = self.device.capabilities(absinfo=False).get(ecodes.EV_KEY, [])
            if (ecodes.BTN_TOUCH not in keys or not self.x_axis or not self.y_axis
                    or self.x_axis.max <= self.x_axis.min or self.y_axis.max <= self.y_axis.min):
                raise ValueError("Screen needs BTN_TOUCH and primary X/Y axes")
        except BaseException:
            self.device.close()
            raise
        self.rotation = rotation
        self.x, self.y = self.x_axis.value, self.y_axis.value
        self.pressed = False
        self.dropped = False

    def decode(self, event):
        c = self.codes
        if event.type == c.EV_SYN and event.code == c.SYN_DROPPED:
            self.dropped = True
            self.pressed = False
        elif event.type == c.EV_SYN and event.code == c.SYN_REPORT:
            if self.dropped:
                self.x = self.device.absinfo(c.ABS_X).value
                self.y = self.device.absinfo(c.ABS_Y).value
                self.dropped = False
            elif self.pressed:
                self.pressed = False
                x = (self.x - self.x_axis.min) / (self.x_axis.max - self.x_axis.min)
                y = (self.y - self.y_axis.min) / (self.y_axis.max - self.y_axis.min)
                return {0: (x, y), 90: (1-y, x), 180: (1-x, 1-y), 270: (y, 1-x)}[self.rotation]
        elif not self.dropped:
            if event.type == c.EV_ABS and event.code == c.ABS_X:
                self.x = event.value
            elif event.type == c.EV_ABS and event.code == c.ABS_Y:
                self.y = event.value
            elif event.type == c.EV_KEY and event.code == c.BTN_TOUCH:
                self.pressed = event.value == 1

    def taps(self, cols, rows, tty, shared):
        try:
            events = list(self.device.read())
        except BlockingIOError:
            return []
        taps = []
        for event in events:
            point = self.decode(event)
            if point:
                x, y = point
                taps.append((min(cols-1, max(0, int(x*cols))),
                             min(rows-1, max(0, int(y*rows)))))
        if not taps or Path("/sys/class/tty/tty0/active").read_text().strip() != tty:
            return []
        if shared:
            # Only dispatch when this entire pane occupies the physical screen.
            fmt = "#{client_tty} #{pane_id} #{client_width} #{client_height} #{pane_in_mode} #{client_readonly} #{client_key_table}"
            clients = subprocess.run(["tmux", "list-clients", "-F", fmt],
                                     capture_output=True, text=True)
            expected = f"/dev/{tty} {os.environ['TMUX_PANE']} {cols} {rows} 0 0 root"
            return taps if expected in clients.stdout.splitlines() else []
        return taps if os.tcgetpgrp(0) == os.getpgrp() else []
