"""Looks after Jarvis: a small program that only starts it, and starts it again if it crashes or hangs. Closing Jarvis from its own menu ends both."""
import ctypes as C, ctypes.wintypes as W, os, subprocess, sys, time

PORT = os.environ.get("NOVA_PORT", "47613")
HOME = (os.environ.get("NOVA_HOME") or os.path.dirname(os.path.dirname(os.path.dirname(sys.executable))))
FAULT = os.path.join(HOME, f"jarvis-fault-{PORT}.txt")  # what Python said at the last crash
def is_keeper(): return "NOVA_KEPT" not in os.environ and (PORT == "47613" or "NOVA_STAY" in os.environ)
def is_again(): return os.environ.get("NOVA_KEPT") == "again"
def window():
    u = C.windll.user32; u.FindWindowW.restype = W.HWND; return u.FindWindowW("NovaFloat", "Jarvis")
def keep(path):
    tries, kind = 0, "first"
    while True:
        began = time.time()
        with open(FAULT, "w", encoding="utf8") as f:
            p = subprocess.Popen([sys.executable, path], env={**os.environ, "NOVA_KEPT": kind}, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=f, creationflags=0x08000000)
        hung = 0
        while True:
            try: p.wait(5); break
            except subprocess.TimeoutExpired: pass
            h = window(); pid = W.DWORD()
            if h: C.windll.user32.GetWindowThreadProcessId(W.HWND(h), C.byref(pid))
            hung = hung + 1 if h and C.windll.user32.IsHungAppWindow(W.HWND(h)) and is_mine(pid.value, p.pid) else 0
            if hung >= 18: subprocess.run(["taskkill", "/PID", str(p.pid), "/T", "/F"], capture_output=True, creationflags=0x08000000); p.wait(); break  # a minute and a half without an answer
        if p.returncode == 0: os._exit(0)  # closed by the person, or it runs already
        tries = 1 if time.time() - began > 600 else tries + 1
        if tries > 6: os._exit(1)  # it does not want to run: no endless trying
        kind = "again"; time.sleep(min(60, 2 ** tries))
def is_mine(pid, top):
    """The window's program is the one started here (Python from a venv starts a second one under itself)."""
    if pid == top: return True
    class Entry(C.Structure): _fields_ = [("size", W.DWORD), ("a", W.DWORD), ("pid", W.DWORD), ("b", C.c_size_t), ("c", W.DWORD), ("d", W.DWORD), ("parent", W.DWORD), ("e", W.LONG), ("f", W.DWORD), ("name", C.c_char * 260)]
    k = C.windll.kernel32; k.CreateToolhelp32Snapshot.restype = W.HANDLE; s = k.CreateToolhelp32Snapshot(2, 0); e = Entry(size=C.sizeof(Entry)); ok = k.Process32First(W.HANDLE(s), C.byref(e)); found = False
    while ok and not found: found = e.pid == pid and e.parent == top; ok = k.Process32Next(W.HANDLE(s), C.byref(e))
    k.CloseHandle(W.HANDLE(s)); return found
