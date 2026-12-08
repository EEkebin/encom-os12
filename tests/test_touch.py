import unittest
from unittest.mock import patch

try:
    from evdev import AbsInfo, InputEvent, ecodes as c
except ImportError:
    raise unittest.SkipTest("Linux evdev is unavailable")

from encom_console.touch import Touch


def event(kind, code, value=0):
    return InputEvent(0, 0, kind, code, value)


class TouchTest(unittest.TestCase):
    def setUp(self):
        factory = patch("evdev.InputDevice")
        self.device = factory.start().return_value
        self.addCleanup(factory.stop)
        self.device.absinfo.return_value = AbsInfo(10, 10, 110, 0, 0, 1)
        self.device.capabilities.return_value = {c.EV_KEY: [c.BTN_TOUCH]}
        self.touch = Touch("/dev/input/test", 0)
        self.press = event(c.EV_KEY, c.BTN_TOUCH, 1)
        self.frame = event(c.EV_SYN, c.SYN_REPORT)

    def test_press_uses_complete_frame_and_rotation(self):
        self.touch.rotation = 90
        for e in [self.press, event(c.EV_ABS, c.ABS_X, 35), event(c.EV_ABS, c.ABS_Y, 110)]:
            self.assertIsNone(self.touch.decode(e))
        self.assertEqual(self.touch.decode(self.frame), (0, .25))
        self.assertIsNone(self.touch.decode(self.frame))

    def test_dropped_frame_resyncs_before_next_tap(self):
        self.touch.decode(self.press)
        self.touch.decode(event(c.EV_SYN, c.SYN_DROPPED))
        self.touch.decode(event(c.EV_ABS, c.ABS_X, 80))
        self.assertIsNone(self.touch.decode(self.frame))
        self.touch.decode(self.press)
        self.assertEqual(self.touch.decode(self.frame), (0, 0))

    @patch("encom_console.touch.Path.read_text", return_value="tty3")
    def test_tap_on_another_virtual_console_is_ignored(self, _):
        self.device.read.return_value = [self.press, self.frame]
        self.assertEqual(self.touch.taps(80, 25, "tty2", False), [])

    @patch("encom_console.touch.os.getpgrp", return_value=5)
    @patch("encom_console.touch.os.tcgetpgrp", return_value=5)
    @patch("encom_console.touch.Path.read_text", return_value="tty2")
    def test_maximum_axes_map_to_last_visible_cell(self, *_):
        self.device.read.return_value = [
            self.press, event(c.EV_ABS,c.ABS_X,110), event(c.EV_ABS,c.ABS_Y,110), self.frame]
        self.assertEqual(self.touch.taps(80, 25, "tty2", False), [(79, 24)])
