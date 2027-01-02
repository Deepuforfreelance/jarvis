"""Lets the person ask Jarvis from their own phone app. This computer opens no door: every few seconds it asks the app's private database
whether its owner, signed in on their phone, sent something. Only that sign-in can write there; the key kept here can read those requests and answer them.
Nothing runs without ~/.claude/nova-voice/phone.json: {"dir": the app's folder, with web/config.json and private/feed-key.txt, "push": the address that passes alerts on}. phone/setup.mjs writes it."""
import alerts, friend, memory, talks, json, os, re, threading, time, urllib.error, urllib.request

HOME = os.environ.get("NOVA_HOME") or os.path.expanduser("~/.claude/nova-voice")
FILE = os.environ.get("NOVA_PHONE") or os.path.join(HOME, "phone.json")
SHOT = os.path.join(HOME, "phone-shot.txt")
LOG = os.path.join(HOME, "phone-log.txt")
MODE = re.compile(r"^\s*(?:(?:hey|ok|okay|please|jarvis|nova|now)[\s,.]+)*(?:(wake up|be active|active(?: mode)?|activate|get active|start listening|go active)|(?:take (?:a |some )?|go to |go to the |)(?:rest|sleep)(?: mode)?|stop listening)(?:[\s,.]+(?:jarvis|nova|now|please))*[\s.!]*$", re.I)
def note(what):
    """What the phone asked and what came of it, on this computer only, so that a fault can be found. The newest 200 lines."""
    try:
        old = open(LOG, encoding="utf8").readlines()[-199:] if os.path.exists(LOG) else []
        with open(LOG, "w", encoding="utf8") as f: f.writelines(old + [time.strftime("%Y-%m-%d %H:%M:%S  ") + " ".join(what.split())[:300] + "\n"])
    except OSError: pass
FRESH = 180  # seconds. An older request is not carried out: the computer was off, and the moment has passed.

