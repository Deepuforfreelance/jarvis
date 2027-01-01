"""Nova as a small icon that stays on the screen, over every window. Click it or use the shortcut, talk, and the words are typed
into the message box of the Claude window; Enter is left to the person. She never presses anything in Claude.
Hearing is done by ears.py. A chat where Nova is awake follows along through a local connection that needs a key from the person's own folder."""
if __name__ == "__main__":  # a second, tiny copy only looks after this one: if it ever crashes or hangs, it is started again
    import os, stay
    if stay.is_keeper(): stay.keep(__file__)
import array, base64, ctypes as C, ctypes.wintypes as W, json, math, os, re, secrets, socket, subprocess, sys, threading, time, urllib.parse, wave, winsound

from brain import Brain
from mine import LIST, Polish, learn, lines
import orders
import second
import alerts
from phone import Phone
from news import News
from wake import Wake
from words import Words
from typebox import Box
import friend, memory, reminders, stay

HERE = os.path.dirname(os.path.abspath(__file__))
HOME = os.path.dirname(os.path.dirname(os.path.dirname(sys.executable)))
PORT = int(os.environ.get("NOVA_PORT", "47613"))
TARGET = os.environ.get("NOVA_TARGET", "claude.exe").lower()  # the program whose message box gets the words
CHOICES, DOOR = os.path.join(HOME, f"float-choices-{PORT}.json"), os.path.join(HOME, f"float-{PORT}.json")
HIDDEN = 0x08000000
u, g32, k, gp = C.WinDLL("user32"), C.WinDLL("gdi32"), C.WinDLL("kernel32", use_last_error=True), C.WinDLL("gdiplus")
F, P, INK = C.c_float, C.c_void_p, 0xFF17212B
LP = C.c_ssize_t
PROC = C.WINFUNCTYPE(LP, W.HWND, W.UINT, W.WPARAM, LP)
ENUM = C.WINFUNCTYPE(W.BOOL, W.HWND, LP)
for f, back, args in [
    (u.DefWindowProcW, LP, [W.HWND, W.UINT, W.WPARAM, LP]), (u.CreateWindowExW, W.HWND, [W.DWORD, W.LPCWSTR, W.LPCWSTR, W.DWORD, C.c_int, C.c_int, C.c_int, C.c_int, W.HWND, W.HMENU, W.HINSTANCE, P]),
    (u.PostMessageW, W.BOOL, [W.HWND, W.UINT, W.WPARAM, LP]), (u.GetDC, W.HDC, [W.HWND]), (u.ReleaseDC, C.c_int, [W.HWND, W.HDC]), (u.GetForegroundWindow, W.HWND, []), (u.SetForegroundWindow, W.BOOL, [W.HWND]),
    (u.UpdateLayeredWindow, W.BOOL, [W.HWND, W.HDC, P, P, W.HDC, P, W.DWORD, P, W.DWORD]), (u.SetTimer, P, [W.HWND, P, W.UINT, P]), (u.SetCapture, W.HWND, [W.HWND]), (u.LoadCursorW, W.HANDLE, [W.HINSTANCE, P]),
    (u.GetWindowThreadProcessId, W.DWORD, [W.HWND, P]), (u.EnumWindows, W.BOOL, [ENUM, LP]), (u.IsWindowVisible, W.BOOL, [W.HWND]), (u.IsIconic, W.BOOL, [W.HWND]), (u.ShowWindow, W.BOOL, [W.HWND, C.c_int]), (u.GetWindowTextLengthW, C.c_int, [W.HWND]),
    (u.SetWindowPos, W.BOOL, [W.HWND, W.HWND, C.c_int, C.c_int, C.c_int, C.c_int, W.UINT]), (u.CreatePopupMenu, W.HMENU, []), (u.AppendMenuW, W.BOOL, [W.HMENU, W.UINT, P, W.LPCWSTR]), (u.TrackPopupMenu, C.c_int, [W.HMENU, W.UINT, C.c_int, C.c_int, C.c_int, W.HWND, P]), (u.DestroyMenu, W.BOOL, [W.HMENU]),
    (u.MonitorFromPoint, W.HANDLE, [W.POINT, W.DWORD]), (u.GetMonitorInfoW, W.BOOL, [W.HANDLE, P]), (u.SendInput, W.UINT, [W.UINT, P, C.c_int]), (u.OpenClipboard, W.BOOL, [W.HWND]), (u.SetClipboardData, W.HANDLE, [W.UINT, W.HANDLE]),
    (g32.CreateCompatibleDC, W.HDC, [W.HDC]), (g32.SelectObject, W.HANDLE, [W.HDC, W.HANDLE]), (g32.DeleteObject, W.BOOL, [W.HANDLE]), (g32.DeleteDC, W.BOOL, [W.HDC]), (g32.BitBlt, W.BOOL, [W.HDC, C.c_int, C.c_int, C.c_int, C.c_int, W.HDC, C.c_int, C.c_int, W.DWORD]), (u.UpdateLayeredWindowIndirect, W.BOOL, [W.HWND, P]), (g32.CreateDIBSection, W.HANDLE, [W.HDC, P, W.UINT, P, W.HANDLE, W.DWORD]),
    (k.OpenProcess, W.HANDLE, [W.DWORD, W.BOOL, W.DWORD]), (k.QueryFullProcessImageNameW, W.BOOL, [W.HANDLE, W.DWORD, W.LPWSTR, P]), (k.CloseHandle, W.BOOL, [W.HANDLE]), (k.CreateMutexW, W.HANDLE, [P, W.BOOL, W.LPCWSTR]), (k.GetModuleHandleW, W.HMODULE, [W.LPCWSTR]),
    (k.GlobalAlloc, W.HANDLE, [W.UINT, C.c_size_t]), (k.GlobalLock, P, [W.HANDLE]), (k.GlobalUnlock, W.BOOL, [W.HANDLE]),
]: f.restype, f.argtypes = back, args

AWAKE = os.path.join(HOME, f"float-awake-{PORT}.json")
LOG = os.path.join(HOME, "jarvis-log.txt" if PORT == 47613 else f"jarvis-log-{PORT}.txt")
log_lock = threading.Lock()
def log(what):
    """Why it woke, rested, lost its ears or switched something, on this computer only, so that a fault can be found. The newest 600 lines; never what was said."""
    with log_lock:
        try:
            old = []
            if os.path.exists(LOG):
                with open(LOG, encoding="utf8", errors="replace") as f: old = f.readlines()
            with open(LOG, "w" if len(old) > 800 else "a", encoding="utf8") as f: f.write(("".join(old[-600:]) if len(old) > 800 else "") + time.strftime("%Y-%m-%d %H:%M:%S  ") + " ".join(what.split())[:240] + "\n")
        except OSError: pass
MINE = 0x4A56  # marks the clicks of Jarvis's own hands, so that they never press its own buttons
u.GetMessageExtraInfo.restype = LP; u.GetMessageExtraInfo.argtypes = []
u.FindWindowW.restype = W.HWND; u.FindWindowW.argtypes = [W.LPCWSTR, W.LPCWSTR]; u.GetWindowRect.argtypes = [W.HWND, P]
k.SetThreadExecutionState.argtypes = [W.DWORD]
def load(path, other):
    try:
        with open(path, encoding="utf8") as f: return json.load(f)
    except (OSError, ValueError): return other
def save(path, what):
    with open(path + ".new", "w", encoding="utf8") as f: json.dump(what, f)
    os.replace(path + ".new", path)

# ---- drawing
class RectF(C.Structure): _fields_ = [("x", F), ("y", F), ("w", F), ("h", F)]
class Spot(C.Structure): _fields_ = [("x", F), ("y", F)]
def new(make, *args):
    out = P(); make(*args, C.byref(out)); return out
def begin_drawing():
    token, start = P(), (C.c_uint32 * 8)(1)
    gp.GdiplusStartup(C.byref(token), start, None)
def solid(color): return new(gp.GdipCreateSolidFill, C.c_uint32(color))
def pen(color, width):
    p = new(gp.GdipCreatePen1, C.c_uint32(color), F(width), 2); gp.GdipSetPenStartCap(p, 2); gp.GdipSetPenEndCap(p, 2); gp.GdipSetPenLineJoin(p, 2); return p
def rounded(g, x, y, w, h, r, color):
    path, b = new(gp.GdipCreatePath, 0), solid(color)
    for ax, ay, a in ((x, y, 180), (x + w - 2 * r, y, 270), (x + w - 2 * r, y + h - 2 * r, 0), (x, y + h - 2 * r, 90)):
        gp.GdipAddPathArc(path, F(ax), F(ay), F(2 * r), F(2 * r), F(a), F(90))
    gp.GdipClosePathFigure(path); gp.GdipFillPath(g, b, path); gp.GdipDeletePath(path); gp.GdipDeleteBrush(b)
def disc(g, x, y, r, color):
    b = solid(color); gp.GdipFillEllipse(g, b, F(x - r), F(y - r), F(2 * r), F(2 * r)); gp.GdipDeleteBrush(b)

ICE, AMBER, DEEP, PALE = 0xFF9FE8FF, 0xFFFFB347, 0xF5061018, 0xFFA9C6D3  # the Orbit core: light on near-black
def arc(g, x, y, r, start, sweep, width, color):
    p = pen(color, width); gp.GdipSetPenStartCap(p, 0); gp.GdipSetPenEndCap(p, 0); gp.GdipDrawArc(g, p, F(x - r), F(y - r), F(2 * r), F(2 * r), F(start), F(sweep)); gp.GdipDeletePen(p)
def line(g, x, y, x2, y2, width, color):
    p = pen(color, width); gp.GdipDrawLine(g, p, F(x), F(y), F(x2), F(y2)); gp.GdipDeletePen(p)
def orb(g, x, y, r, mood, level, t):
    """Jarvis while it rests: two broken rings around a light, on a dark disc that shows on any background."""
    for i in range(4): disc(g, x, y + r * 0.06, r + (4 - i) * r * 0.045, 0x1203070B)
    disc(g, x, y, r, 0xFF061018); arc(g, x, y, r * 0.97, 0, 360, r * 0.05, 0x669FE8FF)
    arc(g, x, y, r * 0.74, 20 + t * 25 % 360, 262, r * 0.12, ICE); arc(g, x, y, r * 0.5, 200 - t * 40 % 360, 140, r * 0.12, AMBER)
    if mood in ("problem", "ask"): line(g, x, y - r * 0.24, x, y + r * 0.06, r * 0.13, 0xFFFFFFFF); disc(g, x, y + r * 0.26, r * 0.075, 0xFFFFFFFF)
    elif mood == "done": line(g, x - r * 0.2, y + r * 0.02, x - r * 0.05, y + r * 0.17, r * 0.12, 0xFFFFFFFF); line(g, x - r * 0.05, y + r * 0.17, x + r * 0.24, y - r * 0.16, r * 0.12, 0xFFFFFFFF)
    else: disc(g, x, y, r * (0.2 + 0.1 * level), 0xFFFFFFFF)
def far(progress): return min(1, (progress[0] + (0.35 if progress[0] < progress[1] else 0)) / progress[1]) if progress else None
def core(g, x, y, r, mood, level, t, part, spin=None):
    """Jarvis awake: rings that turn, a ring of lines that moves with the voice, and in amber how far the work is."""
    is_busy = mood in ("thinking", "ask"); z = r / 74; spin = t if spin is None else spin
    for start, sweep, width, q, speed, n, alpha in ((0, 0.62, 5, 0.545, 26, 3, 0xE6), (0, 0.72, 1.6, 0.63, -17, 5, 0xB0), (40, 0.36, 7, 0.7, 11, 2, 0x50), (0, 0.55, 1.3, 0.99, 4, 4, 0x70)):
        for i in range(n): arc(g, x, y, r * q, (start + spin * speed + i * 360 / n) % 360, 360 / n * sweep, width * z, alpha << 24 | 0x9FE8FF)
    loud = min(1, level * 1.6) if mood == "hearing" else 0.16 if is_busy else 0.05
    for i in range(72):
        v = abs(math.sin(i * 0.61 + t * 5) * math.sin(i * 0.23 - t * 3.1)) * loud; d = i * math.pi / 36; r0, r1 = r * 0.775, r * (0.8 + 0.13 * v)
        line(g, x + math.cos(d) * r0, y + math.sin(d) * r0, x + math.cos(d) * r1, y + math.sin(d) * r1, 1.7 * z, int(90 + 165 * min(1, v * 2)) << 24 | (0xFFFFFF if v > 0.35 else 0x9FE8FF))
    if part is not None or is_busy:
        start = -90 if part is not None else spin * 45 % 360; sweep = max(8, 360 * part) if part is not None else 70
        arc(g, x, y, r * 0.94, start, sweep, 3.4 * z, AMBER); d = math.radians(start + sweep); disc(g, x + math.cos(d) * r * 0.94, y + math.sin(d) * r * 0.94, (3.4 + 0.7 * math.sin(t * 5)) * z, 0xFFFFFFFF)

SIDE = 18  # how far the speaker button sits from the middle, both ways
def speaker(g, x, y, r, is_muted):
    """The mute button: a speaker, crossed out while her voice is off."""
    disc(g, x, y, r + r * 0.14, 0xFFFFFFFF); disc(g, x, y, r, 0xFFC92F3C if is_muted else INK)
    pts, b = (Spot * 6)(*[Spot(x + r * a, y + r * c) for a, c in ((-.6, -.2), (-.3, -.2), (.05, -.5), (.05, .5), (-.3, .2), (-.6, .2))]), solid(0xFFFFFFFF)
    gp.GdipFillPolygon(g, b, pts, 6, 0); gp.GdipDeleteBrush(b); p = pen(0xFFFFFFFF, r * 0.16)
    if is_muted:
        for s in (1, -1): gp.GdipDrawLine(g, p, F(x + r * .25), F(y - r * .2 * s), F(x + r * .62), F(y + r * .2 * s))
    else:
        for q in (.3, .58): gp.GdipDrawArc(g, p, F(x + r * (.05 - q)), F(y - r * q), F(2 * r * q), F(2 * r * q), F(-42), F(84))
    gp.GdipDeletePen(p)

EAR = {"is": "wait"}  # what the microphone does now: off, wait (only for the name), or open
def mic(g, x, y, r):
    """The microphone button, always there: red and crossed out while it is off, bright while it listens, dark while it only waits for the name."""
    how = EAR["is"]; ink = 0xFF062018 if how == "open" else 0xFFFFFFFF
    disc(g, x, y, r + r * 0.14, 0xFFFFFFFF); disc(g, x, y, r, 0xFFC92F3C if how == "off" else 0xFF3DE0A0 if how == "open" else INK)
    rounded(g, x - r * .2, y - r * .62, r * .4, r * .72, r * .2, ink); p = pen(ink, r * 0.14)
    gp.GdipDrawArc(g, p, F(x - r * .38), F(y - r * .42), F(r * .76), F(r * .76), F(0), F(180)); gp.GdipDrawLine(g, p, F(x), F(y + r * .34), F(x), F(y + r * .6))
    gp.GdipDeletePen(p)
    if how == "off":
        for c, w in ((0xFFC92F3C, .34), (0xFFFFFFFF, .16)): p = pen(c, r * w); gp.GdipDrawLine(g, p, F(x - r * .58), F(y - r * .58), F(x + r * .58), F(y + r * .58)); gp.GdipDeletePen(p)

