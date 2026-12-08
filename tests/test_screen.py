import unittest

import pyte

from encom_console.screen import ShellScreen


class TerminalQueryTest(unittest.TestCase):
    def test_cursor_position_requests_from_terminal_clients(self):
        replies = []
        screen = ShellScreen(80, 25, replies.append)
        stream = pyte.Stream(screen)
        stream.feed("\x1b[5;8H\x1b[6n\x1b[?6n")
        self.assertEqual(replies, ["\x1b[5;8R", "\x1b[?5;8R"])