class Phone:
    def __init__(self, nova, is_locked, one_job=None):
        self.nova, self.is_locked, self.last, self.task = nova, is_locked, [], ""
        self.id, self.ctx, self.told, self.done, self.gone, self.ended = None, "", "", None, 0, {}
        self.shot = self.soon = 0; self.prog, self.prog_at, self.is_telling, self.tell_lock = None, 0.0, False, threading.Lock()  # where a picture for the phone is
        self.waits = {}  # requests from the phone that wait until the work before them is done
        try:
            with open(FILE, encoding="utf8") as f: self.where = json.load(f)
        except (OSError, ValueError): return
        import camera
        self.camera = camera.Camera(nova, self.where, self.reply, is_locked, one_job); self.cam_seen = {}
        self.screen = camera.Camera(nova, self.where, self.reply, is_locked, one_job, camera.SCREEN)
        threading.Thread(target=self.run, daemon=True).start()
    def call(self, name, on=None, **body):
        """on: hears how many signs are on their way, and of how many."""
        d = self.where["dir"]
        with open(os.path.join(d, "web", "config.json"), encoding="utf8") as f: c = json.load(f)
        with open(os.path.join(d, "private", "feed-key.txt"), encoding="utf8") as f: body["k"] = f.read().strip()
        q = urllib.request.Request((self.where.get("url") or c["url"]) + "/rest/v1/rpc/" + name, data=json.dumps(body).encode(), headers={"apikey": c["key"], "Content-Type": "application/json"})
        if on:
            whole = q.data; q.add_header("Content-Length", str(len(whole)))
            def parts():
                for i in range(0, len(whole), 16384): yield whole[i:i + 16384]; on(min(i + 16384, len(whole)), len(whole))
            q.data = parts()
        with urllib.request.urlopen(q, timeout=15) as r: return json.load(r)
    def reply(self, id, st, **what):
        now = int(time.time() * 1000)
        return self.call("phone_idea", idea=id, answer={"st": st, "reply": json.dumps({"jv": 1, **what}, ensure_ascii=False), **({"doneAt": now} if st == "done" else {"workAt": now})})
    def run(self):
        slow, checked = 3, 0
        while True:
            try:
                if self.id or self.nova.choices.get("phone", True): self.look()
                slow = 3
                if time.time() - checked > 1800: checked = time.time(); self.old_shot()
            except Exception as e:  # no internet, or an odd answer: ask less often, but never stop asking
                if slow == 3: note("could not reach the phone app: " + type(e).__name__)
                slow = min(30, slow * 2)
            time.sleep(1 if slow == 3 and (self.id or time.time() < self.soon or self.camera.on or self.camera.is_pairing or self.screen.on or self.screen.is_pairing) else slow)
    def look(self):
        asked = {}
        for x in self.call("phone_ideas"):
            try: c = json.loads(x.get("ctx") or "")
            except ValueError: continue
            if x.get("kind") == "ask" and isinstance(c, dict) and c.get("jarvis") == 1: asked[x["id"]] = (x, c)
        n = self.nova
        for id, (x, c) in asked.items():
            if id == self.id: continue
            if "sub" in c: self.alerts(id, c); continue
            if "cam" in c:  # one record, asked again and again
                if self.cam_seen.get(id) != x.get("ctx"): self.cam_seen[id] = x.get("ctx"); (self.screen if "screen" in id else self.camera).ask(id, c, (x.get("sentAt") or 0) / 1000)
                continue
            if "talks" in c: self.chats(id, c, (x.get("sentAt") or 0) / 1000); continue
            if "mem" in c: self.memory(id, c, (x.get("sentAt") or 0) / 1000); continue
            if c.get("mode"): self.mode(id, c, (x.get("sentAt") or 0) / 1000); continue
            age = time.time() - (x.get("sentAt") or 0) / 1000
            words = " ".join((x.get("title") or "").split())[:1000]
            if id in self.ended: self.reply(id, "done", **self.ended[id])  # the phone wrote over the answer: give it again
            elif x["st"] == "work" and id not in self.waits: self.reply(id, "done", say="Jarvis was started again in the middle of this. Please ask again.")
            elif age > FRESH and id not in self.waits: self.reply(id, "done", say="Your computer was off or offline when you sent this, so I did not do it. Send it again if you still want it.")
            elif MODE.match(words): m = "on" if MODE.match(words)[1] else "off"; is_on = n.far_mode(m == "on"); note(f"{words} -> {is_on}"); self.reply(id, "done", say="I am active on your laptop now." if is_on else "I am resting. You can still ask me from here." if m == "off" else "I could not turn the microphone on. Open Set up hearing on the laptop.")
            elif self.is_locked(): note(f"{words} -> the computer is locked"); self.reply(id, "done", say="Your computer is locked. Unlock it, then ask me again.")
            elif c.get("stop") and id in self.waits: self.waits.pop(id); self.reply(id, "done", say="Stopped.")
            elif self.id or n.is_working:  # more, while it works: into the work itself, or next in line
                if id in self.waits: continue
                if words and not c.get("chat") and n.add_far(words): note(f"{words} -> added to the work"); self.ended[id] = {"say": "Added to what I am doing.", "added": 1}; self.reply(id, "done", **self.ended[id])
                elif len(self.waits) < 5: self.waits[id] = 1; note(f"{words} -> waits"); self.reply(id, "work", steps=[])
                else: self.reply(id, "done", say="Five things are waiting already. Send this again when one is done.")
            elif words:
                self.waits.pop(id, None)
                self.last, self.task, self.shot, self.prog = [], "", 0, None; self.id, self.ctx, self.told, self.done, self.gone = id, "", "", None, 0
                self.reply(id, "work", steps=[]); threading.Thread(target=self.do, args=(id, words), daemon=True).start()
        if not self.id: return
        if self.id in asked:
            x, c = asked[self.id]; self.gone = 0
            if x.get("ctx") != self.ctx:  # the phone wrote its whole record again, so what was told may be gone
                self.ctx, self.told = x.get("ctx"), ""
                a = c.get("ans") if isinstance(c.get("ans"), dict) else {}
                if c.get("stop") and self.done is None:
                    n.stop()
                    for w in list(self.waits): self.waits.pop(w); self.ended[w] = {"say": "Stopped, so I did not start this."}; self.reply(w, "done", **self.ended[w])
                elif n.asking and a.get("q") == self.name(n.asking) and a.get("a") in ("yes", "no"): n.answer(a["a"])
        else:
            self.gone += 1
            if self.gone > 4:  # deleted on the phone: stop
                if self.done is None: n.stop()
                self.id = None; return
        if self.done is not None:
            self.ended[self.id] = {"steps": self.last, "task": self.task, "say": self.done[:1800], **({"shot": self.shot} if self.shot else {}), **({"prog": self.prog} if self.prog and (self.shot or self.prog.get("bad")) else {})}
            size = lambda **more: len(json.dumps(json.dumps({**self.ended[self.id], **more}, ensure_ascii=False), ensure_ascii=False))
            while size() > 3700: self.ended[self.id]["say"] = self.ended[self.id]["say"][:-100]
            pic = getattr(n, "pic", None)  # the drawing of this answer; the database takes 4000 signs in all
            if pic and self.done in (pic[0], friend.sir(pic[0])) and size(pic=pic[1]) < 3700: self.ended[self.id]["pic"] = pic[1]
            self.reply(self.id, "done", **self.ended[self.id]); self.id = None; return
        self.tell()
    def tell(self):
        """What the work is at now, if that is new."""
        with self.tell_lock:
            n = self.nova; a = n.asking; self.last, self.task = self.steps() or self.last, n.task[:160] or self.task
            what = {"steps": self.last, "task": self.task, **({"ask": {"q": self.name(a), "t": a["question"], "d": a["detail"]}} if a else {}), **({"prog": self.prog} if self.prog else {})}
            if self.id and self.done is None and json.dumps(what) != self.told: self.reply(self.id, "work", **what); self.told = json.dumps(what)
    def step(self, at, **more):
        """How far a picture for the phone really is: capture, pack, send, sent. bad: it failed there. t: what each stage took, in seconds; b: its size; n: how much of it is on its way.
        The phone is told beside the work, so that it costs the picture no time."""
        if not self.id: return  # asked for at the laptop: no phone is waiting
        now, p = time.time(), self.prog or {"at": "", "t": {}}; at = at or p["at"]; t = dict(p["t"])
        if at != p["at"]:
            if p["at"]: t[p["at"]] = round(now - self.prog_at, 2)
            self.prog_at = now
        self.prog = {**p, "at": at, "t": t, **more}
        if not self.is_telling: self.is_telling = True; threading.Thread(target=self.tell_steps, daemon=True).start()
    def tell_steps(self):
        try:
            was = None
            while was is not self.prog and self.id and self.done is None: was = self.prog; self.tell()
        except (OSError, ValueError): pass  # no internet for a moment: the next look says it
        finally: self.is_telling = False
    def mode(self, id, c, sent):
        """The phone's buttons, and the question how it is now. Buttons tapped one after the other come together in "all"; "n" goes back, so the phone knows which question was answered."""
        self.soon = time.time() + 25  # the page is open: look every second
        for want in (c["all"][:9] if isinstance(c.get("all"), list) and c["all"] else [c["mode"]]): self.switch(str(want), time.time() - sent > FRESH)
        n, w = self.nova, getattr(self.nova, "news", None)
        news = w.for_phone() if w else {}
        while w and len(json.dumps([w.jobs(), news], ensure_ascii=False)) > 2400 and news["list"]: news["list"].pop()  # the database takes at most 4000 letters
        self.reply(id, "done", **({"n": c["n"]} if isinstance(c.get("n"), int) else {}), **({"jobs": w.jobs(), "news": news, "now": int(time.time())} if w else {}), **({"ask": self.question(n.asking)} if n.asking else {}), asks=n.level_of_asking, talk=n.choices.get("mode", "task"), muted=bool(n.choices.get("mute", False)), mic=bool(n.has_mic), hears=n.state == "hearing", name=bool(n.wake), call=friend.call(), on=bool(self.nova.is_awake), busy=bool(self.nova.is_working), locked=bool(self.is_locked()))
    def question(self, a): return {"q": self.name(a), "t": a["question"][:240], "d": a["detail"][:500]}
    def switch(self, want, is_late):
        n = self.nova
        m = re.fullmatch(r"ans:([\w.-]{1,60}):(yes|no)", want)  # the pop-up's answer, also for work that was started at the laptop
        if m:
            if n.asking and m[1] == self.name(n.asking): note(f"answer from the phone: {m[2]}"); n.answer(m[2])
            return
        if want == "halt" and not is_late: n.stop(); return note("stopped from the phone")
        if want.startswith("level:") and not is_late and want[6:] != n.level_of_asking: note(f"asks: {n.set_level(want[6:], True, 'the phone')}"); return
        if want in ("on", "off") and not is_late: note(f"button {want} -> {self.nova.far_mode(want == 'on')}")
        if want in ("micon", "micoff") and not is_late: note(f"microphone {want} -> {n.mic(want == 'micon')}")
        if want in ("chat", "task") and not is_late and want != n.choices.get("mode", "task"): n.set_mode(want); note(f"mode from the phone: {want}")
        if want == "mute" or want == "unmute" and not is_late: n.mute(want == "mute"); note(f"voice from the phone: {want}")
        w = getattr(n, "news", None)
        if w and not is_late and w.switch(want): note(f"news from the phone: {want[:12]}")
    def chats(self, id, c, sent):
        """Our chats, on the phone: the list, one conversation, going on with it, a new one, or taking one out. A late tap changes nothing."""
        self.soon = time.time() + 25; m = c["talks"] if isinstance(c["talks"], dict) else {}; was = talks.current()
        if m.get("do") in ("drop", "go", "new") and time.time() - sent > FRESH: m = {"do": "list"}
        got = talks.serve(m, 3300)
        if talks.current() != was: self.nova.renew_all()
        note(f"our chats: {m.get('do')}"); self.reply(id, "done", **({"n": c["n"]} if isinstance(c.get("n"), int) else {}), **got)
    def memory(self, id, c, sent):
        """The Memory page: what is remembered, and the person's own changes to it. A late tap changes nothing. What is in it is never noted here."""
        self.soon = time.time() + 40; m = c["mem"] if isinstance(c["mem"], dict) else {}; is_late = m.get("do") != "list" and time.time() - sent > FRESH
        before = (memory.rows(), friend.call()); got = memory.serve({"do": "list"} if is_late else m)
        if is_late: got["why"] = "Your laptop was away for too long, so nothing was changed. Try again."
        if (memory.rows(), friend.call()) != before: note(f"memory changed from the phone: {m.get('do')}"); self.nova.renew_all()  # a fresh brain that knows it
        self.reply(id, "done", **({"n": c["n"]} if isinstance(c.get("n"), int) else {}), **got)
    def alerts(self, id, c):
        """The phone asks to be told when a long job is done, or not any more. A first alert shows that it works."""
        is_off = bool(c.get("off")); is_kept = alerts.keep(c["sub"], is_off); has_come = False
        if is_kept and not is_off:
            if not self.nova.choices.get("alerts", True): self.nova.choices["alerts"] = True; self.nova.keep_choices()
            has_come = alerts.send("Jarvis will tell you here", "When a long job on your laptop is done, you see it like this.", "hello")
        note(f"alerts to the phone: kept {is_kept}, off {is_off}, arrived {has_come}"); self.reply(id, "done", on=is_kept and not is_off, came=has_come)
    def send_shot(self, picture):
        """A picture of the screen, into the person's own app. There is one record, so a new picture takes the place of the old one."""
        if not getattr(self, "where", None): return "The phone app is not connected."
        at = int(time.time() * 1000); size = len(picture)
        if picture: self.step("send", b=size, n=0)
        self.call("phone_feed", on=(lambda n, all: self.step("send", n=min(n, size))) if picture and self.id else None, docs=[{"col": "lists/know", "id": "jarvisshot", "data": {"at": at, "img": picture}}])
        if picture: self.step("sent")
        self.shot = at; self.keep_shot(at if picture else 0); note("picture of the screen sent to the phone" if picture else "old picture taken away"); return ""
    def keep_shot(self, at):
        try:
            with open(SHOT, "w", encoding="utf8") as f: f.write(str(at))
        except OSError: pass
    def old_shot(self):
        """A picture stays in the app for one day."""
        try:
            with open(SHOT, encoding="utf8") as f: at = int(f.read() or 0)
        except (OSError, ValueError): return
        if at and time.time() - at / 1000 > 86400: self.send_shot("")
    def name(self, asking): return f"{asking['id']}-{int(asking['at'] * 1000)}"
    def steps(self): return [[x[:80], m] for x, m in self.nova.rows()][-10:]
    def do(self, id, words):
        try: said = self.nova.do_far(words)
        except Exception: said = "Something went wrong on the computer. Please ask again."
        note(f"{words} -> {said or 'stopped'}")
        if self.id == id: self.done = friend.sir(said or "Stopped.")