WORD = {"done": "Done", "now": "Now", "todo": "Next", "failed": "Failed", "act": ""}
class Picture:
    """What is on the screen now, as a bitmap with soft edges. (cx, cy) is the place Jarvis was dragged to; core is the middle of what is drawn there."""
    def __init__(self, mood, title, words, level, t, z, is_left, is_muted=False, is_over=False, choices=(), mode="task", task="", steps=(), room=None, status="", progress=None):
        r, edge = 25 * z, 12 * z
        family = P()
        if gp.GdipCreateFontFamilyFromName(C.c_wchar_p("Bahnschrift"), None, C.byref(family)): family = new(gp.GdipCreateFontFamilyFromName, C.c_wchar_p("Segoe UI"), None)
        def font(size, style): f = P(); gp.GdipCreateFont(family, F(size * z), style, 2, C.byref(f)); return f
        big, bold, plain, small, label, name = fonts = font(20, 1), font(14.5, 1), font(15.5, 0), font(13.5, 0), font(13.5, 1), font(19, 1)
        shape = new(gp.GdipCreateStringFormat, 0, 0)
        probe = P(); gp.GdipCreateBitmapFromScan0(1, 1, 0, 0xE200B, None, C.byref(probe)); pg = new(gp.GdipGetImageGraphicsContext, probe); gp.GdipSetTextRenderingHint(pg, 4)
        def measure(s, f, wide):
            got = RectF(); gp.GdipMeasureString(pg, C.c_wchar_p(s), -1, f, C.byref(RectF(0, 0, wide, 900 * z)), shape, C.byref(got), None, None); return math.ceil(got.w), math.ceil(got.h)
        live = status if status.startswith("“") else ""  # words that are being said while it works
        # From the top: what was asked, each step, then what it says now.
        rows = [(s, f, c, m) for s, f, c, m in ((task, big, 0xFFFFFFFF, None), *((s, small if m == "act" else bold if m == "now" else plain, 0xFFFFFFFF if m == "now" else AMBER if m == "act" else PALE, m) for s, m in steps), (title, big if not task else bold, 0xFFFFFFFF, None), (words, plain, 0xFFDFF7FF, None), (live, small, AMBER, None)) if s]
        has_card, bw, zone, side, big_r = bool(rows or choices), 306 * z, 170 * z, 16 * z, 74 * z
        inset = lambda m: 58 * z if m else 0
        tall = [measure(s, f, bw - inset(m))[1] + (5 if m else 6) * z for s, f, c, m in rows]
        if task and rows: tall[0] += 5 * z
        if steps and (title or words or live):
            i = next(i for i, x in enumerate(rows) if x[3] is None and i > (1 if task else 0)); tall[i - 1] += 7 * z  # room between the steps and what it says
        answers, rest = [w for w in choices if w in ("Yes", "No")], [w for w in choices if w not in ("Yes", "No")]
        need = sum(tall) + 46 * z
        high = max(zone, need + 2 * side)
        ball = 2 * (r + edge)
        self.w, self.h = (int(zone + bw + side + edge), int(high + edge)) if has_card else (int(ball), int(ball))
        self.cx, self.cy = int(self.w - r - edge if is_left else r + edge), int(self.h / 2)
        if room: self.cy = int(max(r + edge, min(self.h - r - edge, min(max(self.h / 2, self.h - room[1]), room[0]))))  # the panel stays on the screen when it was put in a corner
        self.core, self.r = (self.cx, self.cy), r
        if has_card: self.core, self.r = (self.w - edge / 2 - zone / 2 if is_left else edge / 2 + zone / 2, self.h / 2), big_r
        self.mute = (self.core[0] + (54 if has_card else SIDE) * z, self.core[1] + (54 if has_card else SIDE) * z)
        head = (C.c_uint32 * 11)(40, self.w, (-self.h) & 0xFFFFFFFF, 1 | 32 << 16)
        bits = P(); self.bitmap = g32.CreateDIBSection(None, head, 0, C.byref(bits), None, 0)
        self.image = P(); gp.GdipCreateBitmapFromScan0(self.w, self.h, self.w * 4, 0xE200B, bits, C.byref(self.image))
        g = new(gp.GdipGetImageGraphicsContext, self.image); gp.GdipSetSmoothingMode(g, 4); gp.GdipSetTextRenderingHint(g, 4)
        self.buttons = []
        def text(s, f, c, x, y, w, h):
            b = solid(c); gp.GdipDrawString(g, C.c_wchar_p(s), -1, f, C.byref(RectF(x, y, w, h)), shape, b); gp.GdipDeleteBrush(b)
        def button(key, word, bx, by, wide, tall, is_lit):
            rounded(g, bx, by, wide, tall, 3 * z, AMBER if is_lit else 0x809FE8FF)
            if not is_lit: rounded(g, bx + z, by + z, wide - 2 * z, tall - 2 * z, 2 * z, 0xFF0B1C26)
            w, h = measure(word, label, wide * 2); text(word, label, 0xFF14100A if is_lit else 0xFFDFF7FF, bx + (wide - w) / 2, by + (tall - h) / 2 + z, w + 2, h + 2)
            self.buttons.append((key, bx, by, bx + wide, by + tall))
        if has_card:
            px, py, pw, ph = edge / 2, edge / 2, self.w - edge, self.h - edge; X, Y = self.core
            for i in range(4): rounded(g, px - i * z, py + (1 - i) * z, pw + 2 * i * z, ph + 2 * i * z, 14 * z + i * z, 0x1403070B)
            rounded(g, px, py, pw, ph, 14 * z, 0xFF2B4A58); rounded(g, px + z, py + z, pw - 2 * z, ph - 2 * z, 13 * z, 0xFF061018)
            for i in range(6): disc(g, X, Y, big_r * (0.95 - i * 0.13), 0x0C2C8FB0)  # a soft light behind the core
            x, top = (px + side if is_left else px + zone), py + max(side, (ph - need) / 2)
            for (s, f, c, m), h in zip(rows, tall):
                if m and m != "act":
                    is_now, y = m == "now", top + 10 * z; color = AMBER if is_now else 0xFFFF8A80 if m == "failed" else 0xFF7FD8F5 if m == "done" else 0xFF8AA5B1
                    text(WORD[m], label, color, x, top + z, 58 * z, h)
                    if not is_left:  # from the core to its step
                        dy = max(-0.8 * big_r, min(0.8 * big_r, y - Y)); sx = X + math.sqrt(big_r ** 2 - dy ** 2) + 2 * z; ex = x - 5 * z; mix = (0xFF if is_now else 0x66) << 24 | color & 0xFFFFFF
                        if sx < ex:
                            line(g, sx, Y + dy, ex, y, (1.8 if is_now else 1.1) * z, mix); disc(g, sx, Y + dy, (2.8 if is_now else 2) * z, color)
                            if is_now: q = t * 0.7 % 1; disc(g, sx + (ex - sx) * q, Y + dy + (y - Y - dy) * q, 2 * z, 0xFFFFFFFF)
                text(s, f, c, x + inset(m), top, bw - inset(m) + 2, h + 2); top += h
            by = py + ph - side - 32 * z
            if answers:
                for i, word in enumerate(answers): button(word.lower(), word, x + i * 104 * z, by, 97 * z, 32 * z, word == "Yes")
            else:
              for i, (key, word) in enumerate((("task", "Task mode"), ("chat", "Chat mode"))): button(key, word, x + i * 104 * z, by, 97 * z, 32 * z, key == mode)
            for word in rest: button(word.lower(), word, x + 208 * z, by, 90 * z, 32 * z, False)
            core(g, X, Y, big_r, mood, level, t, far(progress))
            state = "Waiting" if mood == "ask" else "Listening" if live else status or {"hearing": "Listening", "thinking": "Working", "problem": "Problem", "resting": "Resting"}.get(mood, "Ready")
            for s, f, c, dy in (("Jarvis", name, 0xFFFFFFFF, -9), (state, small, AMBER, 11)): w, h = measure(s, f, zone); text(s, f, c, X - w / 2, Y + dy * z - h / 2, w + 3, h + 2)
        else: orb(g, *self.core, r, mood, level, t)
        gp.GdipDeleteGraphics(pg); gp.GdipDisposeImage(probe)
        if is_muted or is_over: speaker(g, *self.mute, 11 * z, is_muted)
        mic(g, 2 * self.core[0] - self.mute[0], self.mute[1], 11 * z)
        gp.GdipFlush(g, 1); gp.GdipDeleteGraphics(g)
        for f in fonts: gp.GdipDeleteFont(f)
        gp.GdipDeleteStringFormat(shape); gp.GdipDeleteFontFamily(family)
    def close(self):
        gp.GdipDisposeImage(self.image); g32.DeleteObject(self.bitmap)

class Pill:
    """Jarvis at work while nobody talks to it: one slim line, so that it covers next to nothing. It goes to the other end of the screen when the hands need its place."""
    W, H = 330, 42
    def __init__(self, words, clock, mood, level, t, z):
        edge = 6 * z; w, h = self.W * z, self.H * z; self.w, self.h = int(w + 2 * edge), int(h + 2 * edge); self.cx = self.cy = 0; self.buttons = []
        bits = P(); self.bitmap = g32.CreateDIBSection(None, (C.c_uint32 * 11)(40, self.w, (-self.h) & 0xFFFFFFFF, 1 | 32 << 16), 0, C.byref(bits), None, 0)
        self.image = P(); gp.GdipCreateBitmapFromScan0(self.w, self.h, self.w * 4, 0xE200B, bits, C.byref(self.image))
        g = new(gp.GdipGetImageGraphicsContext, self.image); gp.GdipSetSmoothingMode(g, 4); gp.GdipSetTextRenderingHint(g, 4)
        for i in range(4): rounded(g, edge - i * z, edge + (1 - i) * z, w + 2 * i * z, h + 2 * i * z, h / 2 + i * z, 0x1403070B)
        rounded(g, edge, edge, w, h, h / 2, 0xFF2B4A58); rounded(g, edge + z, edge + z, w - 2 * z, h - 2 * z, h / 2 - z, 0xFF061018)
        mid = edge + h / 2; self.core, self.r = (mid, mid), h / 2 - 5 * z; core(g, mid, mid, self.r, mood, level, t, None); disc(g, mid, mid, self.r * 0.2, 0xFFFFFFFF); self.mute = (-9999, -9999)
        family = new(gp.GdipCreateFontFamilyFromName, C.c_wchar_p("Segoe UI"), None); shape = new(gp.GdipCreateStringFormat, 0x1000, 0); gp.GdipSetStringFormatTrimming(shape, 3); gp.GdipSetStringFormatLineAlign(shape, 1); fonts = []
        def text(s, size, style, c, x, wide, align=0):
            f = P(); gp.GdipCreateFont(family, F(size * z), style, 2, C.byref(f)); fonts.append(f); b = solid(c); gp.GdipSetStringFormatAlign(shape, align)
            gp.GdipDrawString(g, C.c_wchar_p(s), -1, f, C.byref(RectF(x, edge, wide, h)), shape, b); gp.GdipDeleteBrush(b)
        stop, write = edge + w - 22 * z, edge + w - 54 * z; left = edge + h + 2 * z
        text(clock, 12.5, 0, AMBER, write - 58 * z, 40 * z, 2); text(words, 14, 0, 0xFFFFFFFF, left, write - 58 * z - left)
        for x in (write, stop): disc(g, x, mid, 14 * z, 0xFF14303D)
        rounded(g, stop - 4.5 * z, mid - 4.5 * z, 9 * z, 9 * z, 2 * z, 0xFFFFFFFF)
        line(g, write - 5 * z, mid + 5 * z, write + 4 * z, mid - 4 * z, 3 * z, 0xFFFFFFFF); line(g, write - 6 * z, mid + 6.5 * z, write - 2 * z, mid + 6.5 * z, 1.4 * z, 0xFFFFFFFF)
        for key, x in (("write", write), ("stop", stop)): self.buttons.append((key, x - 16 * z, edge, x + 16 * z, edge + h))
        gp.GdipFlush(g, 1); gp.GdipDeleteGraphics(g)
        for f in fonts: gp.GdipDeleteFont(f)
        gp.GdipDeleteStringFormat(shape); gp.GdipDeleteFontFamily(family)
    def close(self): gp.GdipDisposeImage(self.image); g32.DeleteObject(self.bitmap)

class Panel:
    """Jarvis awake: a panel as high as the screen, at its side. The core, what is asked and done now, what was said before, and the buttons."""
    def __init__(self, w, h, z, mood, title, words, level, t, is_muted=False, choices=(), mode="task", task="", steps=(), status="", progress=None, before=(), is_left=False):
        self.w, self.h, self.cx, self.cy, self.buttons = w, h, 0, 0, []
        family = P()
        if gp.GdipCreateFontFamilyFromName(C.c_wchar_p("Bahnschrift"), None, C.byref(family)): family = new(gp.GdipCreateFontFamilyFromName, C.c_wchar_p("Segoe UI"), None)
        def font(size, style): f = P(); gp.GdipCreateFont(family, F(size * z), style, 2, C.byref(f)); return f
        big, bold, plain, small, label, name = fonts = font(23, 1), font(16, 1), font(16, 0), font(14, 0), font(14, 1), font(25, 1)
        shape = new(gp.GdipCreateStringFormat, 0, 0)
        bits = P(); self.bitmap = g32.CreateDIBSection(None, (C.c_uint32 * 11)(40, w, (-h) & 0xFFFFFFFF, 1 | 32 << 16), 0, C.byref(bits), None, 0)
        self.image = P(); gp.GdipCreateBitmapFromScan0(w, h, w * 4, 0xE200B, bits, C.byref(self.image))
        g = new(gp.GdipGetImageGraphicsContext, self.image); gp.GdipSetSmoothingMode(g, 4); gp.GdipSetTextRenderingHint(g, 4)
        def measure(s, f, wide):
            got = RectF(); gp.GdipMeasureString(g, C.c_wchar_p(s), -1, f, C.byref(RectF(0, 0, wide, 900 * z)), shape, C.byref(got), None, None); return math.ceil(got.w), math.ceil(got.h)
        def text(s, f, c, x, y, w, h):
            b = solid(c); gp.GdipDrawString(g, C.c_wchar_p(s), -1, f, C.byref(RectF(x, y, w, h)), shape, b); gp.GdipDeleteBrush(b)
        def button(key, word, bx, by, wide, tall, is_lit):
            rounded(g, bx, by, wide, tall, 3 * z, AMBER if is_lit else 0xFF52808F)
            if not is_lit: rounded(g, bx + z, by + z, wide - 2 * z, tall - 2 * z, 2 * z, 0xFF0B1C26)
            tw, th = measure(word, bold, wide); text(word, bold, 0xFF14100A if is_lit else 0xFFDFF7FF, bx + (wide - tw) / 2, by + (tall - th) / 2 + z, tw + 2, th + 2); self.buttons.append((key, bx, by, bx + wide, by + tall))
        gp.GdipGraphicsClear(g, C.c_uint32(0xFF061018)); edge = w - 0.75 * z if is_left else 0.75 * z; line(g, edge, 0, edge, h, 1.5 * z, 0xFF2B4A58)
        side = 24 * z; wide = w - 2 * side; R = min(124 * z, h * 0.17); X, Y = w / 2, R + 26 * z; self.core, self.r = (X, Y), R; self.mute = (X + R * 0.78, Y + R * 0.78)
        for i in range(6): disc(g, X, Y, R * (0.95 - i * 0.13), 0x0C2C8FB0)
        live = status if status.startswith("“") else ""
        # The buttons, from the bottom.
        gap, tall = 10 * z, 44 * z; half = (wide - gap) / 2; low = h - side - tall
        rounded(g, side, low, wide, tall, 10 * z, 0xFF52808F); rounded(g, side + z, low + z, wide - 2 * z, tall - 2 * z, 9 * z, 0xFF0B1C26)
        th = measure("Write to Jarvis", plain, wide)[1]; text("Add something while I work" if mood == "thinking" else "Write to Jarvis", plain, PALE, side + 12 * z, low + (tall - th) / 2, wide - 24 * z, th + 2); self.buttons.append(("write", side, low, side + wide, low + tall)); low -= tall + gap
        for i, (key, word) in enumerate((("task", "Task mode"), ("chat", "Chat mode"))): button(key, word, side + i * (half + gap), low, half, tall, key == mode and mood != "ask")
        if choices:
            low -= tall + gap; each = (wide - gap * (len(choices) - 1)) / len(choices)
            for i, word in enumerate(choices): button(word.lower(), word, side + i * (each + gap), low, each, tall, word == "Yes")
        low -= 18 * z; top = Y + R + 26 * z
        def put_text(s, f, c, x, wide, after):
            """As much as there is room for. False when nothing more fits."""
            nonlocal top
            th = measure(s, f, wide)[1]
            if top + th > low:
                if low - top < 22 * z: return False
                th = low - top
            text(s, f, c, x, top, wide + 2, th + 2); top += th + after * z; return True
        if task: put_text(task, big, 0xFFFFFFFF, side, wide, 14)
        for s, m in steps:
            if top + 24 * z > low: break
            if m == "act": put_text(s, small, AMBER, side + 60 * z, wide - 60 * z, 9); continue
            color = AMBER if m == "now" else 0xFFFF8A80 if m == "failed" else 0xFF7FD8F5 if m == "done" else 0xFF8AA5B1
            text(WORD[m], label, color, side, top + z, 60 * z, 26 * z); put_text(s, bold if m == "now" else plain, 0xFFFFFFFF if m == "now" else PALE, side + 60 * z, wide - 60 * z, 4 if m == "now" else 9)
        if steps: top += 8 * z
        if title: put_text(title, big if not task else bold, 0xFFFFFFFF, side, wide, 6)
        if words: put_text(words, plain, 0xFFDFF7FF, side, wide, 10)
        if live: put_text(live, plain, AMBER, side, wide, 10)
        if before and low - top > 96 * z:
            top += 12 * z; line(g, side, top, w - side, top, z, 0xFF1C3440); top += 14 * z
            for asked, said in reversed(before):  # the newest first
                if low - top < 48 * z or not put_text(asked, label, 0xFF7FD8F5, side, wide, 1) or said and not put_text(said, small, PALE, side, wide, 12): break
        gp.GdipFlush(g, 1); gp.GdipDeleteGraphics(g)
        # The still picture is ready. A second one, with what moves on it, is what goes to the screen.
        self.still = self.bitmap, self.image; bits = P(); self.bitmap = g32.CreateDIBSection(None, (C.c_uint32 * 11)(40, w, (-h) & 0xFFFFFFFF, 1 | 32 << 16), 0, C.byref(bits), None, 0)
        self.image = P(); gp.GdipCreateBitmapFromScan0(w, h, w * 4, 0xE200B, bits, C.byref(self.image)); self.g = new(gp.GdipGetImageGraphicsContext, self.image); gp.GdipSetSmoothingMode(self.g, 4); gp.GdipSetTextRenderingHint(self.g, 4)
        self.dc, self.dc0 = g32.CreateCompatibleDC(None), g32.CreateCompatibleDC(None); self.old = g32.SelectObject(self.dc, self.bitmap), g32.SelectObject(self.dc0, self.still[0])
        self.fonts, self.shape, self.family, self.z, self.says = fonts, shape, family, z, {}
        g32.BitBlt(self.dc, 0, 0, w, h, self.dc0, 0, 0, 0xCC0020); q = R * 1.03 + 14 * z; self.part = max(0, int(X - q)), max(0, int(Y - q)), min(w, int(X + q)), min(h, int(Y + q))
        self.tick(mood, level, t, status, far(progress), is_muted)
    def tick(self, mood, level, t, status="", part=None, is_muted=False, spin=None):
        """One picture of the movement: only the core is drawn again."""
        a, b, c, d = self.part; g32.BitBlt(self.dc, a, b, c - a, d - b, self.dc0, a, b, 0xCC0020); g32.GdiFlush(); (X, Y), z, g = self.core, self.z, self.g
        core(g, X, Y, self.r, mood, level, t, part, spin)
        state = "Waiting" if mood == "ask" else "Listening" if status.startswith("“") else status or {"hearing": "Listening", "thinking": "Working", "problem": "Problem"}.get(mood, "Ready")
        for s, f, color, dy in (("Jarvis", self.fonts[5], 0xFFFFFFFF, -13), (state, self.fonts[2], AMBER, 14)):
            if s not in self.says: got = RectF(); gp.GdipMeasureString(g, C.c_wchar_p(s), -1, f, C.byref(RectF(0, 0, self.w, 900 * z)), self.shape, C.byref(got), None, None); self.says[s] = math.ceil(got.w), math.ceil(got.h)
            tw, th = self.says[s]; b = solid(color); gp.GdipDrawString(g, C.c_wchar_p(s), -1, f, C.byref(RectF(X - tw / 2, Y + dy * z - th / 2, tw + 3, th + 2)), self.shape, b); gp.GdipDeleteBrush(b)
        speaker(g, *self.mute, 13 * z, is_muted); mic(g, 2 * self.core[0] - self.mute[0], self.mute[1], 13 * z); gp.GdipFlush(g, 1)
    def put(self, hwnd, x, y, alpha, is_all):
        """On the screen. is_all: everything is new, not only the core."""
        info = Layer(C.sizeof(Layer), None, C.pointer(W.POINT(x, y)), C.pointer(W.SIZE(self.w, self.h)), self.dc, C.pointer(W.POINT(0, 0)), 0, C.pointer((C.c_ubyte * 4)(0, 0, alpha, 1)), 2, None if is_all else C.pointer(W.RECT(*self.part)))
        u.UpdateLayeredWindowIndirect(W.HWND(hwnd), C.byref(info))
    def close(self):
        gp.GdipDeleteGraphics(self.g); g32.SelectObject(self.dc, self.old[0]); g32.SelectObject(self.dc0, self.old[1]); g32.DeleteDC(self.dc); g32.DeleteDC(self.dc0)
        for bitmap, image in (self.still, (self.bitmap, self.image)): gp.GdipDisposeImage(image); g32.DeleteObject(bitmap)
        for f in self.fonts: gp.GdipDeleteFont(f)
        gp.GdipDeleteStringFormat(self.shape); gp.GdipDeleteFontFamily(self.family)

