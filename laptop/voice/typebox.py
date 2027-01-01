"""The box to write to Jarvis in, at any time, also while it works. It belongs to Jarvis's own window thread, so it opens at once.
Enter sends, Shift + Enter makes a new line, Esc puts it away and keeps what was written."""
import ctypes as C, ctypes.wintypes as W
u, g, k = C.WinDLL("user32"), C.WinDLL("gdi32"), C.WinDLL("kernel32")
LP, H = C.c_ssize_t, W.HWND
PROC = C.WINFUNCTYPE(LP, H, W.UINT, W.WPARAM, LP)
for f, back, args in [(u.CreateWindowExW, H, [W.DWORD, W.LPCWSTR, W.LPCWSTR, W.DWORD, C.c_int, C.c_int, C.c_int, C.c_int, H, W.HMENU, W.HINSTANCE, C.c_void_p]), (u.DefWindowProcW, LP, [H, W.UINT, W.WPARAM, LP]), (u.SendMessageW, LP, [H, W.UINT, W.WPARAM, LP]),
    (u.SetFocus, H, [H]), (u.GetForegroundWindow, H, []), (u.SetForegroundWindow, W.BOOL, [H]), (u.IsWindow, W.BOOL, [H]), (u.ShowWindow, W.BOOL, [H, C.c_int]), (u.IsWindowVisible, W.BOOL, [H]), (u.SetWindowPos, W.BOOL, [H, H, C.c_int, C.c_int, C.c_int, C.c_int, W.UINT]), (u.MoveWindow, W.BOOL, [H, C.c_int, C.c_int, C.c_int, C.c_int, W.BOOL]),
    (u.GetWindowTextLengthW, C.c_int, [H]), (u.GetWindowTextW, C.c_int, [H, W.LPWSTR, C.c_int]), (u.SetWindowTextW, W.BOOL, [H, W.LPCWSTR]), (u.BeginPaint, W.HDC, [H, C.c_void_p]), (u.EndPaint, W.BOOL, [H, C.c_void_p]), (u.DrawTextW, C.c_int, [W.HDC, W.LPCWSTR, C.c_int, C.c_void_p, W.UINT]), (u.FillRect, C.c_int, [W.HDC, C.c_void_p, W.HANDLE]), (u.LoadCursorW, W.HANDLE, [W.HINSTANCE, C.c_void_p]),
    (g.SetTextColor, W.DWORD, [W.HDC, W.DWORD]), (g.SetBkColor, W.DWORD, [W.HDC, W.DWORD]), (g.SetBkMode, C.c_int, [W.HDC, C.c_int]), (g.CreateSolidBrush, W.HANDLE, [W.DWORD]), (g.SelectObject, W.HANDLE, [W.HDC, W.HANDLE]), (g.DeleteObject, W.BOOL, [W.HANDLE]), (g.CreateFontW, W.HANDLE, [C.c_int] * 5 + [W.DWORD] * 8 + [W.LPCWSTR]), (k.GetModuleHandleW, W.HMODULE, [W.LPCWSTR])]: f.restype, f.argtypes = back, args
NIGHT, FIELD, WHITE, PALE = 0x1E1810, 0x483D2E, 0xFFFFFF, 0xB3A693  # 0xBBGGRR, the colours of the island

