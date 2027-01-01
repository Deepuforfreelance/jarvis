"""What goes on without the person asking: what each Claude chat is doing now, what is finished or waits for them, and new notifications of their other apps.
The notifications come from Windows itself, through its own permission (Settings, Privacy, Notifications). They are shown and read out as they are, by fixed sentences: they never reach the brain, so nothing written in them can give an order.
On the phone only the app and the sender are shown, unless the person switches the words on. Codes and bank messages are never passed on."""
import allow, alerts, base64, ctypes as C, json, os, re, subprocess, threading, time

HOME = os.environ.get("NOVA_HOME") or os.path.expanduser("~/.claude/nova-voice")
CHATS = os.environ.get("NOVA_CHATS") or os.path.join(HOME, "chats")
LONG = 120  # seconds of work of a chat, before its end is told
SECRET = re.compile(r"\b(otp|one[- ]time|passcode|password|pin|cvv|verification|verify|security code|login code|sign[- ]?in code|code is|debited|credited|a/?c|account no|balance|upi|kyc)\b|\b\d{4,8}\b.{0,40}\bcode\b|\bcode\b.{0,40}\b\d{4,8}\b", re.I)
OWN = ("claude", "jarvis", "python", "windows powershell")
READER = r"""
$ErrorActionPreference='Stop'; [Console]::OutputEncoding=New-Object Text.UTF8Encoding $false; Add-Type -AssemblyName System.Runtime.WindowsRuntime
$null=[Windows.UI.Notifications.Management.UserNotificationListener,Windows.UI.Notifications.Management,ContentType=WindowsRuntime]; $null=[Windows.UI.Notifications.UserNotification,Windows.UI.Notifications,ContentType=WindowsRuntime]
$l=[Windows.UI.Notifications.Management.UserNotificationListener]::Current
if($l.GetAccessStatus() -ne 'Allowed'){'{"off":1}';exit}
$m=([System.WindowsRuntimeSystemExtensions].GetMethods()|?{$_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1'})[0].MakeGenericMethod([System.Collections.Generic.IReadOnlyList[Windows.UI.Notifications.UserNotification]])
$seen=@{}; $first=$true
while($true){
  $t=$m.Invoke($null,@($l.GetNotificationsAsync(1))); if(-not $t.Wait(9000)){exit}
  $now=@{}
  foreach($n in $t.Result){ $now[$n.Id]=1; if($seen[$n.Id] -or $first){continue}
    try{ $app='';try{$app=$n.AppInfo.DisplayInfo.DisplayName}catch{}; $x=@($n.Notification.Visual.GetBinding('ToastGeneric').GetTextElements()|%{$_.Text})
      if($x.Count){ @{app="$app";who="$($x[0])";text="$(@($x|select -Skip 1) -join ' ')"}|ConvertTo-Json -Compress } }catch{} }
  if($first){'{"ready":1}'}; $seen=$now; $first=$false; [Console]::Out.Flush(); Start-Sleep -Milliseconds 3000
}"""

def flat(t, n): return " ".join("".join(c for c in str(t) if c.isprintable() or c.isspace()).split())[:n]
def clean(m):
    """One notification as it may be shown: {app, who, text}. None: not worth telling."""
    app, who, text = flat(m.get("app"), 40) or "An app", flat(m.get("who"), 70), flat(m.get("text"), 300)
    if app.lower() in OWN or not who and not text: return None
    if SECRET.search(who + " " + text): return {"app": app, "who": "", "text": "", "secret": True}
    return {"app": app, "who": who, "text": text}
def sentence(items):
    """Several notifications in one spoken sentence, without what is written in them."""
    out = []
    for app in dict.fromkeys(x["app"] for x in items):
        mine = [x for x in items if x["app"] == app]; who = list(dict.fromkeys(x["who"] for x in mine if x["who"]))
        out.append((f"{app}: {len(mine)} new" if len(mine) > 1 else f"{app}: something new") + (" from " + " and ".join(who[:2]) + (" and others" if len(who) > 2 else "") if who else ", a private code or bank message" if all(x.get("secret") for x in mine) else "") + ".")
    return " ".join(out[:3]) + (f" And {len(out) - 3} other apps." if len(out) > 3 else "")
