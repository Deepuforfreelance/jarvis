"""The laptop's camera, seen from the person's own paired phone. Only then: when that phone asks, with its key; when nobody has switched it off here; when this screen is unlocked and its red sign shows.
A phone is paired once, by a Yes on this screen. Pictures are locked for that phone, go through a live channel and are kept nowhere. Sound is never taken. Jarvis's brain has no way to start it."""
import base64, ctypes as C, ctypes.wintypes as W, hashlib, hmac, json, os, re, secrets, shutil, subprocess, sys, threading, time

HERE = os.path.dirname(os.path.abspath(__file__)); HOME = os.path.expanduser("~/.claude/nova-voice")
FILE = os.environ.get("NOVA_CAMERA") or os.path.join(HOME, "camera.dat")
FFMPEG = os.path.join(HOME, "video", "ffmpeg.exe")
ID = re.compile(r"^jarvis-cam(-own)?$")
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

class Camera:
    def __init__(self, nova, where, reply, is_locked, one_job):
        self.nova, self.where, self.answer, self.is_locked, self.one_job = nova, where, reply, is_locked, one_job
        self.on, self.is_pairing, self.used, self.lock, self.turn = None, False, {}, threading.Lock(), 0
    def allowed(self): return self.nova.choices.get("camera", True)
    def ask(self, id, c, sent):
        """One request of the phone. c: {cam, t, kid, mac, pub}."""
        what = str(c.get("cam")); say = lambda **k: self.answer(id, "done", **k)
        if what == "off": self.stop("The camera is off."); return say(cam="off", why="The camera is off.")  # always, however late it comes
        if time.time() - sent > 60: return say(cam="off", why="That was too long ago. Tap again.") if not self.on else None
        if not self.allowed(): self.stop(""); return say(cam="no", why="The camera is switched off for phones on your laptop. Right-click Jarvis there to allow it.")
        if self.is_locked(): self.stop(""); return say(cam="off", why="Your laptop is locked. The camera works only while its screen can show that it is on.")
        if what == "pair":
            if self.is_pairing: return
            self.is_pairing = True; self.answer(id, "work", cam="wait"); return threading.Thread(target=self.pair, args=(id, str(c.get("pub")))).start()
        kid = str(c.get("kid")); p = phones().get(kid); t = c.get("t")
        good = p and isinstance(t, int) and abs(time.time() - t / 1000) < 90 and t > self.used.get(kid, 0) and hmac.compare_digest(mac(p["root"], f"{what}|{t}").hex(), str(c.get("mac")))
        if not good: return say(cam="new", why="This phone is not paired with your laptop." if not p else "The request was not accepted. Check the clock of your phone, then tap again.")
        self.used[kid] = t
        if what == "beat":
            if self.on and self.on["kid"] == kid: self.on["beat"] = time.time(); return say(cam="on", sid=self.on["sid"])
            return say(cam="off", why=self.why())
        if what == "on":
            if self.on and self.on["kid"] == kid: self.on["beat"] = time.time(); return say(cam="on", sid=self.on["sid"])
            self.stop(""); self.answer(id, "work", cam="starting"); threading.Thread(target=self.start, args=(id, kid, p["root"], self.turn)).start()
    def why(self): return getattr(self, "ended", "") or "The camera is off."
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
            sid, sign, cam, why = secrets.token_hex(16), None, None, "The camera could not be opened. Is another program using it?"
            try:
                name = "" if os.environ.get("NOVA_CAMERA_TEST") else device()
                if not name and not os.environ.get("NOVA_CAMERA_TEST"): why = "I found no camera on your laptop."; raise OSError
                sign = subprocess.Popen([sys.executable, os.path.join(HERE, "camsign.py")], stdout=subprocess.PIPE, text=True, creationflags=HIDDEN); jobs = [self.one_job(sign)]
                if sign.stdout.readline().strip() != "ready": why = "The sign on the laptop did not appear, so the camera stayed off."; raise OSError
                w = self.where; c = json.load(open(os.path.join(w["dir"], "web", "config.json"), encoding="utf8"))
                cam = subprocess.Popen([self.node(), os.path.join(HERE, "camera.mjs"), "run"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, creationflags=HIDDEN); jobs.append(self.one_job(cam))
                cam.stdin.write(json.dumps({"url": w.get("live") or c["url"], "key": c["key"], "topic": "cam-" + mac(root, "topic|" + sid).hex()[:40], "secret": base64.b64encode(mac(root, "picture|" + sid)).decode(), "ffmpeg": FFMPEG, "device": name}) + "\n"); cam.stdin.flush()
                self.answer(id, "work", cam="starting", sid=sid); first = threading.Timer(25, cam.kill); first.start(); is_on = cam.stdout.readline().strip() == "on"; first.cancel()
                if not is_on: raise OSError
                if turn != self.turn: why = self.why(); raise OSError  # turned off while it was starting
            except (OSError, ValueError):
                for p in (cam, sign):
                    if p and p.poll() is None: p.kill()
                if turn != self.turn: return  # something newer is going on, and that one answers
                self.ended = why; return self.answer(id, "done", cam="off", why=why)
            self.ended = ""; self.on = {"sid": sid, "kid": kid, "sign": sign, "cam": cam, "jobs": jobs, "beat": time.time(), "id": id}
            self.answer(id, "done", cam="on", sid=sid); threading.Thread(target=self.guard, args=(self.on,), daemon=True).start()
        self.nova.notice("Camera is on", "Your phone is looking through this laptop.")
    def guard(self, o):
        """Looks after it three times a second. Whatever ends one part ends all of it."""
        is_sent = True
        while self.on is o:
            is_seen = time.time() - o["beat"] < QUIET
            if is_seen != is_sent:
                is_sent = is_seen
                try: o["cam"].stdin.write("go\n" if is_seen else "pause\n"); o["cam"].stdin.flush()
                except OSError: pass
            why = "It was stopped on the laptop." if o["sign"].poll() is not None else "The camera stopped. Is another program using it, or is the internet slow?" if o["cam"].poll() is not None else "Your laptop was locked, so the camera went off." if self.is_locked() else "The camera was switched off on the laptop." if not self.allowed() else ""
            if why: self.stop(why); break
            time.sleep(0.3)
    def stop(self, why):
        self.turn += 1; o, self.on = self.on, None; self.ended = why
        if not o: return
        for p in (o["cam"], o["sign"]):
            if p.poll() is None: p.kill()
        for j in o["jobs"]: C.windll.kernel32.TerminateJobObject(W.HANDLE(j), 0)
        try: self.answer(o["id"], "done", cam="off", why=why)
        except OSError: pass