class Box:
    def __init__(self, send):
        self.send, self.hwnd, self.edit, self.font, self.back, self.z = send, None, None, None, None, 0
    @property
    def is_open(self): return bool(self.hwnd) and bool(u.IsWindowVisible(self.hwnd))
    def make(self):
        class Class(C.Structure): _fields_ = [("style", W.UINT), ("proc", PROC), ("a", C.c_int), ("b", C.c_int), ("inst", W.HINSTANCE), ("icon", W.HANDLE), ("cursor", W.HANDLE), ("back", W.HANDLE), ("menu", W.LPCWSTR), ("name", W.LPCWSTR)]
        self.keep, inst = PROC(self.on), k.GetModuleHandleW(None); self.night, self.field = g.CreateSolidBrush(NIGHT), g.CreateSolidBrush(FIELD)
        u.RegisterClassW(C.byref(Class(0x20000, self.keep, 0, 0, inst, None, u.LoadCursorW(None, 32512), None, None, "NovaType")))
        self.hwnd = u.CreateWindowExW(0x88, "NovaType", "Write to Jarvis", 0x82000000, 0, 0, 10, 10, None, None, inst, None)
        self.edit = u.CreateWindowExW(0, "EDIT", "", 0x50011044, 0, 0, 10, 10, self.hwnd, None, inst, None); u.SendMessageW(self.edit, 0xC5, 2000, 0)
        C.WinDLL("dwmapi").DwmSetWindowAttribute(H(self.hwnd), 33, C.byref(C.c_int(2)), 4)
    def show(self, x, y, w, z, area, is_above=True):
        """Its lower (or upper) left corner, its width, and the part of the screen it must stay in."""
        if not self.hwnd: self.make()
        now = u.GetForegroundWindow()
        if now and now != self.hwnd: self.back = now
        if z != self.z:
            old, self.z = self.font, z; self.font = g.CreateFontW(-int(16 * z), 0, 0, 0, 400, 0, 0, 0, 1, 0, 0, 5, 0, "Segoe UI"); self.small = g.CreateFontW(-int(12.5 * z), 0, 0, 0, 400, 0, 0, 0, 1, 0, 0, 5, 0, "Segoe UI")
            u.SendMessageW(self.edit, 0x30, self.font, 1)
            if old: g.DeleteObject(old)
        h = int(118 * z); w = int(max(w, 300 * z)); x = max(area[0] + 8, min(x, area[2] - w - 8)); y = max(area[1] + 8, min(y - h if is_above else y, area[3] - h - 8))
        self.size = (w, h); u.MoveWindow(self.edit, int(14 * z), int(12 * z), w - int(28 * z), int(68 * z), True)
        u.SetWindowPos(self.hwnd, H(-1), int(x), int(y), w, h, 0x40); u.SetForegroundWindow(self.hwnd); u.SetFocus(self.edit); n = u.GetWindowTextLengthW(self.edit); u.SendMessageW(self.edit, 0xB1, n, n); C.windll.user32.InvalidateRect(H(self.hwnd), None, True)
    def hide(self):
        """The person goes on where they were."""
        if not self.is_open: return
        was = u.GetForegroundWindow() == self.hwnd; u.ShowWindow(self.hwnd, 0)
        if was and self.back and u.IsWindow(self.back): u.SetForegroundWindow(self.back)
    def text(self):
        n = u.GetWindowTextLengthW(self.edit); b = C.create_unicode_buffer(n + 1); u.GetWindowTextW(self.edit, b, n + 1); return b.value
    def key(self, m):
        """True when the key was for the box itself."""
        if not self.edit or m.hWnd != self.edit or m.message != 0x100: return False
        down = lambda v: u.GetKeyState(v) & 0x8000
        if m.wParam == 0x0D and not down(0x10):
            words = " ".join(self.text().split())
            if words: u.SetWindowTextW(self.edit, ""); self.hide(); self.send(words)
            return True
        if m.wParam == 0x1B: self.hide(); return True
        if m.wParam == 0x41 and down(0x11): u.SendMessageW(self.edit, 0xB1, 0, -1); return True
        return False
    def on(self, hwnd, msg, wp, lp):
        if msg == 0x133: g.SetTextColor(wp, WHITE); g.SetBkColor(wp, NIGHT); return self.night
        if msg == 0x14: return 1
        if msg == 0x0F:
            ps = (C.c_byte * 80)(); dc = u.BeginPaint(hwnd, ps); w, h = self.size; z = self.z; u.FillRect(dc, C.byref(W.RECT(0, 0, w, h)), self.night)
            u.FillRect(dc, C.byref(W.RECT(int(14 * z), h - int(34 * z), w - int(14 * z), h - int(33 * z))), self.field)
            g.SelectObject(dc, self.small); g.SetBkMode(dc, 1); g.SetTextColor(dc, PALE); r = W.RECT(int(14 * z), h - int(32 * z), w - int(14 * z), h - int(2 * z))
            u.DrawTextW(dc, "Write to Jarvis", -1, C.byref(r), 0x24); u.DrawTextW(dc, "Enter to send, Esc to close", -1, C.byref(r), 0x26); u.EndPaint(hwnd, ps); return 0
        if msg == 0x06 and wp & 0xFFFF and self.edit: u.SetFocus(self.edit); return 0
        if msg == 0x06 and not wp & 0xFFFF and self.edit and not self.text().strip(): u.ShowWindow(hwnd, 0); return 0
        if msg == 0x10: self.hide(); return 0
        return u.DefWindowProcW(hwnd, msg, wp, lp)