def is_busy_screen():
    """A film, a game or a presentation over the whole screen."""
    s = C.c_int(5); C.windll.shell32.SHQueryUserNotificationState(C.byref(s)); return s.value in (2, 3, 4)
def ago(s): return "just now" if s < 60 else f"{int(s // 60)} min" if s < 3600 else f"{int(s // 3600)} h"

class News:
    def __init__(self, nova):
        self.nova, self.chats, self.list, self.new, self.p, self.why, self.last = nova, {}, [], [], None, "", {}
        self.lock = threading.Lock(); os.makedirs(CHATS, exist_ok=True); self.is_closed = False
        for job in (self.watch_chats, self.watch_apps, self.tell_apps): threading.Thread(target=job, daemon=True).start()
    def is_on(self): return self.nova.choices.get("news", True)
    # -- the chats
    def read(self):
        if not allow.may_read_chats(): return {}
        out = {}
        for n in os.listdir(CHATS):
            path = os.path.join(CHATS, n)
            if not n.endswith(".json"): continue
            try:
                if time.time() - os.path.getmtime(path) > 86400: os.remove(path); continue
                with open(path, encoding="utf8") as f: m = json.load(f)
                out[n[:-5]] = {"t": flat(m.get("t"), 80) or "A Claude chat", "s": flat(m.get("s"), 200), "m": str(m.get("m")), "since": float(m.get("since") or 0) / 1000, "at": float(m.get("at") or 0) / 1000}
            except (OSError, ValueError, TypeError, AttributeError): pass
        return out
    def watch_chats(self):
        self.chats = self.read(); told = {i: (x["m"], x["since"]) for i, x in self.chats.items()}
        while not self.is_closed:
            time.sleep(2)
            try: self.chats = now = self.read()
            except OSError: continue
            for i, x in now.items():
                key = (x["m"], x["since"], x["s"] if x["m"] == "asks" else "")
                if told.get(i) == key: continue
                if x["m"] == "asks" and time.time() - x["at"] < 6: continue  # a quick answer needs no telling
                told[i] = key
                if x["m"] == "asks": self.tell("Claude needs you", f"{x['t']}: {x['s']}", i, key)
                elif x["m"] in ("done", "stopped") and x["at"] - x["since"] >= LONG: self.tell("Claude is done" if x["m"] == "done" else "Claude stopped", f"{x['t']}. {x['s']}", i, key)
    def tell(self, title, words, id, key):
        """On this screen at once. When nobody touches the computer after that, on the phone too, if it is still so."""
        n = self.nova
        if not n.choices.get("alerts", True): return
        n.notice(title, words, title + ". " + words[:160])
        def later():
            if not alerts.is_on() or not alerts.is_away(): return
            x = self.chats.get(id)
            if x and (x["m"], x["since"]) == key[:2]: alerts.send(title, words, "chat")
        threading.Thread(target=later, daemon=True).start()
    def jobs(self):
        """What is being worked on, the newest first; then what ended in the last hour."""
        now, n, out = time.time(), self.nova, []
        if n.is_working: out.append({"t": flat(n.task, 70) or "Your request", "s": "Waiting for your yes" if n.asking else flat(n.step, 70), "m": "asks" if n.asking else "work", "since": int(n.began or now), "by": "Jarvis"})
        order = {"asks": 0, "work": 1}
        for x in sorted(self.chats.values(), key=lambda x: (order.get(x["m"], 2), -x["at"])):
            is_live = x["m"] in order
            if now - x["at"] > (5400 if is_live else 3600) or x["m"] not in ("asks", "work", "done", "stopped"): continue
            out.append({"t": x["t"][:70], "s": x["s"][:80], "m": x["m"], "since": int(x["since"] if is_live else x["at"]), "by": "Claude"})
        return out[:6]
    def say_jobs(self):
        L = self.jobs(); on = [x for x in L if x["m"] == "work" and x["t"] != self.nova.task]; asks = [x for x in L if x["m"] == "asks"]; done = [x for x in L if x["m"] == "done"]
        out = [f"Waiting for you: {x['t']}." for x in asks[:2]] + [f"Working now, for {ago(time.time() - x['since'])}: {x['t']}" + (f". Right now: {x['s']}." if x["s"] else ".") for x in on[:3]] + ([f"Finished in the last hour: {'; '.join(x['t'] for x in done[:3])}."] if done else [])
        return " ".join(out) or "Nothing is being worked on right now."
    # -- the other apps
    def watch_apps(self):
        wait = 5
        while not self.is_closed:
            if not self.is_on(): self.stop_reader(); time.sleep(2); continue
            try:
                self.p = subprocess.Popen(["powershell.exe", "-NoProfile", "-NonInteractive", "-EncodedCommand", base64.b64encode(READER.encode("utf-16-le")).decode()], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, encoding="utf8", errors="replace", creationflags=0x08000000 | 0x4000)
                threading.Thread(target=self.guard, args=(self.p,), daemon=True).start()
                for line in self.p.stdout:
                    try: m = json.loads(line)
                    except ValueError: continue
                    if "off" in m: self.why = "Windows does not let apps see notifications. It is in Settings, Privacy and security, Notifications."; wait = 600
                    elif "ready" in m: self.why, wait = "", 5
                    else: self.add(m)
            except OSError: pass
            for _ in range(wait):
                if self.is_closed: return
                time.sleep(1)
            wait = min(300, wait * 2) if wait < 600 else wait
    def guard(self, p):
        while p.poll() is None and self.is_on() and not self.is_closed: time.sleep(1)
        if p.poll() is None: p.kill()
    def stop_reader(self):
        if self.p and self.p.poll() is None: self.p.kill()
        self.p = None
        with self.lock: self.list, self.new = [], []
    def close(self): self.is_closed = True; self.stop_reader()
    def add(self, m):
        x = clean(m)
        if not x or not self.is_on(): return
        x["at"] = int(time.time())
        with self.lock:
            self.list = ([x] + self.list)[:30]
            if x["app"] not in self.nova.choices.get("news_off", []): self.new.append(x)
    def tell_apps(self):
        while not self.is_closed:
            time.sleep(1)
            with self.lock:
                if not self.new or time.time() - self.new[-1]["at"] < 4 and time.time() - self.new[0]["at"] < 15: continue
                if time.time() - self.last.get("at", 0) < 20: continue  # many at once become one sentence
                got, self.new = self.new, []
            self.last["at"] = time.time(); said = sentence(got)
            if not is_busy_screen(): self.nova.notice("New for you", said, said)
            threading.Thread(target=self.to_phone, args=(got, said), daemon=True).start()
    def to_phone(self, got, said):
        if not alerts.is_on() or not alerts.is_away() or not self.is_on(): return
        words = self.nova.choices.get("news_words", False)
        if len(got) == 1: x = got[0]; alerts.send(x["app"] + (": " + x["who"] if x["who"] else ""), x["text"] if words and x["text"] else "A private code or bank message. Look on your laptop." if x.get("secret") else "Something new on your laptop.", "news")
        else: alerts.send(f"{len(got)} new on your laptop", said, "news")
    def say_news(self):
        if not self.is_on(): return "News from your apps is switched off."
        if self.why: return self.why
        with self.lock: L = [x for x in self.list if time.time() - x["at"] < 6 * 3600]
        return sentence(L) if L else "Nothing new from your other apps."
    def for_phone(self):
        c = self.nova.choices; words = c.get("news_words", False)
        with self.lock: L = list(self.list[:8]) if self.is_on() else []
        return {"on": self.is_on(), "words": words, "off": c.get("news_off", [])[:12], **({"why": self.why} if self.why else {}), "list": [{"a": x["app"], "w": x["who"][:50] or ("Private" if x.get("secret") else ""), **({"x": x["text"][:90]} if words and x["text"] else {}), "at": x["at"]} for x in L]}
    def switch(self, want):
        """A switch from the phone or the menu."""
        c = self.nova.choices; name = want.split(":", 1)[1][:40] if ":" in want else ""
        if want in ("newson", "newsoff"): c["news"] = want == "newson"; None if c["news"] else self.stop_reader()
        elif want in ("wordson", "wordsoff"): c["news_words"] = want == "wordson"
        elif want.startswith("appoff:") and name: c["news_off"] = sorted({*c.get("news_off", []), name})[:12]
        elif want.startswith("appon:"): c["news_off"] = [x for x in c.get("news_off", []) if x != name]
        else: return False
        self.nova.keep_choices(); return True
