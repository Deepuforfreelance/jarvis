"""The laptop's camera, and its live screen, seen from the person's own paired phone. Only then: when that phone asks, with its key; when nobody has switched it off here; when this screen is unlocked and its red sign shows.
A phone is paired once, by a Yes on this screen. The video is locked for that phone and kept nowhere. Sound is never taken. Jarvis's brain has no way to start it."""
import base64, ctypes as C, ctypes.wintypes as W, hashlib, hmac, json, os, re, secrets, shutil, subprocess, sys, threading, time

HERE = os.path.dirname(os.path.abspath(__file__)); HOME = os.path.expanduser("~/.claude/nova-voice")
FILE = os.environ.get("NOVA_CAMERA") or os.path.join(HOME, "camera.dat")
FFMPEG = os.path.join(HOME, "video", "ffmpeg.exe")
ID = re.compile(r"^jarvis-cam(-own)?$")
END = "" if os.environ.get("NOVA_PORT", "47613") == "47613" else "-" + os.environ["NOVA_PORT"]
QUIET = 25  # seconds without a sign of life from the phone. Then no pictures are sent, but the camera stays on until somebody turns it off
HIDDEN = 0x08000000

class _Blob(C.Structure): _fields_ = [("n", W.DWORD), ("p", C.POINTER(C.c_char))]
def _dp(data, name):
    """Windows locks the file for this user account on this computer."""
    b, out = C.create_string_buffer(data, len(data)), _Blob(); a = _Blob(len(data), b)
    if not getattr(C.windll.crypt32, name)(C.byref(a), None, None, None, None, 1, C.byref(out)): raise OSError(name)
    got = C.string_at(out.p, out.n); C.windll.kernel32.LocalFree(C.cast(out.p, C.c_void_p)); return got
def phones():
    try:
        with open(FILE, "rb") as f: return json.loads(_dp(f.read(), "CryptUnprotectData"))
    except (OSError, ValueError): return {}
def keep(p):
    with open(FILE + ".new", "wb") as f: f.write(_dp(json.dumps(p).encode(), "CryptProtectData"))
    os.replace(FILE + ".new", FILE)
def mac(root, words): return hmac.new(base64.b64decode(root), words.encode(), hashlib.sha256).digest()
def device():
    r = subprocess.run([FFMPEG, "-hide_banner", "-list_devices", "true", "-f", "dshow", "-i", "dummy"], capture_output=True, text=True, encoding="utf8", errors="replace", creationflags=HIDDEN, timeout=20).stderr
    return next((n for n in re.findall(r'"([^"]+)" \(video\)', r) if not re.search(r"virtual|obs|screen", n, re.I)), "")

SECRET = re.compile(r"(?:pass|bitwarden|dashlane|credentialuibroker|consent\.exe)", re.I)
u, k = C.WinDLL("user32"), C.WinDLL("kernel32"); ENUM = C.WINFUNCTYPE(W.BOOL, W.HWND, C.c_ssize_t)
k.OpenProcess.restype = W.HANDLE; u.GetWindowThreadProcessId.argtypes = [W.HWND, C.c_void_p]
_names = {}
def _program(h):
    """The file name of the program that owns a window."""
    pid = W.DWORD(); u.GetWindowThreadProcessId(h, C.byref(pid)); key = (h, pid.value)
    if key not in _names:
        if len(_names) > 2000: _names.clear()
        p = k.OpenProcess(0x1000, False, pid.value)
        if not p: return ""
        b, n = C.create_unicode_buffer(600), W.DWORD(600); k.QueryFullProcessImageNameW(W.HANDLE(p), 0, b, C.byref(n)); k.CloseHandle(W.HANDLE(p)); _names[key] = os.path.basename(b.value)
    return _names[key]
def is_secret_open():
    """A password program shows on the screen, so the phone gets no pictures of it."""
    found = []
    def one(h, _):
        if u.IsWindowVisible(W.HWND(h)) and not u.IsIconic(W.HWND(h)):
            if SECRET.search(_program(h)):
                cloak = W.DWORD(); C.windll.dwmapi.DwmGetWindowAttribute(W.HWND(h), 14, C.byref(cloak), 4)
                if not cloak.value: found.append(h)
        return not found
    u.EnumWindows(ENUM(one), 0); return bool(found)
