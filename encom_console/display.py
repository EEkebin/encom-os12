"""Cell geometry, live panels and the touch keyboard."""

import curses
import math
import os
import getpass
import platform
import socket
import time
from pathlib import Path


def geometry(rows, cols):
    compact = cols < 92
    x = 3 if compact else round(cols * .35)
    right = cols - 4 if compact else round(cols * .85)
    y = max(2, round(rows * .115))
    bottom = min(rows - 9, round(rows * .67))
    return x, y, right, max(y + 5, bottom)


def fingerprint(width, height, ascii_only):
    # A whorl sampled at Braille-dot resolution, with short breaks in each ridge.
    lines = []
    for row in range(height):
        line = ""
        for col in range(width):
            mask = 0
            for dx, dy, bit in ((0,0,1),(0,1,2),(0,2,4),(1,0,8),
                                (1,1,16),(1,2,32),(0,3,64),(1,3,128)):
                x = 2*(col+(dx+.5)/2)/width-1
                y = 2*(row+(dy+.5)/4)/height-1
                r = math.hypot(x+.18*math.sin(3*y), y)
                angle = math.atan2(y, x)
                if x*x+y*y < .98 and math.cos(28*r+angle) > .10 and math.sin(3*angle+9*r) < .96:
                    mask |= bit
            line += (" .:+#"[min(4, bin(mask).count("1")//2)] if ascii_only
                     else chr(0x2800+mask) if mask else " ")
        lines.append(line)
    return lines


class Display:
    def __init__(self, window, linux_font):
        self.win = window
        self.linux_font = linux_font
        self.color = 0
        self.highlight = curses.A_REVERSE
        self.dim = curses.A_DIM
        if curses.has_colors():
            curses.start_color()
            pale, faint = (153, 110) if curses.COLORS >= 256 else (curses.COLOR_WHITE, curses.COLOR_CYAN)
            curses.init_pair(1, pale, curses.COLOR_BLACK)
            curses.init_pair(2, curses.COLOR_BLACK, pale)
            curses.init_pair(3, faint, curses.COLOR_BLACK)
            self.color, self.highlight, self.dim = map(curses.color_pair, (1, 2, 3))
        self.source = Path(__file__).with_name("terminal.py").read_text(encoding="utf-8").splitlines()[13:]
        self.user = getpass.getuser()
        self.system = {"Darwin": "macOS"}.get(platform.system(), platform.system())
        self.kernel = platform.release()
        self.host = socket.gethostname()
        self.path = Path.cwd()
        self.files = False
        self.offset = 0
        self.entries = []
        self.selected = 0
        self.page_size = 1
        self.notice = ""
        self.shift = False
        self.symbols = False
        self.control = False
        self.fprint = {}
        self.hits = []

    def put(self, x, y, value, style=None):
        rows, cols = self.win.getmaxyx()
        if 0 <= x < cols and 0 <= y < rows:
            value = "".join(ch if ch.isprintable() else " " for ch in str(value))
            try:
                self.win.addnstr(y, x, value, cols-x, self.color if style is None else style)
            except curses.error:
                pass  # ncurses reports ERR after filling the bottom-right cell.

    def frame(self, x, y, r, b, double=False):
        corners = "╔╗╚╝═║" if double else "┌┐└┘─│"
        tl, tr, bl, br, h, v = corners
        self.put(x, y, tl+h*(r-x-1)+tr)
        self.put(x, b, bl+h*(r-x-1)+br)
        for i in range(y+1, b):
            self.put(x, i, v)
            self.put(r, i, v)

    def reload(self):
        self.selected = self.offset = 0
        try:
            self.entries = sorted(self.path.iterdir(), key=lambda p: p.name.casefold())
            self.notice = ""
        except OSError as error:
            self.entries = []
            self.notice = error.strerror

    def toggle_files(self):
        self.files = not self.files
        if self.files:
            self.reload()

    def sidebar(self, x, y, width, end):
        def label(line, text, style=None):
            self.put(x, line, text[:width], style)

        mid = y + (end-y)*56//100
        label(y, f"ENCOM {self.system.upper()} CONSOLE", self.color | curses.A_BOLD)
        label(y+1, "─"*width, self.dim)
        self.hits.append((x,y,x+width,y+2,"files"))
        if self.files:
            label(y+2, str(self.path))
            self.page_size = max(1, mid-y-5)
            for i, entry in enumerate(self.entries[self.offset:self.offset+self.page_size]):
                line = y+3+i
                label(line, ("+ " if entry.is_dir() else "  ")+entry.name,
                      self.highlight if self.offset+i == self.selected else self.color)
                self.hits.append((x,line,x+width,line+1,entry))
            controls = ("UP", "PREV", "NEXT")
            for i, action in enumerate(controls):
                left = x+width*i//3
                self.put(left, mid-1, action, self.highlight)
                self.hits.append((left,mid-1,x+width*(i+1)//3,mid,action))
        else:
            for i, line in enumerate(self.source[:max(0,mid-y-3)]):
                label(y+2+i, line, self.dim if not line.startswith("class") else self.color)
        label(mid, "PRESENTATION_DATA", self.color | curses.A_BOLD)
        label(mid+1, "─"*width, self.dim)
        if self.system == "Linux":
            up = int(float(Path("/proc/uptime").read_text().split()[0]))
            mem = dict(line.split(":",1) for line in Path("/proc/meminfo").read_text().splitlines())
            available = mem["MemAvailable"].strip()
            activity = f"load     {os.getloadavg()[0]:.2f}"
        else:
            import psutil
            up = int(time.time() - psutil.boot_time())
            available = f"{psutil.virtual_memory().available//(1024*1024)} MiB"
            activity = f"cpus     {os.cpu_count()}"
        metrics = [f"node     {self.host}", f"kernel   {self.kernel}",
                   f"uptime   {up//3600:02}h {up//60%60:02}m",
                   "", activity, f"memory   {available} free",
                   f"cpus     {os.cpu_count()}" if self.system == "Linux" else platform.machine(),
                   "", self.notice or "F2   FILE INDEX"]
        for i, line in enumerate(metrics[:max(0,end-mid-3)]):
            label(mid+2+i, line)
        label(end-1, "─"*width, self.dim)
        label(end, self.user.upper()+"   |   LOCAL USER")

    def keyboard(self, left, top, right, end):
        rows = [["ESC", *"1234567890", "-", "BACK"],
                ["TAB", *"qwertyuiop", "/", "="],
                ["CTRL", *"asdfghjkl", ";", "ENTER"],
                ["SHIFT", *"zxcvbnm", ",", ".", "?", "SYM"],
                ["SPACE"]]
        shifted = dict(zip("1234567890-;,./=", "!@#$%^&*()_:<>?+"))
        if self.symbols:
            rows[1] = ["TAB", *"[]{}()<>|~", chr(92), chr(96)]
            rows[2] = ["CTRL", *"!@#$%^&*+", ":", "ENTER"]
            rows[3] = ["SHIFT", "_", "'", '"', "LEFT", "DOWN", "UP", "RIGHT", "SYM"]
        for i, keys in enumerate(rows):
            y = top + (end-top)*i//5
            bottom = top + (end-top)*(i+1)//5
            for index, key in enumerate(keys):
                a = left + (right-left)*index//len(keys)
                b = left + (right-left)*(index+1)//len(keys)
                if len(key)==1 and self.shift:
                    key = shifted.get(key,key.upper())
                title = key.upper()
                if key == "SPACE":
                    a += (right-left)//5
                    b -= (right-left)//5
                    title = "─" * max(1,b-a-2)
                selected = (key=="SHIFT" and self.shift or key=="CTRL" and self.control
                            or key=="SYM" and self.symbols)
                self.put(a+max(0,(b-a-len(title))//2), (y+bottom-1)//2,
                         title[:max(1,b-a)], self.highlight if selected else self.color | curses.A_BOLD)
                self.hits.append((a,y,b,bottom,("key",key)))

    def draw(self, shell):
        win = self.win
        win.erase()
        self.hits = []
        rows, cols = win.getmaxyx()
        if rows < 20 or cols < 60:
            self.put(0, 0, "ENCOM OS-12  /  enlarge terminal to 60 x 20")
            win.refresh()
            return
        x, y, r, b = geometry(rows, cols)
        shell.resize(b-y-2, r-x-1)
        inset = max(0,cols//50) if cols >= 92 else 0
        self.frame(inset, 0, cols-inset-1, rows-1)
        self.frame(inset+2, 1, cols-inset-3, rows-2)
        if cols >= 92:
            sx = max(4,cols*7//100)
            self.sidebar(sx,y, x-sx-max(2,cols//24), rows-4)
        elif self.files:
            self.sidebar(4,2,cols-8,rows-4)
            win.refresh()
            return
        self.frame(x,y,r,b,True)
        screen = shell.screen
        for i, line in enumerate(screen.display):
            self.put(x+1,y+1+i,line)
            for j, char in screen.buffer[i].items():
                if char.reverse:
                    self.put(x+1+j,y+1+i,char.data,self.highlight)
        if not screen.cursor.hidden:
            j = min(screen.columns-1,screen.cursor.x)
            i = min(screen.lines-1,screen.cursor.y)
            self.put(x+1+j,y+1+i,screen.buffer[i][j].data or " ",self.highlight)
        mode = "  -uuu:---F1  *shell*    " + shell.name + "    (ENCOM OS-12)"
        self.put(x+1,b-1,mode.ljust(r-x-1)[:r-x-1],self.highlight)
        if cols < 92:
            self.hits.append((x+1,b-1,r,b,"files"))
        self.keyboard(x+1,b+1,r,rows-2)
        if cols >= 92:
            emblem_x = r+max(1,(cols-r)//5)
            self.put(emblem_x, y, " N---V "[:cols-emblem_x-3], self.highlight)
            w = min(11,cols-emblem_x-4)
            h = max(3,min(8,rows//9))
            if w >= 4:
                size = (w,h)
                if size not in self.fprint:
                    self.fprint[size] = fingerprint(w,h,self.linux_font)
                for i,line in enumerate(self.fprint[size]):
                    self.put(emblem_x,rows-4-h+i,line)
        win.refresh()

    def tap(self, x, y):
        for l,t,r,b,action in self.hits:
            if l <= x < r and t <= y < b:
                if isinstance(action, tuple):
                    return self.key(action[1])
                if action == "files":
                    self.toggle_files()
                elif action == "UP":
                    self.path = self.path.parent
                    self.offset = 0
                    self.reload()
                elif action in ("NEXT", "PREV"):
                    step = self.page_size * (1 if action=="NEXT" else -1)
                    self.offset = max(0,min(max(0,len(self.entries)-self.page_size),self.offset+step))
                    self.selected = self.offset
                elif isinstance(action, Path):
                    self.selected = self.entries.index(action)
                    self.open_entry(action)
                break
        return ""

    def open_entry(self, path):
        try:
            if path.is_dir():
                self.path = path
                self.reload()
            else:
                self.notice = f"{path.name}  {path.stat().st_size} bytes"
        except OSError as error:
            self.notice = error.strerror

    def file_key(self, key):
        if key == "\x1b":
            self.files = False
        elif key in (curses.KEY_BACKSPACE, "\x7f", "\b"):
            self.open_entry(self.path.parent)
        elif self.entries:
            if key in ("\r", "\n", curses.KEY_ENTER):
                self.open_entry(self.entries[self.selected])
            elif key in (curses.KEY_UP, curses.KEY_DOWN):
                self.selected = max(0,min(len(self.entries)-1,
                                          self.selected+(1 if key==curses.KEY_DOWN else -1)))
                self.offset = min(self.selected,max(self.offset,self.selected-self.page_size+1))

    def key(self, key):
        if key == "SYM":
            self.symbols = not self.symbols
        elif key == "SHIFT":
            self.shift = not self.shift
        elif key == "CTRL":
            self.control = not self.control
        else:
            special = {"ENTER":"\r","SPACE":" ","BACK":"\x7f","ESC":"\x1b","TAB":"\t",
                       "UP":"\x1b[A","DOWN":"\x1b[B","LEFT":"\x1b[D","RIGHT":"\x1b[C"}
            value = special.get(key,key)
            if self.control and len(value)==1:
                value = chr(ord(value.upper()) & 31)
            self.shift = self.control = False
            return value
        return ""
