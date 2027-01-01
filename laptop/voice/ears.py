"""Nova's ears. The shortcut starts listening. Tap it and it stops by itself after a pause (or on a second tap);
hold it and it stops when you let go; tap twice quickly to cancel.
Reads one JSON object per line ({"keys": [32, 67]}, {"capture": true}, {"press": true}, {"setup": true}) and prints one per line for the panel.
Chrome does the listening, in a window of its own that is not shown: its speech recognition sends the voice to Google.
Nothing is recorded to disk, and the microphone is open only while listening."""
import re, ctypes as C, ctypes.wintypes as W, http.server, json, os, queue, secrets, socket, subprocess, sys, threading, time

HERE = os.path.dirname(os.path.abspath(__file__))
todo = queue.Queue()
lock = threading.Lock()

def tell(**what):
    with lock:
        try:
            sys.stdout.write(json.dumps(what) + "\n"); sys.stdout.flush()
        except OSError:
            os._exit(0)  # the panel has gone

SAME = {0xA0: 0x10, 0xA1: 0x10, 0xA2: 0x11, 0xA3: 0x11, 0xA4: 0x12, 0xA5: 0x12, 0x5C: 0x5B}  # left and right are one key
QUIET = {0x10, 0x11, 0x12, 0x5B}  # keys that type nothing by themselves
NAMES = {0x10: "Shift", 0x11: "Ctrl", 0x12: "Alt", 0x5B: "Windows", 0x20: "Space", 0x0D: "Enter", 0x09: "Tab", 0x14: "Caps Lock", 0x08: "Backspace",
         0x25: "Left", 0x26: "Up", 0x27: "Right", 0x28: "Down", 0x2D: "Insert", 0x2E: "Delete", 0x24: "Home", 0x23: "End", 0x21: "Page Up", 0x22: "Page Down",
         0x13: "Pause", 0x91: "Scroll Lock", 0xBC: ",", 0xBE: ".", 0xBF: "/", 0xBA: ";", 0xDE: "'", 0xDB: "[", 0xDD: "]", 0xDC: "\\", 0xC0: "`", 0xBD: "-", 0xBB: "="}
def name(vk):
    if vk in NAMES: return NAMES[vk]
    if 0x70 <= vk <= 0x87: return f"F{vk - 0x6F}"
    if 0x60 <= vk <= 0x69: return f"Num {vk - 0x60}"
    return chr(vk) if 0x30 <= vk <= 0x5A else f"Key {vk}"
def label(combo): return " + ".join(name(v) for v in combo)
def refuse(combo):
    """Why a shortcut would get in the way, or nothing."""
    alone = combo[0] in range(0x70, 0x88) or combo[0] in (0x13, 0x91, 0x2D)
    if len(combo) == 1 and not alone: return "Use two keys together, or one of F1 to F12"
    if len(combo) > 4: return "Use at most four keys"
    if combo[-1] in QUIET and len(set(combo) - QUIET) > 0: return "Press Ctrl, Alt, Shift or Windows first"
    if combo in ([0x11, 0x43], [0x11, 0x56], [0x11, 0x58], [0x11, 0x5A], [0x11, 0x41], [0x11, 0x53], [0x12, 0x09], [0x12, 0x73], [0x5B, 0x4C]):
        return label(combo) + " is already used everywhere, so pick another"
    if combo[0] == 0x10 and len(combo) == 2 and combo[1] not in range(0x70, 0x88): return "Shift with one key is used for typing, so pick another"