CAMERA = {"key": "camera", "sign": [], "before": "", "name": "The camera", "on": ("Camera is on", "Your phone is looking through this laptop."), "no": "The camera is switched off for phones on your laptop. Right-click Jarvis there to allow it.", "fail": "The camera could not be opened. Is another program using it?", "broke": "The camera stopped. Is another program using it, or is the internet slow?"}
SCREEN = {"key": "screen", "sign": ["screen"], "before": "screen-", "name": "The live screen", "on": ("Screen is shared", "Your phone sees this screen live."), "no": "The live screen is switched off on your laptop. Right-click Jarvis there to allow it.", "fail": "The live screen could not be started.", "broke": "The live screen stopped. Is the internet slow?"}
class Camera:
    def __init__(self, nova, where, reply, is_locked, one_job, kind=CAMERA):
        self.kind, self.is_hidden = kind, False
        self.nova, self.where, self.answer, self.is_locked, self.one_job = nova, where, reply, is_locked, one_job
        self.on, self.is_pairing, self.used, self.lock, self.turn = None, False, {}, threading.Lock(), 0
    def allowed(self): return self.nova.choices.get(self.kind["key"], True)
    coming, at = None, ""  # (phone, sid) while it starts, and how far that is: browser, sign, capture
    def step(self, id, sid, at):
        """Tells the phone how far the start really is. Beside the work, so that it costs no time. The database takes nothing more for a start that is over."""
        if not self.coming or self.coming[1] != sid: return
        self.at = at
        def tell():
            try:
                if self.coming and self.coming[1] == sid: self.answer(id, "work", cam="starting", sid=sid, at=self.at)
            except OSError: pass  # no internet for a moment: the next one says it
        threading.Thread(target=tell, daemon=True).start()
    def ask(self, id, c, sent):
        """One request of the phone. c: {cam, t, kid, mac, pub}."""
        what = str(c.get("cam")); say = lambda **k: self.answer(id, "done", **k)
        if what == "off": self.stop(self.kind["name"] + " is off."); return say(cam="off", why=self.kind["name"] + " is off.")  # always, however late it comes
        if time.time() - sent > 60: return say(cam="off", why="That was too long ago. Tap again.") if not self.on else None
        if not self.allowed(): self.stop(""); return say(cam="no", why=self.kind["no"])
        if self.is_locked(): self.stop(""); return say(cam="off", why="Your laptop is locked. Unlock it first.")
        if what == "pair":
            if self.is_pairing: return
            self.is_pairing = True; self.answer(id, "work", cam="wait"); return threading.Thread(target=self.pair, args=(id, str(c.get("pub")))).start()
        kid = str(c.get("kid")); p = phones().get(kid); t = c.get("t")
        good = p and isinstance(t, int) and abs(time.time() - t / 1000) < 90 and t > self.used.get(kid, 0) and hmac.compare_digest(mac(p["root"], f"{self.kind['before']}{what}|{t}").hex(), str(c.get("mac")))
        if not good: return say(cam="new", why="This phone is not paired with your laptop." if not p else "The request was not accepted. Check the clock of your phone, then tap again.")
        self.used[kid] = t
        if what == "beat":
            if self.on and self.on["kid"] == kid: self.on["beat"] = time.time(); return say(cam="on", sid=self.on["sid"], **({"hid": 1} if self.is_hidden else {}))
            if self.coming and self.coming[0] == kid: return self.answer(id, "work", cam="starting", sid=self.coming[1], at=self.at)  # a busy laptop needs its time
            return say(cam="off", why=self.why())
        if what == "on":
            if self.on and self.on["kid"] == kid: self.on["beat"] = time.time(); return say(cam="on", sid=self.on["sid"])
            if self.coming and self.coming[0] == kid: return self.answer(id, "work", cam="starting", sid=self.coming[1], at=self.at)
            self.stop(""); self.answer(id, "work", cam="starting"); threading.Thread(target=self.start, args=(id, kid, p["root"], self.turn)).start()
    def why(self): return getattr(self, "ended", "") or self.kind["name"] + " is off."
    def pair(self, id, pub):
        got, is_yes = {}, False
        try:
            if re.fullmatch(r"[A-Za-z0-9+/=]{80,100}", pub):
                r = subprocess.run([self.node(), os.path.join(HERE, "camera.mjs"), "pair"], input=json.dumps({"pub": pub}) + "\n", capture_output=True, text=True, creationflags=HIDDEN, timeout=30); got = json.loads(r.stdout or "{}")
            if got:
                self.answer(id, "work", cam="code", pub=got["pub"])
                is_yes = subprocess.run([sys.executable, os.path.join(HERE, "camsign.py"), "pair", got["code"][:3] + " " + got["code"][3:]], creationflags=HIDDEN, timeout=120, stdout=subprocess.DEVNULL).returncode == 7
        except (OSError, ValueError, subprocess.SubprocessError): pass
        finally: self.is_pairing = False
        if is_yes:
            kid = hashlib.sha256(base64.b64decode(pub)).hexdigest()[:16]; p = phones(); p[kid] = {"root": got["root"], "at": int(time.time())}
            keep(dict(sorted(p.items(), key=lambda x: -x[1]["at"])[:3])); self.answer(id, "done", cam="paired", kid=kid)
        else: self.answer(id, "done", cam="new", why="Your laptop did not say yes, so this phone is not paired.")
    def node(self): return shutil.which("node") or os.path.join(os.environ.get("ProgramFiles", ""), "nodejs", "node.exe")
    def start(self, id, kid, root, turn):
        with self.lock:
            sid, sign, cam, why, jobs = secrets.token_hex(16), None, None, self.kind["fail"], []
            try:
                self.coming, self.at = (kid, sid), "browser"; name = "" if os.environ.get("NOVA_CAMERA_TEST") else "the screen" if self.kind is SCREEN else device()
                if not name and not os.environ.get("NOVA_CAMERA_TEST"): why = "I found no camera on your laptop."; raise OSError
                w = self.where; c = json.load(open(os.path.join(w["dir"], "web", "config.json"), encoding="utf8"))
                # Both get ready at the same time, but the picture starts only when the sign stands on the screen.
                cam = subprocess.Popen([self.node(), os.path.join(HERE, "camera.mjs"), "run"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, creationflags=HIDDEN); jobs = [self.one_job(cam)]
                cam.stdin.write(json.dumps({"url": w.get("live") or c["url"], "key": c["key"], "topic": "cam-" + mac(root, "topic|" + sid).hex()[:40], "secret": base64.b64encode(mac(root, "picture|" + sid)).decode(), "profile": os.path.join(HOME, ("chrome-screen" if self.kind is SCREEN else "chrome-camera") + END), "screen": self.kind is SCREEN, "test": not name, "hide": self.kind is SCREEN and is_secret_open()}) + "\n"); cam.stdin.flush()
                threading.Thread(target=self.hear, args=(cam.stderr, id, sid), daemon=True).start(); self.answer(id, "work", cam="starting", sid=sid, at=self.at)
                sign = subprocess.Popen([sys.executable, os.path.join(HERE, "camsign.py"), *self.kind["sign"]], stdout=subprocess.PIPE, text=True, creationflags=HIDDEN); jobs.append(self.one_job(sign))
                if sign.stdout.readline().strip() != "ready": why = "The sign on the laptop did not appear, so it stayed off."; raise OSError
                self.step(id, sid, "sign"); cam.stdin.write("begin\n"); cam.stdin.flush(); first = threading.Timer(30, cam.kill); first.start(); is_on = cam.stdout.readline().strip() == "on"; first.cancel()
                if not is_on: raise OSError
                if turn != self.turn: why = self.why(); raise OSError  # turned off while it was starting
            except (OSError, ValueError):
                for p in (cam, sign):
                    if p and p.poll() is None: p.kill()
                for j in jobs: C.windll.kernel32.TerminateJobObject(W.HANDLE(j), 0)  # its hidden Chrome too
                self.coming = None
                if turn != self.turn: return  # something newer is going on, and that one answers
                self.say("did not start: " + why); self.ended = why; return self.answer(id, "done", cam="off", why=why)
            self.say("on"); self.ended = ""; self.on = {"sid": sid, "kid": kid, "sign": sign, "cam": cam, "jobs": jobs, "beat": time.time(), "id": id}; self.coming = None
            self.answer(id, "done", cam="on", sid=sid); threading.Thread(target=self.guard, args=(self.on,), daemon=True).start()
        self.nova.notice(*self.kind["on"])
    def say(self, words):
        """Why it came or went, for finding faults. Never what was seen."""
        from phone import note
        note(self.kind["name"].lower() + ": " + words)
    def hear(self, pipe, id, sid):
        for line in pipe:
            if line.strip() == "step capture": self.step(id, sid, "capture"); continue
            self.say({"road straight": "goes straight to the phone", "road round": "goes round through the app"}.get(line.strip(), "fault: " + line.strip()[:200]))
    def guard(self, o):
        """Looks after it all the time. Whatever ends one part ends all of it."""
        is_sent, self.is_hidden = True, False
        while self.on is o:
            quiet = time.time() - o["beat"]; is_seen = quiet < QUIET
            if self.kind is SCREEN: self.is_hidden = is_secret_open(); is_seen = is_seen and not self.is_hidden
            if is_seen != is_sent:
                is_sent = is_seen
                try: o["cam"].stdin.write("go\n" if is_seen else "pause\n"); o["cam"].stdin.flush()
                except OSError: pass
            why = "It was stopped on the laptop." if o["sign"].poll() is not None else self.kind["broke"] if o["cam"].poll() is not None else "Your laptop was locked, so it was turned off." if self.is_locked() else "It was switched off on the laptop." if not self.allowed() else "The phone was gone for a while, so it was turned off." if self.kind is SCREEN and quiet > 300 else ""
            if why: self.stop(why); break
            time.sleep(0.06 if self.kind is SCREEN else 0.3)
    def stop(self, why):
        self.turn += 1; o, self.on = self.on, None; self.ended = why
        if not o: return
        self.say("off: " + (why or "not allowed"))
        for p in (o["cam"], o["sign"]):
            if p.poll() is None: p.kill()
        for j in o["jobs"]: C.windll.kernel32.TerminateJobObject(W.HANDLE(j), 0)
        try: self.answer(o["id"], "done", cam="off", why=why)
        except OSError: pass