class Layer(C.Structure): _fields_ = [("size", W.DWORD), ("screen", W.HDC), ("at", C.POINTER(W.POINT)), ("wide", C.POINTER(W.SIZE)), ("dc", W.HDC), ("begin", C.POINTER(W.POINT)), ("key", W.DWORD), ("blend", C.POINTER(C.c_ubyte * 4)), ("flags", W.DWORD), ("dirty", C.POINTER(W.RECT))]
class Bar(C.Structure): _fields_ = [("size", W.DWORD), ("hwnd", W.HWND), ("message", W.UINT), ("edge", W.UINT), ("rect", W.RECT), ("more", LP)]
def bar(what, hwnd, edge=2, rect=(0, 0, 0, 0)):
    """Asks Windows to keep a strip at the side of the screen free, as it does for the taskbar, so that the panel hides nothing."""
    b = Bar(C.sizeof(Bar), hwnd, 0x8003, edge, W.RECT(*rect), 0); C.windll.shell32.SHAppBarMessage(what, C.byref(b)); return b.rect.left, b.rect.top, b.rect.right, b.rect.bottom

class Sheet:
    """A see-through window that clicks go through. Jarvis's own pictures of the screen leave it out."""
    def __init__(self, name):
        self.hwnd = u.CreateWindowExW(0x080800A8, "NovaFloat", name, 0x80000000, 0, 0, 1, 1, None, None, k.GetModuleHandleW(None), None)
        u.SetWindowDisplayAffinity(W.HWND(self.hwnd), 0x11); self.is_on = False
    def draw(self, x, y, w, h, paint, alpha=255):
        bits = P(); bitmap = g32.CreateDIBSection(None, (C.c_uint32 * 11)(40, w, (-h) & 0xFFFFFFFF, 1 | 32 << 16), 0, C.byref(bits), None, 0)
        if not bitmap: return
        image = P(); gp.GdipCreateBitmapFromScan0(w, h, w * 4, 0xE200B, bits, C.byref(image)); g = new(gp.GdipGetImageGraphicsContext, image); gp.GdipSetSmoothingMode(g, 4); gp.GdipSetTextRenderingHint(g, 4)
        paint(g); gp.GdipFlush(g, 1); gp.GdipDeleteGraphics(g)
        screen, dc = u.GetDC(None), g32.CreateCompatibleDC(None); old = g32.SelectObject(dc, bitmap)
        u.UpdateLayeredWindow(self.hwnd, screen, C.byref(W.POINT(x, y)), C.byref(W.SIZE(w, h)), dc, C.byref(W.POINT(0, 0)), 0, (C.c_ubyte * 4)(0, 0, alpha, 1), 2)
        g32.SelectObject(dc, old); g32.DeleteDC(dc); u.ReleaseDC(None, screen); gp.GdipDisposeImage(image); g32.DeleteObject(bitmap); self.show()
    def fade(self, alpha): u.UpdateLayeredWindow(self.hwnd, None, None, None, None, None, 0, (C.c_ubyte * 4)(0, 0, alpha, 1), 2)
    def move(self, x, y): u.SetWindowPos(self.hwnd, W.HWND(-1), x, y, 0, 0, 0x11)
    def show(self):
        if not self.is_on: self.is_on = True; u.ShowWindow(self.hwnd, 4)
    def hide(self):
        if self.is_on: self.is_on = False; u.ShowWindow(self.hwnd, 0)

class Live:
    """Shows the work while it happens: a glowing frame around the window it is in, and beside the pointer what it does now."""
    def __init__(self): self.frame, self.tag, self.was, self.said, self.size = Sheet("Jarvis frame"), Sheet("Jarvis now"), None, None, (0, 0)
    def tick(self, window, words, is_waiting):
        """window: where it works, or None when it does not."""
        if not window or not words or u.GetForegroundWindow() != window or u.IsIconic(window): self.frame.hide(); self.tag.hide(); self.was = None; return
        z = u.GetDpiForWindow(window) / 96; r = W.RECT()
        if C.WinDLL("dwmapi").DwmGetWindowAttribute(W.HWND(window), 9, C.byref(r), 16): u.GetWindowRect(W.HWND(window), C.byref(r))
        x, y, w, h = r.left, r.top, r.right - r.left, r.bottom - r.top
        if w < 80 or h < 60: self.frame.hide(); self.tag.hide(); return
        if (x, y, w, h) != self.was:
            self.was = (x, y, w, h)
            def edge(g):
                for i in range(9):
                    p = pen((int(150 * (1 - i / 9) ** 2) << 24) | 0x2FA9D6, 2.4 * z); o = (3.5 + i * 1.6) * z; gp.GdipDrawRectangle(g, p, F(o), F(o), F(w - 2 * o), F(h - 2 * o)); gp.GdipDeletePen(p)
                p = pen(AMBER, 3 * z); gp.GdipDrawRectangle(g, p, F(1.5 * z), F(1.5 * z), F(w - 3 * z), F(h - 3 * z)); gp.GdipDeletePen(p)
            self.frame.draw(x, y, w, h, edge)
        else: self.frame.show()
        self.frame.fade(int(200 + 55 * math.sin(time.time() * 4)))
        if not is_waiting: self.tag.hide(); self.said = None; return  # words beside the pointer would cover what it works on
        here = W.POINT(); u.GetCursorPos(C.byref(here)); key = (words, is_waiting, z)
        def spot():
            tw, th = self.size; left, top = here.x + int(20 * z), here.y + int(24 * z)
            if left + tw > x + w: left = here.x - tw - int(10 * z)
            if top + th > y + h: top = here.y - th - int(12 * z)
            return max(x, left), max(y, top)
        if key == self.said: self.tag.move(*spot()); self.tag.show(); return
        family, font, shape, probe = new(gp.GdipCreateFontFamilyFromName, C.c_wchar_p("Segoe UI"), None), P(), new(gp.GdipCreateStringFormat, 0, 0), P()
        gp.GdipCreateFont(family, F(15 * z), 1, 2, C.byref(font)); gp.GdipCreateBitmapFromScan0(1, 1, 0, 0xE200B, None, C.byref(probe)); pg = new(gp.GdipGetImageGraphicsContext, probe); gp.GdipSetTextRenderingHint(pg, 4); got = RectF()
        gp.GdipMeasureString(pg, C.c_wchar_p(words), -1, font, C.byref(RectF(0, 0, 360 * z, 400 * z)), shape, C.byref(got), None, None); gp.GdipDeleteGraphics(pg); gp.GdipDisposeImage(probe)
        self.size, self.said = (int(got.w + 40 * z), int(got.h + 16 * z)), key; tw, th = self.size
        def pill(g):
            rounded(g, 0, 0, tw, th, min(17 * z, th / 2), 0xFF2B4A58); rounded(g, z, z, tw - 2 * z, th - 2 * z, min(16 * z, th / 2 - z), 0xFF061018); disc(g, 16 * z, 8 * z + 11 * z, 5 * z, 0xFFFFFFFF if is_waiting else AMBER)
            b = solid(0xFFFFFFFF); gp.GdipDrawString(g, C.c_wchar_p(words), -1, font, C.byref(RectF(27 * z, 8 * z, got.w + 4, got.h + 4)), shape, b); gp.GdipDeleteBrush(b)
        self.tag.draw(*spot(), tw, th, pill); gp.GdipDeleteFont(font); gp.GdipDeleteStringFormat(shape); gp.GdipDeleteFontFamily(family)

# ---- putting the words into Claude
def program(hwnd):
    pid = W.DWORD(); u.GetWindowThreadProcessId(hwnd, C.byref(pid))
    h = k.OpenProcess(0x1000, False, pid.value)
    if not h: return ""
    name, size = C.create_unicode_buffer(1024), W.DWORD(1024)
    k.QueryFullProcessImageNameW(h, 0, name, C.byref(size)); k.CloseHandle(h)
    return os.path.basename(name.value).lower()
def claude():
    """The Claude window in front, or else the one used last (windows are listed front to back)."""
    front = u.GetForegroundWindow()
    if front and program(front) == TARGET: return front
    found = []
    @ENUM
    def look(h, _):
        if u.IsWindowVisible(h) and u.GetWindowTextLengthW(h) and program(h) == TARGET: found.append(h); return False
        return True
    u.EnumWindows(look, 0)
    return found[0] if found else None

class Key(C.Structure): _fields_ = [("kind", W.DWORD), ("pad", W.DWORD), ("vk", W.WORD), ("scan", W.WORD), ("flags", W.DWORD), ("time", W.DWORD), ("more", C.c_size_t), ("rest", C.c_byte * 8)]
def send(keys): u.SendInput(len(keys), (Key * len(keys))(*keys), C.sizeof(Key))
def write(text):
    data = text.encode("utf-16-le")
    units = [int.from_bytes(data[i:i + 2], "little") for i in range(0, len(data), 2)]
    for i in range(0, len(units), 20):
        send([Key(kind=1, scan=c, flags=f) for c in units[i:i + 20] for f in (4, 6)]); time.sleep(0.01)

# Finds the message box through Windows' own accessibility service. It only reads and moves the cursor there: it can press nothing.
FINDER = r"""
$ErrorActionPreference='Stop'; Add-Type -AssemblyName UIAutomationClient,UIAutomationTypes
$A=[Windows.Automation.AutomationElement]; $E=[Windows.Automation.ControlType]::Edit
function Test-Box($x){ $c=$x.Current; if($c.ControlType -ne $E -or -not $c.IsEnabled -or $c.IsPassword -or $c.IsOffscreen -or $c.Name -match 'terminal'){return $false}; $v=$null; if($x.TryGetCurrentPattern([Windows.Automation.ValuePattern]::Pattern,[ref]$v)){ return -not $v.Current.IsReadOnly }; return $true }
function Test-Words($x){
  $want=[Text.Encoding]::UTF8.GetString([Convert]::FromBase64String([Console]::In.ReadLine())) -replace '\s',''
  for($i=0;$i -lt 10;$i++){ $p=$null; $t=''
    if($x.TryGetCurrentPattern([Windows.Automation.TextPattern]::Pattern,[ref]$p)){ $t=$p.DocumentRange.GetText(-1) } elseif($x.TryGetCurrentPattern([Windows.Automation.ValuePattern]::Pattern,[ref]$p)){ $t=$p.Current.Value }
    if(($t -replace '\s','').Contains($want)){ [Console]::Out.WriteLine('in'); return }; Start-Sleep -Milliseconds 120 }
  [Console]::Out.WriteLine('unsure') }
[Console]::Out.WriteLine('up'); $line=[Console]::In.ReadLine(); if(-not $line){exit}
try{
  $w=$A::FromHandle([IntPtr][int64]$line); $owner=$w.Current.ProcessId; $now=$A::FocusedElement
  if($now -and $now.Current.ProcessId -eq $owner -and (Test-Box $now)){ [Console]::Out.WriteLine('there'); Test-Words $now; exit }
  for($i=0;$i -lt 3;$i++){
    $all=@($w.FindAll('Descendants',(New-Object Windows.Automation.PropertyCondition($A::ControlTypeProperty,$E))) | Where-Object { Test-Box $_ })
    if($all.Count){ $box=$all | Sort-Object { $_.Current.BoundingRectangle.Bottom } | Select-Object -Last 1; $box.SetFocus(); Start-Sleep -Milliseconds 120
      $now=$A::FocusedElement; if($now.Current.ProcessId -eq $owner -and (Test-Box $now)){ [Console]::Out.WriteLine('moved'); Test-Words $now; exit } }
    Start-Sleep -Milliseconds 300
  }
  [Console]::Out.WriteLine('none')
}catch{ [Console]::Out.WriteLine('none') }
"""
class Finder:
    """Started when she begins to hear, so that it is ready by the time the words are."""
    def __init__(self):
        self.p = subprocess.Popen(["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", FINDER], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, creationflags=HIDDEN)
    def focus(self, hwnd):
        threading.Timer(9, self.close).start()
        try:
            self.p.stdin.write(f"{int(hwnd)}\n"); self.p.stdin.flush()
            for line in self.p.stdout:
                if line.strip() in ("there", "moved", "none"): return line.strip()
        except (OSError, ValueError): pass
        return "none"
    def has(self, words):
        """Whether the words really are in the box now."""
        try:
            self.p.stdin.write(base64.b64encode(words.encode("utf8")).decode() + "\n"); self.p.stdin.flush()
            return self.p.stdout.readline().strip() == "in"
        except (OSError, ValueError): return False
    def close(self):
        if self.p.poll() is None: self.p.kill()

def put(words, finder):
    """Types the words into Claude's message box. Nothing if it went well, else what the person should know."""
    hwnd = claude()
    if not hwnd: return "Open Claude first. Right-click me to copy your words."
    if u.GetForegroundWindow() != hwnd:
        if u.IsIconic(hwnd): u.ShowWindow(hwnd, 9)
        send([Key(kind=1, vk=0xE8), Key(kind=1, vk=0xE8, flags=2)])  # Windows lets the program with the last key press bring a window forward
        u.SetForegroundWindow(hwnd); time.sleep(0.25)
    finder = finder or Finder()
    found = finder.focus(hwnd)
    if found == "none": return "I can’t find the message box. Right-click me to copy your words."
    until = time.time() + 3
    while time.time() < until and any(u.GetAsyncKeyState(v) & 0x8000 for v in (0x10, 0x11, 0x12, 0x5B, 0x5C)): time.sleep(0.03)
    if u.GetForegroundWindow() != hwnd: return "Another window came in front. Right-click me to copy your words."
    if found == "moved": send([Key(kind=1, vk=v, flags=f) for v, f in ((0x11, 0), (0x23, 1), (0x23, 3), (0x11, 2))])  # Ctrl + End: after any draft
    write((" " if found == "moved" else "") + words + " ")
    if not finder.has(words): return "I typed it, but please check the message box. Right-click me to copy your words."
SENDER = r"""
$ErrorActionPreference='Stop'; Add-Type -AssemblyName UIAutomationClient,UIAutomationTypes
$A=[Windows.Automation.AutomationElement]; $Kinds=[Windows.Automation.ControlType]
try{
  $w=$A::FromHandle([IntPtr][int64][Console]::In.ReadLine()); $most=[int][Console]::In.ReadLine(); $now=$A::FocusedElement; $c=$now.Current
  if($c.ProcessId -ne $w.Current.ProcessId -or $c.ControlType -ne $Kinds::Edit -or $c.IsPassword -or $c.Name -match 'terminal'){'none';exit}
  $words='';$way=$null; if($now.TryGetCurrentPattern([Windows.Automation.TextPattern]::Pattern,[ref]$way)){$words=$way.DocumentRange.GetText(-1)}elseif($now.TryGetCurrentPattern([Windows.Automation.ValuePattern]::Pattern,[ref]$way)){$words=$way.Current.Value}
  $words=($words -replace '[\s\u200b\ufeff]',''); if(-not $words -or $words -eq ($c.Name -replace '\s','')){'empty';exit}
  if($most -gt 0 -and $words.Length -gt $most+2){'draft';exit}
  $all=$w.FindAll('Descendants',(New-Object Windows.Automation.PropertyCondition($A::ControlTypeProperty,$Kinds::Button)))
  if($all.Count -lt 1){'none';exit}
  foreach($b in $all){ if($b.Current.Name -match '^\W*(always )?(allow|deny|approve|reject)\b'){'permission';exit} }
  'ready'
}catch{'none'}
"""
def enter_in_claude(only=""):
    """Presses Enter in Claude's message box, and only there. With "only", it sends just those words: if more stands there, such as a draft, it does not. A permission question of Claude's is never answered this way."""
    hwnd = claude()
    if not hwnd: return "Open Claude first."
    if u.GetForegroundWindow() != hwnd:
        if u.IsIconic(hwnd): u.ShowWindow(hwnd, 9)
        send([Key(kind=1, vk=0xE8), Key(kind=1, vk=0xE8, flags=2)]); u.SetForegroundWindow(hwnd); time.sleep(0.25)
    finder = Finder()
    if finder.focus(hwnd) == "none": return "I can’t find the message box in Claude."
    finder.close()
    try: state = subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", SENDER], input=f"{int(hwnd)}\n{len(re.sub(chr(92) + "s", "", only))}\n", capture_output=True, text=True, creationflags=HIDDEN, timeout=20).stdout.strip()
    except subprocess.TimeoutExpired: state = "none"
    if state == "empty": return "The message box is empty, so there is nothing to send."
    if state == "draft": return "Something else was already written in the message box, so I added your words there and did not send them. Look at it on the laptop, or tell me “press send”."
    if state == "permission": return "Claude is asking for your permission. Please answer that yourself."
    if state != "ready" or u.GetForegroundWindow() != hwnd: return "I could not be sure of the message box, so please press Enter yourself."
    send([Key(kind=1, vk=0x0D), Key(kind=1, vk=0x0D, flags=2)]); return ""