class Keys:
    """Watches for the shortcut only. Which keys are down is known for that moment and never kept or sent."""
    is_off = is_spent = False
    def __init__(self, combo):
        self.combo, self.capturing, self.down, self.fired, self.seen = combo, False, {}, 0.0, []
        self.waits = 0.0  # held, and it is not yet sure that no third key follows
        threading.Thread(target=self.run, daemon=True).start()
    def run(self):
        u, k = C.WinDLL("user32"), C.WinDLL("kernel32")
        LP = C.c_ssize_t
        proc = C.WINFUNCTYPE(LP, C.c_int, W.WPARAM, LP)
        u.SetWindowsHookExW.argtypes = [C.c_int, proc, W.HINSTANCE, W.DWORD]; u.SetWindowsHookExW.restype = W.HHOOK
        u.CallNextHookEx.argtypes = [W.HHOOK, C.c_int, W.WPARAM, LP]; u.CallNextHookEx.restype = LP
        k.GetModuleHandleW.argtypes = [W.LPCWSTR]; k.GetModuleHandleW.restype = W.HMODULE
        def on(code, kind, info):
            if code == 0:
                vk = C.cast(info, C.POINTER(W.DWORD))[0]
                if vk != 0xE8 and self.key(u, SAME.get(vk, vk), kind in (0x100, 0x104)):
                    return 1
            return u.CallNextHookEx(None, code, kind, info)
        keep = proc(on)
        if not u.SetWindowsHookExW(13, keep, k.GetModuleHandleW(None), 0):
            tell(state="error", why="The shortcut could not be set up")
            return
        m = W.MSG()
        while u.GetMessageW(C.byref(m), None, 0, 0) > 0:
            pass
    def key(self, u, vk, is_down):
        """True keeps the key from the program in front."""
        if self.is_off: return False
        now = time.time()
        if self.capturing:
            if is_down:
                if vk not in self.seen: self.seen.append(vk)
            elif self.seen:
                todo.put(("captured", self.seen)); self.seen, self.capturing = [], False
                self.down.clear()
                u.keybd_event(0xE8, 0, 0, 0); u.keybd_event(0xE8, 0, 2, 0)
            return True
        if all(v in QUIET for v in self.combo): return self.quiet(u, vk, is_down, now)
        *held, last = self.combo
        if is_down:
            again = vk in self.down
            self.down.setdefault(vk, now)
            if self.fired: return vk in self.combo
            if vk != last or again: return False
            if any(v not in self.down or not (u.GetAsyncKeyState(v) & 0x8000) for v in held): return False
            # Keys that type need a real hold first, so quick typing such as " c" never sets it off.
            if any(v not in QUIET and now - self.down[v] < 0.2 for v in held): return False
            if any(v in QUIET and v not in self.combo for v in self.down if u.GetAsyncKeyState(v) & 0x8000): return False
            self.fired = now
            u.keybd_event(0xE8, 0, 0, 0); u.keybd_event(0xE8, 0, 2, 0)  # so letting go of Windows opens no Start menu
            todo.put(("press", now))
            return True
        self.down.pop(vk, None)
        if self.fired and vk == last:
            todo.put(("release", now - self.fired)); self.fired = 0.0
            return True
        return False

    def quiet(self, u, vk, is_down, now):
        """A shortcut such as Windows + Shift, in either order. Every key still reaches the program in front, and one more key
        (Windows + Shift + S takes a picture of the screen) means that it was not for her."""
        if not is_down:
            self.down.pop(vk, None)
            if self.fired and vk in self.combo: self.due(now, True); todo.put(("release", now - self.fired)); self.fired = 0.0
            if not any(v in self.down for v in self.combo): self.is_spent = False
            return False
        again = vk in self.down
        self.down.setdefault(vk, now)
        if vk not in self.combo:
            if self.waits: self.waits = self.fired = 0.0  # a picture of the screen, or a window moved: nothing ever opened
            if self.fired: todo.put(("cancel", now)); self.fired = 0.0
            self.is_spent = any(u.GetAsyncKeyState(v) & 0x8000 for v in self.combo)
        elif not (again or self.fired or self.is_spent):
            def is_held(v): return v == vk or v in self.down and u.GetAsyncKeyState(v) & 0x8000
            if all(is_held(v) for v in self.combo) and not any(is_held(v) for v in self.down if v not in self.combo):
                self.fired = self.waits = now
                u.keybd_event(0xE8, 0, 0, 0); u.keybd_event(0xE8, 0, 2, 0)
        return False
    def due(self, now, is_let_go=False):
        """Windows + Shift is also the start of other shortcuts, so it counts once it was held a moment, or let go with no other key."""
        if self.waits and (is_let_go or now - self.waits >= 0.4): self.waits = 0.0; todo.put(("press", now))

