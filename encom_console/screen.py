import pyte


class ShellScreen(pyte.Screen):
    """Reply to terminal queries through the child shell's pseudoterminal."""

    def __init__(self, columns, lines, reply):
        super().__init__(columns, lines)
        self.reply = reply

    def write_process_input(self, data):
        self.reply(data)

    def report_device_status(self, mode, private=False):
        if private and mode == 6:
            self.reply(f"\x1b[?{self.cursor.y+1};{self.cursor.x+1}R")
        elif not private:
            super().report_device_status(mode)