def copy(text):
    data = (text + "\0").encode("utf-16-le")
    if not u.OpenClipboard(None): return
    u.EmptyClipboard(); h = k.GlobalAlloc(2, len(data)); C.memmove(k.GlobalLock(h), data, len(data)); k.GlobalUnlock(h); u.SetClipboardData(13, h); u.CloseClipboard()

OPEN = re.compile(r"^\s*(?:(?:please|can you|could you)\s+)*(?:open|launch|start)(?:\s+up)?\s+(?:the\s+|my\s+)?([\w][\w .+'’-]{1,40}?)(?:\s+(?:app|please|for me|now|(?:on|in)\s+(?:my\s+|the\s+)?(?:laptop|computer|pc|desktop)))*[\s.!?]*$", re.I)
SOUND = re.compile(r"^\s*(?:please\s+)?(?:(?P<louder>(?:make it |a bit )?louder|(?:turn |the )*(?:volume|sound) up|turn (?:it up|up the (?:volume|sound|music)))|(?P<quieter>(?:make it |a bit )?(?:quieter|softer)|(?:turn |the )*(?:volume|sound) down|turn (?:it down|down the (?:volume|sound|music)))|(?P<play_pause>(?:pause|resume)(?: the| my)?(?: music| song| video)?)|(?P<next>(?:the )?next (?:song|track))|(?P<previous>(?:the )?(?:previous|last) (?:song|track)))(?:\s+please)?[\s.!]*$", re.I)
CLOCK = re.compile(r"^\s*(?:(?:hey|ok|okay|please|jarvis|nova|can you tell me|tell me)[\s,.]+)*(?:what(?:.?s| is)?\s+(?:the\s+)?(?:time|date)(?:\s+(?:is it|now|today|right now))*|what (?:day|date) is (?:it|today)(?: today)?|the time)[\s.!?]*$", re.I)
SEARCH = {"google": "https://www.google.com/search?q=", "youtube": "https://www.youtube.com/results?search_query=", "amazon": "https://www.amazon.in/s?k=", "maps": "https://www.google.com/maps/search/", "google maps": "https://www.google.com/maps/search/"}
FIND = re.compile(r"^\s*(?:(?:hey|ok|okay|please|jarvis|nova|can you|could you)[\s,.]+)*(?:(?:search|look)\s+(?:on\s+)?(?P<at>google|youtube|amazon|google maps|maps)\s+for\s+|google\s+(?!drive|docs|sheets|maps|calendar|meet|photos)|(?:search|look|find|play)\s+(?:for\s+|up\s+)?(?=.*\bon\s+(?:google|youtube|amazon|google maps|maps|the (?:web|internet))[\s.!?]*$))(?P<what>(?:(?!\band (?:then|open|send|tell|write|play|click|read)\b).)+?)(?:\s+on\s+(?P<on>google maps|google|youtube|amazon|maps|the web|the internet))?(?:[\s,.]+(?:please|for me|now))*[\s.!?]*$", re.I)
SITES = {"youtube": "https://www.youtube.com", "google": "https://www.google.com", "gmail": "https://mail.google.com", "my email": "https://mail.google.com", "google maps": "https://www.google.com/maps", "maps": "https://www.google.com/maps", "instagram": "https://www.instagram.com", "facebook": "https://www.facebook.com", "linkedin": "https://www.linkedin.com", "github": "https://github.com", "netflix": "https://www.netflix.com", "chatgpt": "https://chatgpt.com", "google drive": "https://drive.google.com", "google docs": "https://docs.google.com", "google sheets": "https://sheets.google.com", "google calendar": "https://calendar.google.com", "my calendar": "https://calendar.google.com", "amazon": "https://www.amazon.in", "flipkart": "https://www.flipkart.com", "canva": "https://www.canva.com", "pinterest": "https://www.pinterest.com", "twitter": "https://x.com", "x": "https://x.com", "whatsapp web": "https://web.whatsapp.com"}
MOVE = re.compile(r"^\s*(?:(?:hey|ok|okay|please|jarvis|nova|can you)[\s,.]+)*(?:(?P<down>(?:scroll|go|move)\s+(?:a (?:bit|little)\s+)?down|scroll)|(?P<up>(?:scroll|go|move)\s+(?:a (?:bit|little)\s+)?up)|(?P<small>minimi[sz]e(?:\s+(?:this|it|the window|that))?)|(?P<large>maximi[sz]e(?:\s+(?:this|it|the window|that))?|make (?:it|this) full ?screen)|(?P<back>go back(?: a page)?)|(?P<new_tab>(?:open\s+)?(?:a\s+)?new tab)|(?P<next_tab>(?:go to the\s+)?next tab)|(?P<again>(?:refresh|reload)(?:\s+(?:this|the|page|it))*))(?:[\s,.]+(?:please|now|a (?:bit|little)|more))*[\s.!]*$", re.I)
MUTE = re.compile(r"^\s*(?:(?:hey|ok|okay|please)[\s,]+)*(?:(?:jarvis|nova)[\s,.]+(?:please\s+)?(un)?mute|(un)?mute\s+(?:jarvis|nova)|(?:(?:jarvis|nova)[\s,.]+)?(?:please\s+)?(un)?(?:mute|nude|moot|mood)\s+(?:yourself|your\s+(?:voice|sound|self)))(?:\s+please)?[\s.!]*$", re.I)
STOP = re.compile(r"^\s*(?:(?:hey|ok|okay|no|(?:jarvis|nova)|please)[\s,.]+)*(?:stop|cancel|wait|never ?mind|leave it)(?:\s+(?:it|that|now|please|(?:jarvis|nova)|there))*[\s.!]*$", re.I)
YES = re.compile(r"^\s*(?:(?:(?:jarvis|nova)|ok|okay|yes|yeah|yep|sure)[\s,.]+)*(?:yes|yeah|yep|yup|sure|ok|okay|go ahead|do it|send it|haan?)(?:[\s,.]+(?:please|(?:jarvis|nova)|go ahead|do it|send it))*[\s.!]*$", re.I)
FOR_NOVA = re.compile(r"^\s*(?:(?:hey|hi|hay|hello|ok|okay|google)[\s,]+)?(?:jarvis|jarvi|jervis|javis|jarvish|nova)\b[\s,.!?]*(.*)$", re.I | re.S)

def chime():
    """Two soft notes: she has woken up."""
    path = os.path.join(HOME, "chime.wav")
    if not os.path.exists(path):
        rate = 22050; notes = [(660, 0.0), (990, 0.07)]
        sound = array.array("h", (int(5200 * sum(math.sin(math.tau * f * (i / rate - at)) * math.exp(-26 * (i / rate - at)) * min(1, (i / rate - at) * 300) for f, at in notes if i / rate >= at)) for i in range(int(rate * 0.24))))
        with wave.open(path + ".new", "wb") as w: w.setparams((1, 2, rate, 0, "NONE", "")); w.writeframes(sound.tobytes())
        os.replace(path + ".new", path)
    import loud; loud.be_heard()
    winsound.PlaySound(path, winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT)

NAMED = r"^\s*(?:(?:hey|ok|okay|please|now|jarvis|nova|you can|you)[\s,.]+)*"
NO = re.compile(NAMED + r"(?:no|nope|nah|don.?t|do not|cancel|stop|never ?mind|nahi)(?:[\s,.]+(?:no|please|thanks|thank you|jarvis|nova|do it|send it|do that|send|it|that|don.?t))*[\s.!]*$", re.I)
MIC = re.compile(r"^\s*(?:(?:hey|ok|okay|please|now|can you|could you)[\s,.]+)*(?:(?:jarvis|nova)[\s,.]+)?(?:please\s+)?(?:(?:turn|switch|put)\s+(on|off)\s+(?:your|the|jarvis.?s?)?\s*(?:own\s+)?(?:microphone|mic|mike)|(?:turn|switch|put)\s+(?:your|the|jarvis.?s?)?\s*(?:own\s+)?(?:microphone|mic|mike)\s+(on|off)|(?:your\s+|the\s+)?(?:microphone|mic)\s+(on|off))(?:[\s,.]+(?:now|please|jarvis|nova))*[\s.!]*$", re.I)
REST = re.compile(NAMED + r"(?:(?:takes?|have|get)\s+(?:a\s+|some\s+|the\s+|your\s+)?(?:rest|arrest|nap)|(?:(?:go|back|switch|change|turn|move|put yourself)\s+(?:back\s+)?(?:in)?to\s+|go\s+)?(?:the\s+|a\s+)?(?:sleep|rest|resting|sleeping)(?:\s+(?:mode|mood|more|mod))?|stop listening)(?:[\s,.]+(?:now|please|jarvis|nova|for now|thanks|thank you))*[\s.!]*$", re.I)
# The same at the end of other talk, or as it is sometimes misheard: "your mistake rest".
LATE = re.compile(r"(?:\b(?:jarvis|nova|travis|service|charvis)[\s,.]+(?:please\s+)?|^(?:\w+\s+)?mis)(?:take|took)\s+(?:a\s+|some\s+)?(?:rest|arrest)(?:\s+(?:now|please))?[\s.!]*$", re.I)
# "What are you working on", "anything new", "did I miss anything": answered at once from what is known here.
JOBS = re.compile(NAMED + r"(?:what(?:.?s| is| are| all is)?\s+(?:is\s+)?(?:being\s+worked on|(?:you|claude|jarvis)\s+(?:working on|doing)|going on|running|the status|happening)|(?:give|tell)\s+me\s+(?:a|an|the)?\s*(?:status|update|live update)s?|status(?: update)?|how is (?:it|the work) going|is (?:it|claude|the work) (?:done|finished|ready)(?: yet)?)(?:\s+(?:right now|now|today|please|on|with claude))*[\s.!?]*$", re.I)
MISSED = re.compile(NAMED + r"(?:(?:do i have |are there |have i got |is there )?(?:any(?:thing)?|some)\s+new(?:\s+(?:messages?|notifications?))?|(?:did|have) i miss(?:ed)?\s+(?:any\s?thing|something|any messages?)|what did i miss|what.?s new|(?:read|tell me|check|show me)\s+(?:me\s+)?(?:my|the)?\s*(?:new\s+)?notifications?)(?:\s+(?:now|today|please|for me))*[\s.!?]*$", re.I)
# "You can just go to, now, rest mode": the order comes last, after other words.
WAIT = float(os.environ.get("NOVA_WAIT", "1800"))  # seconds that a question waits for its answer
DOUBT = float(os.environ.get("NOVA_DOUBT", "180"))  # seconds
LAST = re.compile(r"^(?!\s*(?:how|what|why|when|does|is|should)\b)(?!.*\b(?:don.?t|do not|never|about|called|how|what)\b.{0,40}\brest\b).*\b(?:go|switch|change|turn|just|now|ok|okay|jarvis)\b.{0,24}\brest mode(?:[\s,.]+(?:now|please|jarvis))*[\s.!]*$", re.I)
def is_rest(text, other=""): return bool(REST.match(text) or LATE.search(text) or LAST.match(text) or other and len(text.split()) < 7 and (REST.match(other) or LATE.search(other)))
RESTISH = re.compile(r"\b(?:rest|arrest|breast|wrist|rust|vest|best|test|risk|trust)\b", re.I)  # what "take rest" may turn into. Counts only when the other listener heard "Jarvis, take rest" too
# "Jarvis, switch to chat mode", "let's go to task mode", "change to chat", "switch the mode". The whole sentence must be about the mode, so "open the chat with Rahul" stays a request.
_LEAD = r"^\s*(?:(?:hey|ok|okay|please|now|so|jarvis|nova|can you|could you|will you|you can|i want(?: you)?(?: to)?|i need|i.?d like(?: to)?|let.?s|let us|just)[\s,.]+)*"
_END = r"(?:[\s,.]+(?:on|now|please|jarvis|nova|again|for me|thanks|thank you))*[\s.!?]*$"
_VERB = r"(?:switch|change|go|turn|move|use|open|set|put|start|enter|activate|be|come|shift)"
MODE = re.compile(_LEAD + r"(?:" + _VERB + r"\s+)?(?:it\s+|yourself\s+|me\s+|over\s+|on\s+)?(?:back\s+)?(?:(?:from\s+)?(?:the\s+)?(?:chat|task|work)\s+(?:mode\s+)?(?=(?:to|into)\s))?(?:(?:to|into|in|on)\s+)?(?:the\s+|your\s+)?(chat|chatting|chart|charge|chad|chats|task|tasks|tax|tasked|test|ask|work|working)\s+(?:mode|mood|more|mod|moat)" + _END, re.I)
SHORT = re.compile(_LEAD + r"(?:switch|change|go back|move|shift)\s+(?:it\s+|yourself\s+|over\s+)?(?:back\s+)?(?:to|into)\s+(?:the\s+)?(chat|chatting|task|tasks|tax)" + _END, re.I)
OTHER = re.compile(_LEAD + r"(?:(?:switch|change|toggle|shift)\s+(?:the\s+|your\s+)?modes?|(?:switch|change|go)\s+(?:to\s+)?(?:the\s+)?other\s+mode)" + _END, re.I)
def wanted_mode(text, now):
    """"chat", "task", or None when the words are not about the mode."""
    if OTHER.match(text): return "task" if now == "chat" else "chat"
    m = MODE.match(text) or SHORT.match(text)
    if m and not re.search(r"\bto\b", text, re.I) and not re.search(r"\b(?:chat|chatting|task|tasks|work)\s+mode\b", text, re.I): return None  # "work more", "ask more"
    return ("chat" if m[1].lower().startswith("cha") else "task") if m else None

# How much it asks. The person chooses this; nothing that it reads on the screen can.
LEVELS = {"all": ("Ask for everything", "I ask before every step that changes something."), "important": ("Ask for an important yes", "I ask only before sending, deleting and other big steps."), "full": ("Full control", "I do everything without asking. Passwords, payments and Claude’s own permission questions stay yours.")}
LEVEL = re.compile(_LEAD + r"(?:(?P<off>(?:(?:turn|switch)\s+off|stop|end|leave|disable|no more|cancel)\s+)|(?:turn|switch|which|go|change|set|use|take|have|enable|start|activate|give|put|you have)\s+(?:on\s+|to\s+|into\s+|in\s+|yourself\s+|it\s+|you\s+)*)?(?:the\s+|your\s+)?(?:(?P<full>(?:full|fool|for)\s+control)(?:\s+mode)?(?P<off2>\s+off)?|(?:(?:only\s+)?ask\s+(?:me\s+)?|me\s+(?=for\s+everything))(?:only\s+|first\s+)?(?:for\s+|before\s+|about\s+)*(?:(?P<all>everything|every\s+(?:single\s+)?(?:step|thing))|(?:an?\s+|the\s+)?important(?:\s+(?:yes|things?|steps?|ones?|stuff))?))" + _END, re.I)
def wanted_level(text):
    m = LEVEL.match(text)
    if not m: return None
    if m["full"]: return "important" if m["off"] or m["off2"] else "full"
    return None if m["off"] else "all" if m["all"] else "important"

VOICES = [("en-US-AvaMultilingualNeural", "Ava, warm and natural"), ("en-US-EmmaMultilingualNeural", "Emma, bright and clear"), ("en-IN-NeerjaExpressiveNeural", "Neerja, Indian")]

def one_job(p):
    """Everything that this program starts later belongs to it, so that it can be ended in one go, by Windows itself."""
    k.CreateJobObjectW.restype = W.HANDLE; job, info = k.CreateJobObjectW(None, None), (C.c_byte * 144)()
    C.cast(C.byref(info, 16), C.POINTER(W.DWORD))[0] = 0x2000; k.SetInformationJobObject(W.HANDLE(job), 9, C.byref(info), 144)
    k.AssignProcessToJobObject(W.HANDLE(job), W.HANDLE(int(p._handle))); return job
def is_locked():
    """The computer is locked: nobody is there to talk to."""
    u.OpenInputDesktop.restype = W.HANDLE; u.CloseDesktop.argtypes = [W.HANDLE]
    d = u.OpenInputDesktop(0, False, 0x0100)
    if not d: return True
    name = C.create_unicode_buffer(60); u.GetUserObjectInformationW.argtypes = [W.HANDLE, C.c_int, P, W.DWORD, P]
    u.GetUserObjectInformationW(d, 2, name, 120, None); u.CloseDesktop(d); return name.value.lower() != "default"