def orders():
    for raw in sys.stdin:
        try: todo.put(("order", json.loads(raw)))
        except ValueError: pass
    os._exit(0)

PORT = int(os.environ.get("NOVA_PORT", "47613"))  # always the same, so Chrome remembers that the microphone is allowed

class Hearing:
    def __init__(self):
        self.key, self.next, self.p = secrets.token_urlsafe(18), queue.Queue(), None
        self.is_setup, self.other, self.more = False, "", []
        self.folder = os.environ.get("NOVA_PROFILE") or os.path.join((os.environ.get("NOVA_HOME") or os.path.dirname(os.path.dirname(os.path.dirname(sys.executable)))), "chrome")
        places = [os.path.join(os.environ.get(v, ""), "Google", "Chrome", "Application", "chrome.exe") for v in ("ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA")]
        self.chrome = next((x for x in places if os.path.exists(x)), None)
        if not self.chrome: raise RuntimeError("I need Google Chrome to hear you")
        me = self
        class Page(http.server.BaseHTTPRequestHandler):
            def log_message(self, *a): pass
            def answer(self, body=b"", kind="text/plain"):
                self.send_response(200); self.send_header("Content-Type", kind + "; charset=utf-8"); self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)
            def mine(self, name):
                # Only the page opened here knows the key.
                return self.headers.get("Host") == f"127.0.0.1:{PORT}" and secrets.compare_digest(self.path, f"/{me.key}/{name}")
            def do_GET(self):
                if self.mine(""):
                    with open(os.path.join(HERE, "ears.html"), "rb") as f: self.answer(f.read(), "text/html")
                elif self.mine("next"):
                    try: self.answer(me.next.get(timeout=20).encode())
                    except queue.Empty: self.answer()
                else: self.send_error(404)
            def do_POST(self):
                size = int(self.headers.get("Content-Length") or 0)
                if not self.mine("tell") or size > 200000: return self.send_error(404)
                m = json.loads(self.rfile.read(size)); self.answer()
                if m["kind"] == "end": me.other, me.more = m.get("other", ""), [str(x) for x in m.get("more") or []][:3]
                todo.put((m["kind"], m.get("value", m.get("text", ""))))
        self.web = http.server.ThreadingHTTPServer(("127.0.0.1", PORT), Page); self.web.daemon_threads = True
        self.web.handle_error = lambda *_: None  # a closed window hangs up in the middle of an answer
        threading.Thread(target=self.web.serve_forever, daemon=True).start()
        self.job = self.together()
        self.open()
    def together(self):
        """A job that closes Chrome whenever this program ends, however it ends."""
        k = C.WinDLL("kernel32"); k.CreateJobObjectW.restype = W.HANDLE
        job, info = k.CreateJobObjectW(None, None), (C.c_byte * 144)()
        C.cast(C.byref(info, 16), C.POINTER(W.DWORD))[0] = 0x2000
        k.SetInformationJobObject(W.HANDLE(job), 9, C.byref(info), 144)
        return job
    def open(self, is_setup=False):
        self.close()
        self.is_setup = is_setup
        address = f"http://127.0.0.1:{PORT}/{self.key}/"
        look = [f"--app={address}#setup", "--window-size=480,420"] if is_setup else ["--headless=new", address]
        extra = json.loads(os.environ.get("NOVA_CHROME", "[]"))
        self.p = subprocess.Popen([self.chrome, f"--user-data-dir={self.folder}", "--no-first-run", "--no-default-browser-check", "--autoplay-policy=no-user-gesture-required", *extra, *look],
                                  stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        C.WinDLL("kernel32").AssignProcessToJobObject(W.HANDLE(self.job), W.HANDLE(int(self.p._handle)))
    def close(self):
        if self.p and self.p.poll() is None and self.is_setup:
            # Asked to close, as the X does: Chrome saves the microphone answer only on its way out.
            subprocess.run(["taskkill", "/PID", str(self.p.pid)], capture_output=True, creationflags=0x08000000)
            try: self.p.wait(10)
            except subprocess.TimeoutExpired: pass
        if self.p and self.p.poll() is None:
            subprocess.run(["taskkill", "/PID", str(self.p.pid), "/T", "/F"], capture_output=True, creationflags=0x08000000)
            self.p.wait(5)
        self.next = queue.Queue()  # a closed window may still be waiting on the old one, and would take an order meant for the new
    def leave(self):
        """Gives Chrome and the address back, for whoever listens next."""
        self.close(); self.web.shutdown(); self.web.server_close()
    def do(self, word):
        self.next.put(word)

HOME = (os.environ.get("NOVA_HOME") or os.path.dirname(os.path.dirname(os.path.dirname(sys.executable))))
k = C.WinDLL("kernel32")
k.CreateEventW.restype = k.CreateMutexW.restype = W.HANDLE
k.WaitForSingleObject.argtypes, k.SetEvent.argtypes, k.ResetEvent.argtypes, k.ReleaseMutex.argtypes = [W.HANDLE, W.DWORD], [W.HANDLE], [W.HANDLE], [W.HANDLE]
SURE = re.compile(r"^\s*(?:(?:hey|ok|okay|jarvis)[\s,.]+)*(?:yes|yeah|no|stop|cancel|stop it|go ahead|do it|(?:go |switch )?(?:to )?(?:task|chat) mode|(?:take|have|go to) (?:a )?rest)(?:[\s,.]+(?:please|jarvis))*[\s.!]*$", re.I)  # complete as they are
IS_FLOAT = "NOVA_FLOAT" in os.environ  # started by the floating icon, which hears for every chat
combo = [int(v) for v in sys.argv[1].split(",")] if len(sys.argv) > 1 else [0x20, 0x43]

def follow():
    """Lets the floating icon do the hearing, and passes on what it says. None if there is no icon, "gone" if it left, "taken" if a newer chat follows it."""
    try:
        with open(os.path.join(HOME, f"float-{PORT}.json"), encoding="utf8") as f: door = json.load(f)
        s = socket.create_connection(("127.0.0.1", door["port"]), 2); s.sendall((door["key"] + "\n").encode())
        lines = s.makefile("r", encoding="utf8"); first = lines.readline()
        if not first: return None
        s.settimeout(None)
    except (OSError, ValueError, KeyError): return None
    bell = k.CreateEventW(None, True, False, f"ClaudeNovaFollow{PORT}"); k.SetEvent(bell)
    one = k.CreateMutexW(None, False, f"ClaudeNovaFollower{PORT}")
    if k.WaitForSingleObject(one, 3000) not in (0, 0x80): return "taken"
    k.ResetEvent(bell)
    def read():
        try:
            for line in lines: todo.put(("line", line))
        except (OSError, ValueError): pass
        todo.put(("gone", None))
    tell(**json.loads(first)); threading.Thread(target=read, daemon=True).start()
    beat = time.time(); why = ""
    while not why:
        try: kind, what = todo.get(timeout=0.1)
        except queue.Empty: kind, what = "", None
        if kind == "line": tell(**json.loads(what))
        elif kind == "order":
            try: s.sendall((json.dumps(what) + "\n").encode())
            except OSError: why = "gone"
        elif kind == "gone": why = "gone"
        if k.WaitForSingleObject(bell, 0) == 0: why = "taken"
        if time.time() - beat > 5: beat = time.time(); tell(beat=1)
    s.close(); k.ReleaseMutex(one)
    return why

def own():
    # One chat listens at a time, and the newest wins: ring the bell, and whoever listens now leaves.
    bell = k.CreateEventW(None, True, False, f"ClaudeNovaBell{PORT}")
    k.SetEvent(bell)
    one = k.CreateMutexW(None, False, f"ClaudeNovaEars{PORT}")
    if k.WaitForSingleObject(one, 12000) not in (0, 0x80):
        return "taken"
    k.ResetEvent(bell)
    keys = Keys(combo)
    tell(label=label(keys.combo), keys=keys.combo)
    hearing = Hearing()
    state, words, beat, is_cancelled = "starting", "", time.time(), False
    is_allowed = is_staying = is_wanted = False  # wanted: nobody said rest since it was asked to go on. staying: the talk goes on, so silence is no reason to stop
    said = 0.0  # when the words last changed
    pause = (2.2, 1.4)  # how long no new words, and how long quiet, end a sentence: longer while a message is dictated than for a task
    level, floor, began, heard, last, shown = 0.0, 0.0, 0.0, False, 0.0, 0.0

    opened, tries = time.time(), 0  # the hidden Chrome can be lost, for example when the computer runs out of memory: it is opened again

    def stop():
        nonlocal state, began
        hearing.do("stop")
        state, began = "thinking", time.time(); tell(state=state)

    while True:
        try:
            what = todo.get(timeout=0.1)
        except queue.Empty:
            what = None
        now = time.time(); keys.due(now)
        if k.WaitForSingleObject(bell, 0) == 0:
            keys.is_off = True
            hearing.leave()  # first, since the next one uses the same Chrome folder
            k.ReleaseMutex(one)
            return "taken"
        if state == "ready" and now - opened > 60: tries = 0
        if state != "need" and not hearing.is_setup and now - opened > min(60, 3 * 2 ** tries) and (hearing.p.poll() is not None or state == "starting" and now - opened > min(300, 60 * 2 ** tries)):
            tries = min(tries + 1, 5); state = "starting"; tell(state=state)
            try: hearing.open()
            except OSError: pass  # no room to start it now: tried again a little later
            opened = time.time()
        try:
            kind, rest = what or ("", None)
            if kind == "press":
                if rest == "stay" and not is_wanted: tell(state=state)  # told to rest while this was on its way
                elif state == "hearing" and is_staying: pass  # already listening; letting go of the keys ends the sentence
                elif state == "ready":
                    is_staying = rest == "stay"
                    words, heard, began, last, floor, level, is_cancelled = "", False, now, now, 0.0, 0.0, False
                    hearing.do("start")
                    state = "hearing"; tell(state=state)
                elif state == "hearing":
                    is_cancelled = now - began < 0.5
                    stop()
                elif state in ("starting", "need"):
                    tell(state=state)
            elif kind == "cancel":
                if state == "hearing": is_cancelled = True; stop()
            elif kind == "release" and rest > 0.8 and state == "hearing":
                stop()
            elif kind == "order":
                if "keys" in rest: keys.combo = [int(v) for v in rest["keys"]]; tell(label=label(keys.combo), keys=keys.combo)
                if "press" in rest: todo.put(("press", now))
                if "listen" in rest and state == "ready": is_wanted = True; todo.put(("press", "stay"))
                if "pace" in rest: pause = (1.8, 1.1) if rest["pace"] == "task" else (2.2, 1.4)
                if "rest" in rest: is_wanted = False
                if "rest" in rest and state == "hearing" and is_staying: is_cancelled = True; stop()
                if "setup" in rest: hearing.open(True); state = "need"
                if "capture" in rest: keys.seen, keys.capturing = [], bool(rest["capture"])
            elif kind == "captured":
                if rest == [0x1B]: tell(captured=None)
                elif refuse(rest): tell(captured=None, why=refuse(rest))
                else: keys.combo = rest; tell(captured=rest, label=label(rest))
            elif kind:
                if kind == "level":
                    level = float(rest)
                elif kind == "ready":
                    state, is_allowed = "ready", False; tell(state=state)
                elif kind == "need":
                    state = "need"
                    tell(state=state, why="Chrome did not remember your answer. Please try once more, and choose “Allow while visiting the site”, not “Allow this time”." if is_allowed else "")
                    is_allowed = False
                elif kind == "allowed":
                    time.sleep(1.2)  # long enough to read "Done"
                    is_allowed = True
                    state = "starting"; tell(state=state); hearing.open()
                elif kind == "part":
                    last, heard = now, True
                    if rest != words: said = now
                    words = rest; tell(part=words)
                elif kind == "error":
                    state = "ready"; tell(state="error", why=rest)
                elif kind == "end" and state in ("hearing", "thinking"):
                    words = rest or words; state = "ready"
                    tell(state="cancelled" if is_cancelled else "heard" if words else "nothing", text="" if is_cancelled else words, other=hearing.other, more=hearing.more)
            if state == "hearing" and now - began > 0.25:
                # Loudness against the room's own noise, from 0 to 1.
                floor = min(floor, level) if floor else level
                loud = max(0.0, min(1.0, (level / max(floor, 60.0) - 1.6) / 12))
                if loud > 0.2:
                    heard, last = True, now
                if now - shown > 0.12:
                    shown = now; tell(level=round(loud, 2))
                if is_staying:
                    # A sentence is over when no new words come and it is quiet too. After the name alone, or a word that cannot end a sentence, more is on its way.
                    bare = words.lower().strip(" .,!?"); is_name = bare in ("jarvis", "hey jarvis", "ok jarvis", "okay jarvis") or bare.split(" ")[-1] in ("of", "and", "or", "to", "the", "a", "an", "with", "for", "from", "my", "your", "in", "at", "by", "but", "because", "then", "that", "is", "um", "uh", "open", "write", "type", "say", "send", "search", "about", "if", "when", "so", "into", "as", "also", "tell")
                    still, calm = (0.8, 0.5) if SURE.match(words) else (4, 1.4) if is_name else pause
                    is_over = now - said > still and (now - last > calm or now - said > 5)
                    if words and (is_over or now - began > 90) or not words and now - began > 240: stop()
                elif (heard and now - last > 2.5) or (not heard and now - began > 8) or now - began > 90:
                    stop()
            elif state == "thinking" and now - began > 12:
                # The words never came back: this time is lost, but its ears are not. Chrome starts again by itself.
                tell(state="heard" if words else "nothing", text=words, other="", more=[]); state = "starting"; hearing.leave(); opened = 0.0; tries = 0
        except Exception as problem:  # say what went wrong instead of going quiet
            tell(state="error", why=str(problem))
            return
        if now - beat > 5:
            beat = now; tell(beat=1)

def is_mic_off():
    """The person switched Jarvis's microphone off. Only this program obeys it: other programs keep theirs."""
    try:
        with open(os.path.join((os.environ.get("NOVA_HOME") or os.path.dirname(os.path.dirname(os.path.dirname(sys.executable)))), f"float-choices-{PORT}.json"), encoding="utf8") as f: return json.load(f).get("mic", True) is False
    except (OSError, ValueError): return False

def main():
    if is_mic_off(): return tell(state="error", why="My microphone is off. Turn it on at the Jarvis icon on your screen, or in your phone app.")
    threading.Thread(target=orders, daemon=True).start()
    while True:
        why = None if IS_FLOAT else follow()
        if why == "taken": return tell(state="taken")
        if why == "gone": tell(state="starting")
        if own() != "taken": return
        # Either another chat listens now, or the floating icon has just come: then it hears for this chat too.
        for _ in range(0 if IS_FLOAT else 6):
            why = follow()
            if why: break
            time.sleep(0.5)
        if why != "gone": return tell(state="taken")

main()
os._exit(0)