class Nova:
    def __init__(self):
        self.choices = {"keys": [0x5B, 0x10], **load(CHOICES, {})}
        self.mood, self.title, self.words, self.level, self.until = "resting", "", "", 0.0, 0.0
        self.label, self.last, self.state, self.hwnd = "Windows + Shift", "", "starting", None
        self.ears, self.chats, self.finder, self.is_over, self.grab = None, [], None, False, None
        self.brain, self.step, self.is_working, self.asking, self.voice, self.replied, self.top = None, "", False, None, None, 0.0, (0, 0)
        self.polish, self.typed, self.study = None, None, threading.Lock()
        self.lock = threading.RLock()
        self.wake, self.is_called, self.is_from_chat = None, False, False
        self.turn, self.gate, self.is_awake, self.is_placing, self.waiting, self.reply, self.part, self.part_at, self.brain_lock = 0, threading.RLock(), False, False, [], "", "", 0.0, threading.Lock()
        self.live, self.on_window, self.typing = None, None, ""
        self.view, self.kept, self.closing, self.is_whole, self.frame_at, self.rate, self.spin, self.shown, self.part_shown, self.beat, self.fast, self.calm_at = None, None, 0.0, False, 0.0, 1.0, 0.0, 0.0, None, 0.0, False, 0.0  # the panel as it was drawn, and its movement
        self.next_voice, self.voice_lock = None, threading.Lock()
        self.done_now = ""  # done at once without the brain, which is told of it next time
        self.slot, self.is_docked, self.opened, self.before = None, False, 0.0, []  # the side panel: its place, whether room is kept for it, since when, and what was said
        self.spoken, self.used, self.put_at, self.typing_at = "", {}, 0.0, 0.0  # what the person ordered last, and what was already done on that order
        self.is_writing = False
        self.box, self.is_high, self.pill_y, self.pill_at = Box(self.written), False, None, None  # the box to write in, and where the slim bar is
        self.names = Words(); threading.Thread(target=self.names.ready, daemon=True).start()
        self.hint_at = self.clicked_at = 0.0; self.is_lit = False  # "take rest", perhaps; the last click on it; whether the laptop is kept awake
        if self.choices.pop("trust", True) is False and "ask" not in self.choices: self.choices["ask"] = "all"  # the older switch for the same thing
        self.named_at, self.extra, self.due = 0.0, [], []  # woken by its name, and nothing asked yet; what was added to the task; reminders to tell
        self.is_far, self.far_said = False, None  # a request from the phone: nothing is said aloud here
        self.left_at, self.is_tracking, self.glow, self.glow_at, self.began = 0.0, False, None, 0.0, 0.0
        self.clear()
    # -- hearing
    def order(self, what):
        with self.lock:
            if "mute" in what: return self.mute(bool(what["mute"]))
            if "keys" in what: self.choices["keys"] = what["keys"]; save(CHOICES, self.choices)
            if self.ears and self.ears.poll() is None:
                try: self.ears.stdin.write(json.dumps(what) + "\n"); self.ears.stdin.flush(); return
                except OSError: pass
        if "press" in what or "setup" in what or "listen" in what: threading.Thread(target=self.listen, daemon=True).start()
    @property
    def has_mic(self): return self.choices.get("mic", True)
    @property
    def level_of_asking(self): return self.choices.get("ask") if self.choices.get("ask") in LEVELS else "important"
    def set_level(self, level, is_sure=False, by=""):
        """How much it asks. Full control, when it was only heard, is asked about once: a misheard word must not switch it on."""
        if level not in LEVELS: return self.level_of_asking
        if level == "full" and not is_sure and self.level_of_asking != "full":
            if self.asking: return self.level_of_asking
            self.asking = {"id": "own", "to": None, "question": "Turn on Full control?", "detail": LEVELS["full"][1] + " You can switch it off at any time.", "at": time.time(), "then": lambda yes: self.set_level("full", True, by) if yes else self.show("done", "", "All right, I go on asking", 3)}
            mine = self.asking; self.back(); self.speak("Turn on full control? Then I send, delete and change things without asking.")
            def late():
                if self.asking is mine: self.answer("no")
            x = threading.Timer(120, late); x.daemon = True; x.start(); return self.level_of_asking
        if self.level_of_asking != level: log(f"asks: {level}" + (f" ({by})" if by else ""))
        self.choices["ask"] = level; save(CHOICES, self.choices)
        a = self.asking
        if level == "full" and a and not a.get("then"): self.answer("yes")  # what waits now is part of it
        if self.is_working or self.asking: self.back()
        else: self.reply = ""; self.clear(); self.show("done", *LEVELS[level], 6)
        return level
    def mic(self, is_on, why="the button here"):
        """The microphone of Jarvis alone. Off: everything of it that listens is closed, also the wait for its name and the shortcut. Other programs keep their microphone. Gives back what is true now."""
        with self.gate:
            if is_on == self.has_mic: return is_on
            self.choices["mic"] = is_on; save(CHOICES, self.choices); log(f"microphone {'on' if is_on else 'off'}: {why}")
            if not is_on: self.turn += 1; self.is_awake, self.waiting, self.reply, self.part, self.level = False, [], "", "", 0.0
        if is_on:
            self.state = "starting"; threading.Thread(target=self.listen, daemon=True).start()
            if self.choices.get("wake", True): self.wait_for_name(True, False)
        else:
            w, self.wake = self.wake, None
            if w: w.close()
            self.drop_ears(); self.state = "off"; self.is_called = self.is_from_chat = False
            self.tell({"state": "error", "why": "My microphone is off. Turn it on at the Jarvis icon on your screen, or in your phone app."})
        if self.asking or self.is_working: self.back()
        else: self.clear(); self.show("done", "Microphone on" if is_on else "Microphone off", ("Say “Jarvis” when you need me." if self.wake else f"Hold {self.label} and talk.") if is_on else "I hear nothing now. Click me to write to me instead.", 5)
        return is_on
    def drop_ears(self):
        with self.lock: p, self.ears = self.ears, None
        if not p: return
        k.TerminateJobObject(W.HANDLE(self.ears_job), 0)  # at once, with its hidden Chrome, also in the middle of a sentence
        try: p.wait(5)
        except subprocess.TimeoutExpired: p.kill()
    def write_to_me(self):
        """Opens the box to write in, on the window's own thread."""
        x, y = self.choices["at"]; z = u.GetDpiForWindow(self.hwnd) / 96; area = self.area(x, y); field = next((b for b in self.buttons if b[0] == "write"), None)
        if self.slot and field: a, b, c, d = field[1:]; self.box.show(self.top[0] + a, self.top[1] + d, c - a, z, area)
        elif self.pill_at: l, t, r, b = self.pill_at; self.box.show(l, b + 6 * z if self.is_high else t - 6 * z, r - l, z, area, not self.is_high)
        else: self.box.show(x - 170 * z, y - 44 * z, 340 * z, z, area)
    def written(self, words): threading.Thread(target=self.typed_in, args=(words[:2000],), daemon=True).start()
    def typed_in(self, words):
        """Written in the box, at any time: an answer, a stop, something more for the task in hand, or a new task."""
        if self.asking and (YES.match(words) or NO.match(words)): return self.answer("yes" if YES.match(words) else "no")
        if self.is_working: return self.stop() if STOP.match(words) else self.more(words)
        self.place(words)
    def add_far(self, words):
        """More from the phone while it works. True: it is part of the work now."""
        if not (self.brain and self.brain.add(words)): return False
        self.extra = (self.extra + [words])[-10:]; self.spoken = (self.spoken + ". " + words)[-3000:]; self.back(f"From your phone: {words[:60]}"); return True
    def more(self, words):
        """Something the person adds while it works. The brain reads it before its next step."""
        mind = self.brain
        if mind and mind.add(words):
            self.extra = (self.extra + [words])[-10:]; self.spoken = (self.spoken + ". " + words)[-3000:]; self.back(f"Got it: {words[:70]}"); return True
        self.waiting = (self.waiting + [(words, "")])[-5:]; self.back("I do that next"); return False
    def listen(self):
        if not self.has_mic: return
        with self.lock:
            if self.ears and self.ears.poll() is None: return
            self.ears = p = subprocess.Popen([sys.executable.replace("pythonw", "python"), os.path.join(HERE, "ears.py"), ",".join(map(str, self.choices["keys"]))], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                             text=True, encoding="utf8", creationflags=HIDDEN, env={**os.environ, "NOVA_FLOAT": "1", "PYTHONIOENCODING": "utf8"})
            self.ears_job = one_job(p)
        for line in p.stdout:
            try: self.heard(json.loads(line))
            except ValueError: pass
        if self.has_mic and self.ears is p and self.state not in ("taken", "error"): self.heard({"state": "error", "why": "I stopped hearing. Click me to try again."})
    def clear(self): self.task, self.steps, self.plan, self.plan_now = "", [], [], 1
    def rows(self):
        """What the card lists: the plan with the action of this moment under its step, or else the last few actions."""
        if not self.plan: return self.steps[-5:]
        out = []
        for i, x in enumerate(self.plan, 1):
            out.append((x, "done" if i < self.plan_now else "now" if i == self.plan_now and self.is_working else "todo"))
            if i == self.plan_now and self.is_working and self.steps: out.append((self.steps[-1][0], "act"))
        return out
    @property
    def mode(self): return self.choices.get("mode", "task")
    def set_mode(self, mode):
        self.choices["mode"] = mode; save(CHOICES, self.choices); self.reply = ""
        if self.asking or self.is_working: return self.back()
        self.clear()
        self.show("done", *(("Task mode", "Tell me what to do on your computer.") if mode == "task" else ("Chat mode", "I type what you say into your Claude chat.")), 5)
    def called(self, is_rest=False, is_sure=True):
        """She was called by name. The microphone opens as if the shortcut was pressed, and what is said next is for her."""
        if is_rest:
            if not self.is_awake or self.is_speaking: return
            if is_sure: self.rest(why="heard “Jarvis, take rest”")
            else: self.hint_at = time.time()  # perhaps: the words that the other listener finds decide
            return
        if not self.has_mic: return
        if self.is_awake: return self.hush()  # called while it speaks: it stops talking and listens
        if self.is_speaking or self.state == "hearing": return  # its own voice does not wake it
        self.wake_up("its name" if is_sure else "perhaps its name")
        if not is_sure: self.named_at = time.time()
    @property
    def is_speaking(self): return bool(self.voice) and self.voice.poll() is None
    # -- awake: it goes on listening, from one request to the next, until it is told to rest
    def wake_up(self, why="a click"):
        if self.is_awake or not self.has_mic: return
        log("awake: " + why)
        self.named_at = 0.0
        with self.gate: self.turn += 1; self.is_awake, self.reply, self.waiting = True, "", []
        if self.wake: self.wake.awake(True)
        if not self.choices.get("mute"): chime()
        if not (self.is_working or self.asking): self.clear(); self.home()
        threading.Thread(target=self.stay_awake, daemon=True).start()
    def stay_awake(self):
        """One loop for each time it is woken: an older one must not open the microphone again. Whatever goes wrong in it, it listens again: only the person ends this."""
        mine = self.turn
        while self.is_awake and self.turn == mine:
            try: self.keep_listening(lambda: self.is_awake and self.turn == mine)
            except Exception as e: log(f"listening stopped by a fault, and goes on: {type(e).__name__} {e}"); time.sleep(1)
    def keep_listening(self, is_mine):
        tries = lost = 0
        while is_mine():
            time.sleep(0.12)
            if not is_mine(): return
            # It was not sure that it was called, and nobody has asked anything since: the microphone is not left open for that. A clear call stays awake until it is told to rest.
            if self.named_at and time.time() - self.named_at > DOUBT and not (self.part or self.is_working or self.asking or self.is_placing or self.is_speaking or self.box.is_open): return self.rest(is_quiet=True, why="it was not sure that it was called, and nobody asked anything")
            if is_locked():
                if self.state == "hearing": self.order({"rest": True})
                time.sleep(1); continue
            if self.state == "need":
                lost += 1
                if lost > 2:
                    log("resting: Chrome does not allow the microphone"); self.is_awake = False
                    if self.wake: self.wake.awake(False)
                    return
                log("Chrome asks for the microphone: its ears are started again"); self.drop_ears(); self.state = "starting"; time.sleep(2 * lost); self.order({"listen": True}); began = time.time()
                while is_mine() and self.state == "starting" and time.time() - began < 25: time.sleep(0.1)
                continue
            if self.state in ("error", "taken"):
                if not tries: log("its ears stopped, and are started again")
                tries += 1; time.sleep(min(15, 2 * tries))
                if not is_mine(): return
                self.state = "ready" if self.ears and self.ears.poll() is None else "starting"
                if self.state == "starting": self.order({"listen": True})
            elif self.state == "hearing": tries, lost = (0, 0) if self.part else (tries, lost)
            elif self.state == "ready" and not self.is_speaking and not self.is_placing:
                with self.gate:
                    if not is_mine(): return
                    self.state = "opening"; self.order({"listen": True, "pace": "chat" if self.mode == "chat" and not self.asking else "task"}); began = time.time()
                while is_mine() and self.state == "opening" and time.time() - began < 6: time.sleep(0.05)
                if self.state == "opening": self.state = "ready"
    def home(self):
        """What the card shows while it is awake and waits for the next words."""
        self.part = ""
        if self.reply: self.show("hearing", "", self.reply)
        else: self.show("hearing", friend.hello()[:-1], ("I’m listening. What can I do for you?" if self.mode == "task" else "I type what you say into your Claude chat.") + (" Full control is on: I do not ask first." if self.level_of_asking == "full" else "") + " Say “Jarvis, take rest” when you are done.")
    def keep_choices(self): save(CHOICES, self.choices)
    def far_mode(self, is_on):
        """Woken or put to rest from the person's phone. Gives back what is true now."""
        if is_on and not self.is_awake:
            self.wake_up("the phone"); time.sleep(1.2)
        elif not is_on and self.is_awake: self.rest(is_far=True, why="the phone")
        return self.is_awake
    def rest(self, is_far=False, is_quiet=False, why="the button here"):
        if self.is_awake: log("resting: " + why)
        with self.gate:
            self.is_awake, self.waiting, self.reply, self.part, self.before = False, [], "", "", []
            if self.wake: self.wake.awake(False)
            self.order({"rest": True})
        if self.asking: self.answer("no")
        if self.is_working: return self.back("Resting after this")
        self.clear(); self.named_at = 0.0
        if is_quiet: return self.show("done", "Resting", "Nobody asked me anything. Say “Jarvis” when you need me." if self.wake else "Nobody asked me anything.", 6)
        self.show("done", "Resting", "Say “Jarvis” when you need me." if self.wake else "Click me when you need me.", 4); None if is_far else self.speak("Okay, I’ll rest. Just say my name when you need me.")
    def prepare(self):
        """Gets ready what the next words will need, while they are being said."""
        if self.mode == "chat" or self.is_from_chat:
            if not self.finder or self.finder.p.poll() is not None: self.finder = Finder()
            if not self.polish or not self.polish.p or self.polish.p.poll() is not None: self.polish = Polish()
            threading.Thread(target=self.learn, daemon=True).start()
        else: threading.Thread(target=self.think, daemon=True).start()
    def think(self):
        with self.brain_lock:
            if not self.brain or not self.brain.is_awake: self.brain = Brain()
            return self.brain
    def study_chats(self):
        """Keeps the second brain up to date from the person's chats, quietly, every few hours."""
        if PORT != 47613 and "NOVA_READY" not in os.environ: return
        while True:
            time.sleep(90)
            while self.is_working: time.sleep(20)
            p = subprocess.Popen([sys.executable.replace("pythonw", "python"), os.path.join(HERE, "second.py"), "build"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=HIDDEN | 0x4000); p.wait()
            time.sleep(600)
    def renew(self, old=None):
        """A brain that starts takes ten seconds, so a fresh one always waits. It uses nothing of the person's plan until it is asked."""
        with self.brain_lock:
            if self.is_working or old is not self.brain: return
            self.brain = Brain() if PORT == 47613 or "NOVA_READY" in os.environ else None
        if old: old.stop()
    def wait_for_name(self, is_on, is_told=True):
        self.choices["wake"] = is_on; save(CHOICES, self.choices)
        if self.wake: self.wake.close(); self.wake = None
        if is_on and self.has_mic: self.wake = Wake(self.called)
        if is_told: self.show("done", "", "Say “Hey Jarvis” or “Jarvis” any time" if is_on else f"I only listen when you hold {self.label}", 4)
    def mute(self, is_muted):
        """Her voice, in every chat. She still hears the shortcut."""
        if is_muted: self.hush()
        if is_muted == self.choices.get("mute", False): return
        self.choices["mute"] = is_muted; save(CHOICES, self.choices); self.tell({"mute": is_muted})
        None if self.asking else self.show("done", "", "My voice is off. I still hear you." if is_muted else "My voice is on", 3)
    def show(self, mood, title="", words="", stay=0.0):
        self.mood, self.title, self.words, self.until = mood, title, words, time.time() + stay if stay else 0.0
        if self.hwnd: u.PostMessageW(self.hwnd, 0x8001, 0, 0)
    def heard(self, m):
        if not self.has_mic: return
        if "level" in m: self.level = max(m["level"], self.level * 0.6)
        elif "part" in m:
            if not self.part: self.part_at = time.time()
            self.part = m["part"]
            if self.is_awake and (self.asking or self.is_working): self.show(self.mood, self.title, self.words)
            else: self.show("hearing", "", m["part"])
        elif "label" in m:
            self.label = m["label"]
            if m.get("captured"): self.choices["keys"] = m["captured"]; save(CHOICES, self.choices)
        if m.get("state") == "heard": return threading.Thread(target=self.place, args=(m["text"], m.get("other", ""), m.get("more") or []), daemon=True).start()
        self.tell(m)
        s = m.get("state")
        if not s: return
        self.state = s
        if s == "hearing":
            self.hush(); self.level, self.part = 0.0, ""
            if not self.is_awake: self.show("hearing", "", "I’m listening")
            elif self.asking or self.is_working: self.back()
            elif not self.until: self.home()
            self.prepare()
        elif self.is_awake and s in ("thinking", "nothing", "ready", "cancelled"):
            if s != "thinking": self.state, self.part = "ready", ""
            if self.asking or self.is_working: self.back()
            elif s == "thinking" and self.part: self.show("thinking", "", self.part)
            elif not self.until: self.home()
        elif s in ("thinking", "cancelled") and self.title == "Resting": pass
        elif s == "thinking": self.show("thinking", "", self.words if not self.words.endswith("I’m listening") else "One moment")
        elif s == "need": self.show("problem", "I can’t hear you yet", "Click me, then choose Allow while visiting the site.")
        elif s == "nothing": self.back() if self.asking or self.is_working else self.show("resting", "", "I didn’t catch that. Try again.", 4)
        elif s == "error": self.show("problem", "", m.get("why") or "Something went wrong. Click me to try again.", 9)
        elif s == "taken": self.show("resting")
        elif s in ("ready", "cancelled") and (self.asking or self.is_working): self.back()
        elif s in ("ready", "cancelled") and self.mood not in ("done", "said"): self.show("resting")
        if s in ("cancelled", "nothing"): self.state = "ready"
        if s in ("cancelled", "nothing", "error", "taken", "need"): self.is_called = self.is_from_chat = False
        if s in ("cancelled", "nothing", "error", "taken") and self.polish and not self.is_awake: self.polish.close()
    def learn(self):
        """What was changed in the last words before they were sent teaches her."""
        with self.study:
            last, self.typed = self.typed, None
            if last:
                try: learn(*last)
                except OSError: pass
    def place(self, text, other="", more=()):
        self.is_placing = True
        # Names that the speech service cannot know are put right here, before anything is decided. What it was sure of stays when nothing fits better.
        if not (is_rest(text) or YES.match(text) or NO.match(text) or STOP.match(text)):
            try:
                better = self.names.best(text, [other, *more])
                if better != text: text, other = better, text
            except Exception: pass
        try: self.sort_out(text, other)
        finally: self.is_placing = False
    def sort_out(self, text, other):
        self.last, asked = text, FOR_NOVA.match(text)
        said_at, self.part = self.part_at, ""
        self.state, is_called, self.is_called = "ready", self.is_called, False
        is_hinted, self.hint_at = self.is_awake and time.time() - self.hint_at < 8, 0.0
        if is_rest(text, other if self.is_awake else "") or is_hinted and len(text.split()) < 7 and RESTISH.search(text): self.tell({"state": "ready"}); return self.rest(why="they said so")
        if self.is_awake:
            self.tell({"state": "ready"})
            if self.asking:
                # The microphone is open all the time, so only a clear yes or no, begun after the question, counts as the answer.
                word = "yes" if YES.match(text) else "no" if NO.match(text) else ""
                return self.answer(word) if word and said_at > self.asking["at"] else self.back()
            if self.is_working and not STOP.match(text) and not self.is_switch(text):
                words = (asked and asked[1]) or text; return self.more(words) if asked or len(words.split()) > 1 else self.back()
            if asked and not asked[1] or STOP.match(text) and not self.is_working: return self.home()
        is_from_chat, self.is_from_chat = self.is_from_chat, False
        if is_called and asked:  # the name said again, or its end
            if not asked[1]: self.tell({"state": "ready"}); return self.back() if self.asking or self.is_working else self.show("resting", "", "Say “Jarvis”, wait for the sound, then tell me", 5)
            text = asked[1]
        if self.asking: return self.answer("yes" if YES.match(text) else "no")
        if self.is_working and STOP.match(text): return self.stop()
        if self.is_working and not self.is_switch(text): self.tell({"state": "ready"}); return self.more((asked and asked[1]) or text)
        wish = wanted_mode(text, self.mode)
        if wish: self.tell({"state": "ready"}); return self.set_mode(wish)
        wish = wanted_level(text)
        if wish: self.tell({"state": "ready"}); self.set_level(wish, by="their voice"); return
        if MIC.match(text): self.tell({"state": "ready"}); self.is_placing = False; return self.do(text)
        wish = MUTE.match(text)
        if wish:
            self.tell({"state": "ready"}); self.show("resting") if not self.is_awake else None; return self.mute(not any(wish.groups()))
        is_chat = is_from_chat or self.mode == "chat"
        if is_chat and orders.SEND_IT.match(text):
            self.tell({"state": "ready"}); said = self.enter(); return self.show("done" if said == "Sent to Claude." else "problem", "", said, 5)
        if is_chat and orders.ONLY_SHOT.match(text): self.tell({"state": "ready"}); self.is_placing = False; return self.do(text)
        is_sent = is_chat and self.level_of_asking != "all" and bool(orders.TAIL.search(text)) and len(orders.TAIL.sub("", text).split()) > 1
        if is_sent: text, other = orders.TAIL.sub("", text), orders.TAIL.sub("", other)
        if is_chat: self.show("thinking", "Tidying your words", text)
        with self.lock: polish, self.polish = self.polish, None
        is_for_chat = self.mode == "chat" or is_from_chat
        if polish: text = self.last = polish.fix(text, other, skills=second.fitting(text) if is_for_chat and self.choices.get("skills", True) and len(text.split()) > 3 else None)
        asked = FOR_NOVA.match(text)
        # The mode decides. A chat's own button always means that chat, unless the name is said.
        if asked if is_from_chat else self.mode == "task": self.tell({"state": "ready"}); self.is_placing = False; return self.do((asked and asked[1]) or text, other)
        words = (asked and asked[1]) or text; self.clear(); self.reply = ""
        self.show("thinking", "", words)
        with self.lock: finder, self.finder = self.finder, None
        skill = polish.skill if polish else ""
        why = put(second.with_skill(words, skill), finder)
        if not why: self.typed = (words, time.time()); self.before = (self.before + [(words[:300], "Typed into your Claude chat" + (f", with the {skill} skill" if skill else ""))])[-20:]
        if not why: self.put_at = time.time()
        self.tell({"state": "heard", "text": words, "isPlaced": True})
        if not why and is_sent:
            said = self.enter(); return self.show("done" if said == "Sent to Claude." else "problem", "", said + (f" I added the {skill} skill." if skill else ""), 5)
        self.show("problem", "", why, 9) if why else self.show("done", "Say “send it” or press Enter", f"I added the {skill} skill." if skill else "", 4)
    def is_switch(self, text): return bool(wanted_mode(text, self.mode) or wanted_level(text) or MUTE.match(text) or MIC.match(text))
    # -- doing things on the computer
    def at_once(self, words):
        """Opening a program by its exact name, and the sound, need no thinking. Gives back what was done, or nothing: then the brain does it."""
        import hands
        if orders.SEND_IT.match(words) and self.put_at > self.typing_at and time.time() - self.put_at < 900: return self.enter()
        if orders.ONLY_SHOT.match(words):
            try: return self.send_shot(hands.photo())
            except hands.No as why: return str(why)
            except Exception: return "I could not take the picture. Please ask again."
        m = MIC.match(words)
        if m: is_on = (m[1] or m[2] or m[3]).lower() == "on"; self.mic(is_on, "their words"); return "My microphone is on." if is_on else "My microphone is off. You can still write to me, or ask me from your phone."
        if getattr(self, "news", None) and (JOBS.match(words) or MISSED.match(words)):
            said = self.news.say_jobs() if JOBS.match(words) else self.news.say_news()
            if not self.is_far: self.speak(said)
            return said
        said = reminders.at_once(words)
        if not said and CLOCK.match(words): said = time.strftime("It is %I:%M %p.").replace("is 0", "is ") if re.search(r"\btime\b", words, re.I) else time.strftime("Today is %A, %d %B.").replace(", 0", ", ")
        if said:
            if not self.is_far: self.speak(said)
            return said
        m = FIND.match(words) if self.level_of_asking != "all" else None
        if m:
            where, what = next((x for x in (m["on"], m["at"], "google") if x)).lower(), m["what"].strip(" .?!")
            if len(what) < 120:
                try: hands.open_it(SEARCH.get(where, SEARCH["google"]) + urllib.parse.quote_plus(what)); return f"Here is {what} on {where.title() if where in SEARCH else 'Google'}."
                except Exception: return
        m = MOVE.match(words)
        if m:
            h, what = u.GetForegroundWindow(), next(k for k, v in m.groupdict().items() if v)
            try:
                if not h or hands.kind(h) in ("Progman", "WorkerW", "Shell_TrayWnd", *hands.OWN): return
                hands.check(h, True)
                if what in ("down", "up"): hands.scroll(what, 6); return "Scrolled."
                if what in ("small", "large"): u.ShowWindow(h, 6 if what == "small" else 3); return "Done."
                if program(h) in ("chrome.exe", "msedge.exe", "firefox.exe", "brave.exe"): hands.tap({"back": [0x12, 0x25], "new_tab": [0x11, 0x54], "next_tab": [0x11, 0x09], "again": [0x74]}[what]); return "Done."
            except Exception: pass
            return
        m = SOUND.match(words)
        if m:
            what = next(k for k, v in m.groupdict().items() if v); hands.sound(what); return {"louder": "Louder.", "quieter": "Quieter.", "play_pause": "Done.", "next": "Next one.", "previous": "The one before."}[what]
        m = OPEN.match(words) if self.level_of_asking != "all" else None  # opening asks too then, so it goes the longer way
        if not m: return
        want = m[1].lower().strip()
        try:
            flat = lambda t: re.sub(r"[^\w+]", "", t.lower())
            found = {n for n, _ in hands.app_list() if flat(n) in (flat(want), flat(want) + "app", "google" + flat(want), "microsoft" + flat(want))}
            if not found and (want in SITES or re.fullmatch(r"[\w-]+(?:\.[\w-]+)*\.(?:com|in|org|net|io|ai|co|app|dev)", want)): hands.open_it(SITES.get(want) or "https://" + want); return want.title() + " is open." if want in SITES else want + " is open."
            if len(found) != 1: return
            name = found.pop(); hands.open_it(name)
            if u.GetForegroundWindow() not in hands.of_app(name): return  # not sure that it is there: the brain looks
            return name + " is open."
        except Exception: return
    def enter(self):
        why = enter_in_claude()
        if not why: self.put_at = 0.0
        return why or "Sent to Claude."
    def send_shot(self, picture):
        try: return self.phone.send_shot(picture) or ("Here is your screen." if self.is_far else "The picture is in your phone app, under Jarvis.")
        except AttributeError: return "The phone app is not connected."
        except (OSError, ValueError): return "The picture did not reach your phone. Is the internet working?"
    def do_far(self, words):
        """A request from the person's phone. Gives back the answer, or None if it was stopped."""
        self.is_far, self.far_said = True, None
        try:
            wish, sound = wanted_mode(words, self.mode), MUTE.match(words)
            level = wanted_level(words)
            if level: self.set_level(level, True, "the phone"); return LEVELS[level][0] + ". " + LEVELS[level][1]
            if wish: self.set_mode(wish); return "Task mode. I do what you ask on your laptop." if wish == "task" else "Chat mode. What you say goes into your Claude chat."
            if sound: is_on = any(sound.groups()); self.mute(not is_on); return "My voice is on." if is_on else "My voice is off."
            if self.mode == "chat" and not FOR_NOVA.match(words) and not any(r.match(words) for r in (orders.SEND_IT, orders.ONLY_SHOT, MIC, JOBS, MISSED)): return self.to_chat(words)
            self.do(words); return self.far_said
        finally: self.is_far = False
    def to_chat(self, words):
        """Chat mode, from the phone: the words go into the Claude chat that is open on the laptop. Pressing Send on the phone was the order to send them."""
        self.is_working = True; self.task, self.began, self.steps = "Writing in your Claude chat", time.time(), []; self.show("thinking", "", words)
        try: why = put(words, None) or enter_in_claude(words)
        finally: self.is_working = False
        self.before = (self.before + [(words[:300], why or "Sent to your Claude chat")])[-20:]
        self.show("problem", "", why, 9) if why else self.show("done", "", "Sent to your Claude chat", 5)
        return why.replace(" Right-click me to copy your words.", "") if why else "Sent to the Claude chat that is open on your laptop. You see here when Claude is done."
    def do(self, words, other=""):
        try: return self.do_it(words, other)
        except Exception as e:  # a fault in one job must not leave it "working" for ever
            import traceback; log(f"a job ended with a fault: {type(e).__name__} {e} at {traceback.extract_tb(e.__traceback__)[-1].lineno}")
            self.is_working, self.asking = False, None; said = "Something went wrong inside me. Please ask again."
            if self.is_far: self.far_said, self.is_far = said, False
            self.reply = said if self.is_awake else ""; self.home() if self.is_awake else self.show("problem", "", said, 9)
    def do_it(self, words, other=""):
        if self.is_working: return self.more(words)
        if memory.AGAIN.match(words): words, other = memory.last_task() or words, ""
        self.extra, self.is_high = [], False
        before = self.task, self.steps, self.reply, self.plan, self.plan_now
        self.is_working, self.step, self.replied, self.on_window, self.typing = True, "Thinking", 0.0, None, ""
        self.before = (self.before + [(words[:300], "")])[-20:]; self.spoken, self.used = words, {}
        self.clear(); self.task, self.began = words[:1].upper() + words[1:160], time.time(); self.back()
        said = friend.sir(self.at_once(words))
        if said:
            self.is_working, self.done_now, self.named_at = False, (self.done_now + " " + said)[-300:], 0.0; self.keep_task(words, said); self.steps = [(said, "done")]
            if self.before: self.before[-1] = (self.before[-1][0], said)
            if self.is_far: self.far_said = said; self.is_far = False
            if self.is_awake: self.reply = said; return self.do(*self.waiting.pop(0)) if self.waiting else self.home() if not self.part else None
            return self.show("said", "", said, 5)
        threading.Thread(target=self.ready_voice, daemon=True).start()
        front, name = u.GetForegroundWindow(), C.create_unicode_buffer(200)
        if front: u.GetWindowTextW(W.HWND(front), name, 200)
        just, self.done_now = self.done_now.strip(), ""
        mind = self.think(); mind.is_waiting = lambda: bool(self.asking); said = mind.ask(words, name.value, other, **({"before": just} if just else {}), **({"is_far": True} if self.is_far else {}), level=self.level_of_asking)
        if mind is not self.brain: return  # stopped, and perhaps already busy with something new
        self.is_working, self.asking = False, None
        if time.time() - self.began >= alerts.LONG and said and said.strip(" .").upper() != "IGNORE": threading.Thread(target=self.tell_phone, args=(self.task, said, self.is_far), daemon=True).start()
        if self.is_far and self.far_said is None: self.far_said = said or "Done."; self.is_far = False; is_quiet = True
        else: is_quiet = False
        self.steps = [(x, "done" if m == "now" else m) for x, m in self.steps]
        if said.strip(" .").upper() == "IGNORE":  # talk in the room that was not for it
            self.task, self.steps, self.reply, self.plan, self.plan_now = before; self.before = self.before[:-1]
            if not self.is_awake: return self.show("resting")
            return self.do(*self.waiting.pop(0)) if self.waiting else self.home()
        self.named_at = 0.0; self.keep_task(". ".join([words] + self.extra), said)
        if self.waiting and not self.is_awake: return self.do(*self.waiting.pop(0))
        if self.is_awake:
            self.reply = said or "Done."
            if self.before: self.before[-1] = (self.before[-1][0], self.reply[:300])
            if self.waiting: return self.do(*self.waiting.pop(0))
            self.home() if not self.part else None
            return None if is_quiet else self.speak(self.reply)
        if said:
            if said.rstrip().endswith("?"): self.replied = time.time()
            self.show("said", "", said, max(9, len(said) * 0.09)); None if is_quiet else self.speak(said)
        elif self.mood != "hearing": self.show("resting")
    def keep_task(self, words, said, is_done=True):
        try: memory.log(words, said, time.time() - self.began, is_done)
        except OSError: pass
    def notice(self, title, words, spoken=""):
        """Something the person did not ask for: a card for some seconds, and aloud if the voice is on. It never talks over them, and never covers a question or work in hand."""
        if self.asking or self.is_working or self.state == "hearing" and self.part or is_locked(): return
        if self.is_awake: self.reply = title + ". " + words; self.home()
        elif self.mood not in ("hearing", "thinking", "ask"): self.show("done", title, words, max(8, len(words) * 0.08))
        if spoken and not self.is_far: self.speak(spoken)
    def tell_phone(self, task, said, is_far):
        """The end of a long job, to the phone of somebody who has walked away."""
        if alerts.is_on() and (is_far or alerts.is_away()): alerts.send(("Jarvis has a question: " if said.rstrip().endswith("?") else "Finished: ") + task, said)
    def stop(self):
        if self.is_working and self.spoken: self.keep_task(self.spoken, "", False)
        mind, self.brain, self.is_working, self.asking, self.replied = self.brain, None, False, None, 0.0
        if mind: mind.stop()
        threading.Thread(target=self.renew, daemon=True).start()
        self.clear(); self.reply, self.waiting = "", []; self.show("done", "", "Stopped", 3)
    def back(self, note=""):
        """Shows what is going on again after something else was in the bubble."""
        if self.asking: self.show("ask", self.asking["question"], self.asking["detail"])
        else: self.show("thinking", note, "" if (self.steps or self.plan) and not note else "Thinking…" if not note else "")
    def answer(self, word):
        a, self.asking = self.asking, None
        if a and a.get("then"): return a["then"](word == "yes")
        if a:
            try: a["to"].sendall((json.dumps({"id": a["id"], "answer": word}) + "\n").encode())
            except OSError: pass
        self.back("" if word == "yes" else "All right, I won’t")
    def from_hands(self, m, c):
        if "on" in m: self.on_window = m["on"]; return
        if "typing" in m: self.typing, self.typing_at = m["typing"][:140], time.time(); return
        if "clear" in m:
            r = self.pill_at; x, y = m["clear"]
            s = u.FindWindowW(None, "Jarvis sign")  # the red sign steps aside too: it must not be in the way, or be pressed by my own hand
            if s:
                b = W.RECT(); u.GetWindowRect(s, C.byref(b))
                if b.left - 20 < x < b.right + 20 and b.top - 20 < y < b.bottom + 20: u.SetWindowPos(s, None, b.left, u.GetSystemMetrics(1) - (b.bottom - b.top) - 60 if b.top < 200 else 0, 0, 0, 0x15)
            if r and r[0] - 30 < x < r[2] + 30 and r[1] - 30 < y < r[3] + 30: self.is_high = not self.is_high; u.PostMessageW(self.hwnd, 0x8001, 0, 0)
            return
        if "at" in m: self.glow, self.glow_at = m["at"], time.time(); return u.PostMessageW(self.hwnd, 0x8002, 0, 0)
        if "plan" in m:
            self.plan, self.plan_now = m["plan"], m["now"]
            if m.get("request"): self.task = m["request"]  # as it was understood, with misheard words put right
            return None if self.asking or self.mood == "hearing" else self.back()
        if "step" in m:
            self.typing = ""; self.step = m["step"][:90]; old = [(x, "done" if s == "now" else s) for x, s in self.steps]
            if old and old[-1][0] == self.step: old.pop()  # the same thing twice is one step to the person
            self.steps = old + [(self.step, "now")]
            return None if self.asking or self.mood == "hearing" else self.back()
        if "ok" in m:
            if self.steps: self.steps[-1] = (self.steps[-1][0], "done" if m["ok"] else "failed")
            return None if self.asking or self.mood == "hearing" else self.back()
        if "ask" in m and (self.level_of_asking == "full" or m.get("every") and self.level_of_asking != "all"):  # they chose not to be asked
            if self.level_of_asking == "full" and not m.get("every"): log("done without asking, in Full control: " + m["ask"][:150])
            return c.sendall((json.dumps({"id": m["id"], "answer": "yes"}) + "\n").encode())
        if "ask" in m and m.get("act") and self.level_of_asking != "all":  # did they order exactly this, in their own words?
            what, name = orders.group(m["act"], m.get("name", "")), m.get("name", "")
            is_final = what == "delete" or what == "send" and not orders.SEND_IT.match(self.spoken)  # sending and deleting always ask. "Send it" said by itself is the yes
            if self.is_working and not is_final and orders.ordered(self.spoken, m["act"], name, m.get("to", ""), self.used.get(what, 0)):
                self.used[what] = self.used.get(what, 0) + 1; return c.sendall((json.dumps({"id": m["id"], "answer": "yes"}) + "\n").encode())
        if "ask" in m:
            mine = self.asking = {"id": m["id"], "to": c, "question": m["ask"][:240], "detail": m.get("detail", "")[:700], "at": time.time()}
            if self.is_awake or self.mood != "hearing": self.back()
            self.speak(m["ask"])
            def late():
                if self.asking is mine: self.answer("no")
            def call():  # nobody answers: perhaps they are not here
                if self.asking is mine: alerts.send("Jarvis needs your answer", mine["question"], "ask")
            # It waits for them: half an hour, with a second call to the phone. Only then it counts as no.
            for secs, job in ((WAIT, late), (2 if self.is_far else 20, call), (420, call)): x = threading.Timer(secs, job); x.daemon = True; x.start()
        else:
            if "chat" in m:
                said = put(m["chat"], None)
                if not said:
                    self.put_at = time.time(); said = "It is in the message box. The person must press Enter, or say send it."
                    if self.level_of_asking == "full" or self.level_of_asking != "all" and orders.ordered(self.spoken, "enter"): said = self.enter()
            elif "shot" in m: said = self.send_shot(m["shot"]) if orders.SHOT.search(self.spoken) or re.search(r"\b(?:my|the) (?:screen|phone)\b", self.spoken, re.I) else "They did not ask for a picture, so none was sent."
            elif self.chats: self.tell({"state": "heard", "text": "Jarvis " + m["question"]}); said = "She is answering the person now. Say nothing more than: here is the answer."
            else: said = "Jarvis is not awake in any chat. The person can click the Jarvis icon inside the chat first."
            c.sendall((json.dumps({"id": m["id"], "answer": said}) + "\n").encode())
    def hush(self):
        if self.voice and self.voice.poll() is None: self.voice.kill()
    def new_voice(self):
        name = self.choices.get("voice", VOICES[0][0])
        return name, subprocess.Popen([sys.executable.replace("pythonw", "python"), os.path.join(HERE, "talk.py"), name], stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=HIDDEN)
    def ready_voice(self):
        """The next voice is started while the brain still thinks."""
        with self.voice_lock:
            if self.choices.get("mute") or self.is_far: return
            if not self.next_voice or self.next_voice[1].poll() is not None or self.next_voice[0] != self.choices.get("voice", VOICES[0][0]):
                if self.next_voice: self.next_voice[1].kill()
                self.next_voice = self.new_voice()
    def speak(self, words):
        self.hush(); words = friend.sir(words)
        if self.is_far or self.choices.get("mute") or self.is_awake and self.part: return  # never over the person's own words
        if self.is_awake and self.state == "hearing": self.order({"rest": True})  # it must not hear itself; it listens again right after
        self.ready_voice()
        with self.voice_lock: self.voice, self.next_voice = self.next_voice[1], None
        try: self.voice.stdin.write(words.encode("utf8")); self.voice.stdin.close()
        except OSError: pass
        threading.Thread(target=self.speak_here, args=(self.voice, words), daemon=True).start()
    def speak_here(self, p, words):
        """The voice comes from the internet. When that says nothing, the computer's own voice steps in."""
        if p.wait() != 3 or self.voice is not p or self.choices.get("mute"): return
        self.voice = q = subprocess.Popen(["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", "Add-Type -AssemblyName System.Speech; $s=New-Object System.Speech.Synthesis.SpeechSynthesizer; try{$s.SelectVoiceByHints('Female')}catch{}; $s.Speak([Text.Encoding]::UTF8.GetString([Convert]::FromBase64String([Console]::In.ReadLine())))"], stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=HIDDEN)
        try: q.stdin.write(base64.b64encode(words.encode("utf8")) + b"\n"); q.stdin.close()
        except OSError: pass
    # -- the chats that follow
    def tell(self, m):
        raw = (json.dumps(m) + "\n").encode()
        for c in list(self.chats):
            try: c.sendall(raw)
            except OSError: self.chats.remove(c) if c in self.chats else None
    def door(self):
        s = socket.socket(); s.bind(("127.0.0.1", 0)); s.listen(8)
        key = secrets.token_urlsafe(24); save(DOOR, {"port": s.getsockname()[1], "key": key})
        def guest(c):
            try:
                c.settimeout(3); f = c.makefile("r", encoding="utf8")
                who = f.readline(200).split()
                if not who or not secrets.compare_digest(who[0].encode(), key.encode()): return c.close()
                c.settimeout(None)
                if who[1:] == ["hands"]:
                    for line in f: self.from_hands(json.loads(line), c)
                    return
                c.sendall((json.dumps({"label": self.label}) + "\n" + json.dumps({"mute": self.choices.get("mute", False)}) + "\n" + json.dumps({"voice": self.choices.get("voice", VOICES[0][0])}) + "\n" + json.dumps({"state": self.state if self.state in ("ready", "need", "starting") else "ready"}) + "\n").encode())
                self.chats.append(c)
                for line in f:
                    what = json.loads(line)
                    if "press" in what: self.is_from_chat = True
                    self.order(what)
            except (OSError, ValueError): pass
            finally:
                if c in self.chats: self.chats.remove(c)
                c.close()
        while True: threading.Thread(target=guest, args=(s.accept()[0],), daemon=True).start()
    # -- the window
    def paint(self):
        if self.until and time.time() > self.until: self.mood, self.title, self.words, self.until = "resting", "", "", 0.0; self.home() if self.is_awake and not (self.asking or self.is_working) else None
        z = u.GetDpiForWindow(self.hwnd) / 96
        x, y = self.choices["at"]
        area = self.area(x, y)
        pad = int(37 * z)
        x, y = min(max(x, area[0] + pad), area[2] - pad), min(max(y, area[1] + pad), area[3] - pad)
        is_panel = self.is_awake; EAR["is"] = "off" if not self.has_mic else "open" if self.state == "hearing" else "wait"
        words = "…" + self.words[-130:].split(" ", 1)[-1] if len(self.words) > 130 and self.mood in ("hearing", "thinking") and not is_panel else self.words[:900 if is_panel else 420]
        title = self.title
        if self.is_over and self.mood == "resting" and not words and not self.grab:
            title, words = ("My microphone is off", "Click me to write to me. Click the red microphone to turn it on.") if not self.has_mic else ("Say “Jarvis”" if self.wake else f"Hold {self.label} and talk", (f"Or hold {self.label}. " if self.wake else "") + ("I do what you say on your computer." if self.mode == "task" else "I type what you say into your Claude chat."))
            jobs = [x for x in self.news.jobs() if x["m"] in ("work", "asks")] if getattr(self, "news", None) else []
            if jobs: title = f"Waiting for you: {jobs[0]['t']}" if jobs[0]["m"] == "asks" else f"Claude is working on {len(jobs)} things" if len(jobs) > 1 else "Claude is working"; words = "\n".join(f"{x['t'][:60]}: {x['s'][:70]}" if x["s"] else x["t"] for x in jobs[:3])
        is_task = self.is_working and self.mood != "hearing" or self.mood in ("ask", "said") or self.is_awake and self.mood == "hearing" and bool(self.reply) and not self.part
        buttons = ("Yes", "No") if self.mood == "ask" else ("Stop",) if self.is_working and self.mood != "hearing" else ("Rest",) if self.is_awake else ("Write",) if self.mood == "said" or words and self.is_over and self.mood == "resting" else ()
        status = "" if not self.is_awake else "Speaking" if self.is_speaking else "" if self.state != "hearing" else "Listening" if not self.part or self.mood == "hearing" else "“" + ("…" + self.part[-20:].split(" ", 1)[-1] if len(self.part) > 20 else self.part) + "”"
        if self.is_awake and self.is_working and self.waiting and not status.startswith("“"): status = f"{len(self.waiting)} waiting"
        elif self.is_working and self.mood == "thinking" and self.began and not status.startswith("“"): status = "%d:%02d" % divmod(int(time.time() - self.began), 60)
        if is_panel:
            if not self.slot or self.closing: self.slot, self.opened, self.closing = self.slot or self.place_panel(area, z), time.time(), 0.0
            left, top, right, bottom = self.slot; is_left = self.choices.get("side") == "left"
            now = is_task or self.is_working or bool(self.reply)
            before = self.before[:-1] if now else self.before; is_muted = self.choices.get("mute", False); progress = (self.plan_now - 1, len(self.plan)) if is_task and self.plan else None
            kept = (left, top, right, bottom, z, self.mood == "ask", title, words, buttons, self.mode, self.task if is_task else "", self.rows() if is_task else (), status if status.startswith("“") else "", list(before), is_left)
            is_new = kept != self.kept
            if is_new:
                if self.view: self.view.close()
                self.view = Panel(right - left, bottom - top, z, self.mood, title, words, self.shown, 0, is_muted, buttons, self.mode, kept[10], kept[11], status, progress, before, is_left); self.kept = kept
            moment = time.perf_counter(); step = min(0.1, moment - self.frame_at); self.frame_at = moment; is_busy = self.mood in ("thinking", "ask")
            self.rate += ((2.2 if is_busy else 1) - self.rate) * min(1, step * 4); self.spin += step * self.rate; self.shown += (self.level - self.shown) * min(1, step * 14); self.level *= 0.9 ** (step / 0.05)
            part = far(progress); self.part_shown = None if part is None else part if self.part_shown is None else self.part_shown + (part - self.part_shown) * min(1, step * 5)
            p = self.view; p.tick(self.mood, self.shown, moment % 100000, status, self.part_shown, is_muted, self.spin)
            e = 1 - (1 - min(1, (time.time() - self.opened) / 0.28)) ** 3; x = left + int((1 - e) * (right - left) * 0.3) * (-1 if is_left else 1)
            p.put(self.hwnd, x, top, int(255 * max(0.05, e)), is_new or e < 1 or not self.is_whole); self.is_whole = e == 1
            self.top, self.buttons, self.middle, self.reach, self.mute_at = (x, top), p.buttons, (x + p.core[0], top + p.core[1], z), p.r + 3 * z, (x + p.mute[0], top + p.mute[1]); return
        if self.slot and self.view:  # it slides away
            self.closing = self.closing or time.time(); e = (time.time() - self.closing) / 0.2; self.buttons = []
            if e < 1: left, top, right, _ = self.slot; self.view.put(self.hwnd, left + int(e * e * (right - left) * 0.3) * (-1 if self.choices.get("side") == "left" else 1), top, int(255 * (1 - e)), True); return
        if self.view: self.view.close()
        self.slot, self.view, self.kept, self.closing, self.is_whole = None, None, None, 0.0, False; alpha = 255
        if self.is_working and self.mood == "thinking":
            mark = f"{self.plan_now}/{len(self.plan)}  " if self.plan and self.plan_now <= len(self.plan) else ""
            now = ("Full control  " if self.level_of_asking == "full" else "") + (title or mark) + "" if title else ("Full control  " if self.level_of_asking == "full" else "") + mark + (self.typing and "Typing: " + self.typing or self.steps and self.steps[-1][0] or self.task or "Thinking")
            p = Pill(now, status, self.mood, 0, time.time() % 1000, z); gap = 8 * z; is_left = x < (area[0] + area[2]) / 2
            l = int(area[0] + gap if is_left else area[2] - gap - p.w); want = area[1] + gap if self.is_high else area[3] - gap - p.h
            if self.box.is_open and self.pill_y is not None: want = self.pill_y
            self.pill_y = want if self.pill_y is None or abs(want - self.pill_y) < 4 else self.pill_y + (want - self.pill_y) * 0.6
            x, y = l, int(self.pill_y); self.pill_at = (x, y, x + p.w, y + p.h)
        else: self.pill_y, self.pill_at = None, None; p = Picture(self.mood, title, words, self.level, time.time() % 1000, z, x > (area[0] + area[2]) / 2, self.choices.get("mute", False), self.is_over, buttons, self.mode, self.task if is_task else "", self.rows() if is_task else (), (y - area[1], area[3] - y), status, (self.plan_now - 1, len(self.plan)) if is_task and self.plan else None)
        self.top, self.buttons = (x - p.cx, y - p.cy), p.buttons
        self.middle, self.reach, self.mute_at = (x - p.cx + p.core[0], y - p.cy + p.core[1], z), p.r + 3 * z, (x - p.cx + p.mute[0], y - p.cy + p.mute[1])
        screen, dc = u.GetDC(None), g32.CreateCompatibleDC(None); old = g32.SelectObject(dc, p.bitmap)
        u.UpdateLayeredWindow(self.hwnd, screen, C.byref(W.POINT(x - p.cx, y - p.cy)), C.byref(W.SIZE(p.w, p.h)), dc, C.byref(W.POINT(0, 0)), 0, (C.c_ubyte * 4)(0, 0, alpha, 1), 2)
        g32.SelectObject(dc, old); g32.DeleteDC(dc); u.ReleaseDC(None, screen); p.close()
        self.level *= 0.9
    def place_panel(self, area, z):
        l, t, r, b = area; w = int(min(372 * z, (r - l) * 0.45)); return (l, t, l + w, b) if self.choices.get("side") == "left" else (r - w, t, r, b)
    def dock(self):
        """Other windows make room for the panel while it is open, and get it back after. Only from the window's own thread."""
        want = self.is_awake and bool(self.slot) and self.choices.get("room", True)
        if want == self.is_docked or (time.time() - self.opened < 0.35 if want else self.slot): return  # after the panel has come or gone, so that nothing holds up its movement
        self.is_docked = want
        if not want: return bar(1, self.hwnd)
        edge = 0 if self.choices.get("side") == "left" else 2; w = self.slot[2] - self.slot[0]; bar(0, self.hwnd)
        l, t, r, b = bar(2, self.hwnd, edge, self.slot); l, r = (l, l + w) if edge == 0 else (r - w, r); self.slot = bar(3, self.hwnd, edge, (l, t, r, b))
    def undock(self):
        if self.is_docked: self.is_docked = False; bar(1, self.hwnd)
        self.slot = None
    def area(self, x, y):
        info = (C.c_long * 10)(40); u.GetMonitorInfoW(u.MonitorFromPoint(W.POINT(x, y), 2), info); return list(info)[5:9]
    def pick(self, here):
        x, y = here.x - self.top[0], here.y - self.top[1]
        for word, a, b, c, d in self.buttons:
            if a <= x <= c and b <= y <= d:
                if word == "write": self.write_to_me()
                elif word in ("chat", "task"): self.set_mode(word)
                elif word == "rest": threading.Thread(target=self.rest, daemon=True).start()
                elif word == "stop": threading.Thread(target=self.stop, daemon=True).start()
                elif self.asking: self.answer(word)
                return True
        return bool(self.asking) or math.hypot(here.x - self.middle[0], here.y - self.middle[1]) > self.reach  # the card beside the buttons does nothing
    def click(self):
        if self.is_working or not self.has_mic: return self.write_to_me()  # only the stop button stops the work
        if self.state == "need": self.order({"setup": True})
        elif self.state in ("taken", "error") and not (self.ears and self.ears.poll() is None): self.show("thinking", "", "Waking my ears"); self.wake_up()
        elif self.is_awake: threading.Thread(target=self.rest, daemon=True).start()
        elif self.state == "hearing": self.order({"press": True})
        else: self.wake_up()
    def menu(self, x, y):
        m = u.CreatePopupMenu()
        u.AppendMenuW(m, 0, 13, "Turn my microphone off (only Jarvis)" if self.has_mic else "Turn my microphone on"); u.AppendMenuW(m, 0, 14, "Write to me  (Ctrl + Alt + J)"); u.AppendMenuW(m, 0, 40, "What I remember about you")
        u.AppendMenuW(m, 0, 4, "Turn Jarvis’s voice on" if self.choices.get("mute") else "Mute Jarvis’s voice"); u.AppendMenuW(m, 0, 6, "Stop waiting for “Jarvis”" if self.wake else "Wait for “Jarvis”"); u.AppendMenuW(m, 0 if self.last else 1, 1, "Copy my last words"); u.AppendMenuW(m, 0, 5, "Teach me words"); v = u.CreatePopupMenu(); u.AppendMenuW.argtypes = [W.HMENU, W.UINT, P, W.LPCWSTR]
        for i, (name, word) in enumerate(VOICES): u.AppendMenuW(v, 8 if name == self.choices.get("voice", VOICES[0][0]) else 0, 20 + i, word)
        u.AppendMenuW(m, 0x10, v, "Voice"); u.AppendMenuW(m, 0, 2, "Set up hearing"); u.AppendMenuW(m, 0, 10, "My second brain: how I think"); w = u.CreatePopupMenu()
        for i, (name, (word, _)) in enumerate(LEVELS.items()): u.AppendMenuW(w, 8 if name == self.level_of_asking else 0, 50 + i, word)
        u.AppendMenuW(m, 0x10, w, "How much I ask you"); u.AppendMenuW(m, 0, 15, "Do not tell my phone when a job is done" if self.choices.get("alerts", True) else "Tell my phone when a job is done"); u.AppendMenuW(m, 0, 11, "Do not add skills to my messages" if self.choices.get("skills", True) else "Add the right skill to my messages"); u.AppendMenuW(m, 0, 9, "Open my panel on the right" if self.choices.get("side") == "left" else "Open my panel on the left"); u.AppendMenuW(m, 0, 8, "Hide the live view of my work" if self.choices.get("live", True) else "Show my work live"); u.AppendMenuW(m, 0, 7, "Stop listening to my phone" if self.choices.get("phone", True) else "Listen to my phone"); u.AppendMenuW(m, 0x800, 0, None); u.AppendMenuW(m, 0, 3, "Close Jarvis")
        if getattr(self, "news", None): u.AppendMenuW(m, 0, 16, "What is being worked on now"); u.AppendMenuW(m, 0, 17, "Do not tell me news from my other apps" if self.choices.get("news", True) else "Tell me news from my other apps"); u.AppendMenuW(m, 0, 18, "Hide the words of messages on my phone" if self.choices.get("news_words") else "Show the words of messages on my phone")
        if getattr(getattr(self, "phone", None), "camera", None):
            import camera
            u.AppendMenuW(m, 0, 19, "Do not let my phone see the camera" if self.choices.get("camera", True) else "Let my paired phone see the camera")
            u.AppendMenuW(m, 0, 41, "Do not let my phone see this screen live" if self.choices.get("screen", True) else "Let my paired phone see this screen live")
            if camera.phones(): u.AppendMenuW(m, 0, 3000, "Forget the paired phones")
        u.SetForegroundWindow(self.hwnd)
        got = u.TrackPopupMenu(m, 0x100 | 2, x, y, 0, self.hwnd, None); u.DestroyMenu(m)
        if got == 1: copy(self.last); self.show("done", "", "Copied", 3)
        elif got == 3000: import camera; self.phone.camera.stop("The phones were forgotten on the laptop."); self.phone.screen.stop("The phones were forgotten on the laptop."); camera.keep({}); self.show("done", "", "No phone can see the camera or this screen now", 4)
        elif got == 41: self.choices["screen"] = not self.choices.get("screen", True); self.keep_choices(); self.show("done", "", "Your paired phone can see this screen when it asks" if self.choices["screen"] else "No phone can see this screen live now", 4)
        elif got == 19: self.choices["camera"] = not self.choices.get("camera", True); self.keep_choices(); self.show("done", "", "Your paired phone can see the camera when it asks" if self.choices["camera"] else "No phone can see the camera now", 4)
        elif got and 50 <= got < 53: self.set_level(list(LEVELS)[got - 50], True, "the menu here")
        elif got == 40: memory.facts() or memory.write([]); subprocess.Popen(["notepad.exe", memory.FACTS])
        elif got and got >= 20: self.choices["voice"] = VOICES[got - 20][0]; save(CHOICES, self.choices); self.tell({"voice": self.choices["voice"]}); self.speak("Hi, it’s Jarvis. This is how I sound.")
        elif got == 10: second.way(); subprocess.Popen(["notepad.exe", second.WAY])
        elif got == 13: threading.Thread(target=self.mic, args=(not self.has_mic,), daemon=True).start()
        elif got == 14: self.write_to_me()
        elif got == 16: said = self.news.say_jobs(); self.show("done", "", said, 14); self.speak(said)
        elif got == 17: self.news.switch("newsoff" if self.choices.get("news", True) else "newson"); self.show("done", "", "I tell you news from your apps" if self.choices["news"] else "I do not look at your notifications now", 4)
        elif got == 18: self.news.switch("wordsoff" if self.choices.get("news_words") else "wordson")
        elif got == 15: self.choices["alerts"] = not self.choices.get("alerts", True); save(CHOICES, self.choices)
        elif got == 11: self.choices["skills"] = not self.choices.get("skills", True); save(CHOICES, self.choices)
        elif got == 9: self.undock(); self.choices["side"] = "right" if self.choices.get("side") == "left" else "left"; save(CHOICES, self.choices); self.paint()
        elif got == 8: self.choices["live"] = not self.choices.get("live", True); save(CHOICES, self.choices)
        elif got == 7: self.choices["phone"] = not self.choices.get("phone", True); save(CHOICES, self.choices); self.show("done", "", "Your phone can ask me" if self.choices["phone"] else "Your phone can’t ask me now", 3)
        elif got == 4: self.mute(not self.choices.get("mute", False))
        elif got == 6: self.wait_for_name(not self.wake)
        elif got == 5: lines(); subprocess.Popen(["notepad.exe", LIST])
        elif got == 2: self.order({"setup": True})
        elif got == 3: u.PostMessageW(self.hwnd, 0x10, 0, 0)
    def shine(self):
        """A ring on the screen where it has just pressed. Clicks go through it."""
        if not getattr(self, "halo", None):
            self.halo = u.CreateWindowExW(0x080800A8, "NovaFloat", "Jarvis pointer", 0x80000000, 0, 0, 1, 1, None, None, k.GetModuleHandleW(None), None); u.ShowWindow(self.halo, 4)
        p = (time.time() - self.glow_at) / 0.7; z = self.middle[2] if hasattr(self, "middle") else 1; size = int(96 * z)
        if p >= 1: self.glow = None; u.ShowWindow(self.halo, 0); return
        bits = P(); bitmap = g32.CreateDIBSection(None, (C.c_uint32 * 11)(40, size, (-size) & 0xFFFFFFFF, 1 | 32 << 16), 0, C.byref(bits), None, 0); image = P()
        gp.GdipCreateBitmapFromScan0(size, size, size * 4, 0xE200B, bits, C.byref(image)); g = new(gp.GdipGetImageGraphicsContext, image); gp.GdipSetSmoothingMode(g, 4)
        for i in range(2):
            q = min(1, p + i * 0.25); r = (10 + 32 * (1 - (1 - q) ** 3)) * z; ring = pen((int(230 * (1 - q)) << 24) | (0xFFB347 if i else 0x2FA9D6), 4 * z); gp.GdipDrawEllipse(g, ring, F(size / 2 - r), F(size / 2 - r), F(2 * r), F(2 * r)); gp.GdipDeletePen(ring)
        gp.GdipFlush(g, 1); gp.GdipDeleteGraphics(g)
        screen, dc = u.GetDC(None), g32.CreateCompatibleDC(None); old = g32.SelectObject(dc, bitmap); u.ShowWindow(self.halo, 4)
        u.UpdateLayeredWindow(self.halo, screen, C.byref(W.POINT(int(self.glow[0] - size / 2), int(self.glow[1] - size / 2))), C.byref(W.SIZE(size, size)), dc, C.byref(W.POINT(0, 0)), 0, (C.c_ubyte * 4)(0, 0, 255, 1), 2)
        g32.SelectObject(dc, old); g32.DeleteDC(dc); u.ReleaseDC(None, screen); gp.GdipDisposeImage(image); g32.DeleteObject(bitmap)
    def slow(self, hwnd):
        """Twenty times a second: what need not be quicker."""
        self.ticks = getattr(self, "ticks", 0) + 1
        if self.is_working or self.live and self.live.frame.is_on:
            self.live = self.live or Live()
            now = "Waiting for your yes" if self.asking else "Typing: “" + self.typing + "”" if self.typing else self.step if self.steps and self.steps[-1][1] == "now" else "Thinking"
            self.live.tick(self.on_window if self.is_working and self.choices.get("live", True) else None, now, bool(self.asking))
        if self.is_working != self.is_lit: self.is_lit = self.is_working; k.SetThreadExecutionState(0x80000000 | (3 if self.is_lit else 0))  # while it works, the laptop does not fall asleep under it
        b = self.brain
        if self.ticks % 200 == 0 and b and not self.is_working and time.time() - b.used > (7200 if b.is_new else 1200): threading.Thread(target=self.renew, args=(b,), daemon=True).start()
        if self.ticks % 60 == 30: self.check_reminders()
        if self.ticks % 60 == 0: u.SetWindowPos(hwnd, W.HWND(-1), 0, 0, 0, 0, 0x13)
    def check_reminders(self):
        for w in reminders.due():
            self.due.append(w)
            if alerts.is_on(): threading.Thread(target=alerts.send, args=("Reminder", w, "remind"), daemon=True).start()
        if self.due and not (self.asking or self.is_working or self.is_speaking or self.state == "hearing" and self.part or is_locked()):
            w = "; ".join(self.due); self.due = []; threading.Thread(target=self.notice, args=("Reminder", w, "Reminder. " + w), daemon=True).start()
    def on(self, hwnd, msg, wp, lp):
        if hwnd == getattr(self, "halo", None) or self.live and hwnd in (self.live.frame.hwnd, self.live.tag.hwnd): return -1 if msg == 0x84 else u.DefWindowProcW(hwnd, msg, wp, lp)
        if msg == 0x8002 or msg == 0x0113 and self.glow: self.shine()
        if msg == 0x8002: return 0
        if msg == 0x0312: self.box.hide() if self.box.is_open else self.write_to_me(); return 0
        if msg == 0x21: return 3  # a click never takes the cursor out of the message box
        if msg in (0x0113, 0x8001):
            now, is_open = time.time(), self.is_awake or bool(self.slot)
            if is_open != self.fast: self.fast = is_open; u.SetTimer(hwnd, 1, 10 if is_open else 50, None)
            if msg == 0x0113 and now - self.beat >= 0.045:
                self.beat = now; self.dock(); self.slow(hwnd)
            if self.left_at and now - self.left_at > 1.2: self.left_at, self.is_over = 0.0, False; self.paint()
            if is_open:
                # Smooth while something happens. Awake for hours and nothing said: fewer pictures.
                if self.mood != "hearing" or self.part or self.level > 0.08 or now - self.opened < 20: self.calm_at = now
                gap = 0.012 if now - self.opened < 0.35 or self.closing or not self.is_awake else 0.028 if now - self.calm_at < 20 else 0.06
                if msg == 0x8001 or time.perf_counter() - self.frame_at >= gap: self.paint()
            elif msg == 0x8001 or self.mood in ("hearing", "thinking") or self.until and int(now * 20) % 5 == 0 or self.until and now > self.until: self.paint()
            return 0
        here = W.POINT(); u.GetCursorPos(C.byref(here))
        if msg == 0x0201: u.SetCapture(hwnd); self.grab = [here.x, here.y, *self.choices["at"], False]; return 0
        if msg == 0x0200:
            if self.grab and self.slot: pass  # the panel stays where it is
            elif self.grab:
                gx, gy, ax, ay, moved = self.grab
                if moved or abs(here.x - gx) + abs(here.y - gy) > 6: self.grab[4] = True; self.choices["at"] = [ax + here.x - gx, ay + here.y - gy]; self.paint()
            elif not self.is_tracking:
                self.is_tracking, self.left_at = True, 0.0
                if self.until: self.until = max(self.until, time.time() + 4)
                if not self.is_over: self.is_over = True; self.paint()
                track = (C.c_uint32 * 6)(24, 2); C.cast(C.byref(track, 8), C.POINTER(W.HWND))[0] = hwnd; u.TrackMouseEvent(track)
            return 0
        if msg == 0x02A3: self.is_tracking, self.left_at = False, time.time(); return 0  # stays a moment, so that the pointer can reach the card
        if msg == 0x0202 and self.grab:
            moved, self.grab = self.grab[4], None; u.ReleaseCapture()
            if not moved:
                if u.GetMessageExtraInfo() == MINE: return 0  # its own hand
                if time.time() - self.clicked_at < 0.6: return 0  # the second half of a double click would undo the first
                self.clicked_at = time.time()
            if moved:
                a, z = self.area(*self.choices["at"]), 37 * u.GetDpiForWindow(hwnd) / 96
                x, y = self.choices["at"]; self.choices["at"] = [int(min(max(x, a[0] + z), a[2] - z)), int(min(max(y, a[1] + z), a[3] - z))]; save(CHOICES, self.choices); self.paint()
            else:
                x, y, z = self.middle; has_button = self.is_over or self.slot or self.choices.get("mute")
                if (has_button or not self.has_mic) and math.hypot(here.x - (2 * x - self.mute_at[0]), here.y - self.mute_at[1]) <= 13 * z: threading.Thread(target=self.mic, args=(not self.has_mic, "a click on the small microphone"), daemon=True).start()
                elif has_button and math.hypot(here.x - self.mute_at[0], here.y - self.mute_at[1]) <= 13 * z: self.mute(not self.choices.get("mute", False))
                elif not self.pick(here): self.click()
            return 0
        if msg == 0x0205: self.menu(here.x, here.y); return 0
        if msg == 0x02E0 or msg == 0x007E: self.undock(); self.paint(); return 0
        if msg == 0x0010: self.undock(); u.DestroyWindow(hwnd); return 0
        if msg == 0x0002: u.PostQuitMessage(0); return 0
        return u.DefWindowProcW(hwnd, msg, wp, lp)
    def run(self):
        u.SetProcessDpiAwarenessContext(P(-4)); begin_drawing()
        class Class(C.Structure): _fields_ = [("style", W.UINT), ("proc", PROC), ("a", C.c_int), ("b", C.c_int), ("inst", W.HINSTANCE), ("icon", W.HANDLE), ("cursor", W.HANDLE), ("back", W.HANDLE), ("menu", W.LPCWSTR), ("name", W.LPCWSTR)]
        self.keep, inst = PROC(self.on), k.GetModuleHandleW(None)
        u.RegisterClassW(C.byref(Class(0, self.keep, 0, 0, inst, None, u.LoadCursorW(None, 32649), None, None, "NovaFloat")))
        self.hwnd = u.CreateWindowExW(0x08080088, "NovaFloat", "Jarvis", 0x80000000, 0, 0, 1, 1, None, None, inst, None)
        if "at" not in self.choices:
            a, z = self.area(0, 0), u.GetDpiForWindow(self.hwnd) / 96; self.choices["at"] = [int(a[2] - 56 * z), int(a[1] + (a[3] - a[1]) * 0.6)]
        if PORT == 47613: u.RegisterHotKey(W.HWND(self.hwnd), 1, 0x4003, 0x4A)  # Ctrl + Alt + J: write to Jarvis
        self.paint(); u.ShowWindow(self.hwnd, 4); u.SetTimer(self.hwnd, 1, 50, None)
        Panel(300, 700, 1, "hearing", "I’m listening", "…", 0, 0, choices=("Rest",)).close()  # the first drawing is slow: not when it is called
        for job in (self.door, self.listen, self.renew, self.study_chats): threading.Thread(target=job, daemon=True).start()
        if self.choices.get("wake", True): self.wait_for_name(True, False)
        if not self.has_mic: self.state = "off"
        log("started" + (" again after a fault" if stay.is_again() else "") + ("" if self.has_mic else ", with its microphone off"))
        if stay.is_again() and load(AWAKE, {}).get("is") and self.has_mic: threading.Timer(4, self.wake_up, args=("it was awake before the fault",)).start()
        if PORT == 47613 or "NOVA_CHATS" in os.environ: self.news = News(self)
        if PORT == 47613 or "NOVA_PHONE" in os.environ: self.phone = Phone(self, is_locked, one_job)
        def names():  # the list of programs takes seconds to get, so it is there before the first request
            try: import hands; time.sleep(20); hands.app_list(True)
            except Exception: pass
        threading.Thread(target=names, daemon=True).start()
        def remember():  # so that it is awake again after a fault
            was = None
            while True:
                if was != self.is_awake: was = self.is_awake; save(AWAKE, {"is": was})
                time.sleep(1)
        threading.Thread(target=remember, daemon=True).start()
        m = W.MSG()
        while u.GetMessageW(C.byref(m), None, 0, 0) > 0:
            if self.box.key(m): continue
            u.TranslateMessage(C.byref(m)); u.DispatchMessageW(C.byref(m))
        log("closed")
        if self.ears and self.ears.poll() is None:
            self.ears.stdin.close()
            try: self.ears.wait(4)
            except subprocess.TimeoutExpired: self.ears.kill()
        if self.wake: self.wake.close()
        if getattr(self, "news", None): self.news.close()
        if getattr(getattr(self, "phone", None), "camera", None): self.phone.camera.stop("Jarvis was closed on the laptop."); self.phone.screen.stop("Jarvis was closed on the laptop.")
        self.hush()
        if self.brain: self.brain.stop()
        if self.next_voice: self.next_voice[1].kill()
        for x in (self.finder, self.polish):
            if x: x.close()

if __name__ == "__main__":
    one = k.CreateMutexW(None, True, f"ClaudeNovaFloat{PORT}")
    if C.get_last_error() != 183: Nova().run()
    os._exit(0)
