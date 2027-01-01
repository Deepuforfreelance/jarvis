"""Tells the person's own phone that a long job is done, or that somebody waits for their answer. The words go to their own page, which passes them, locked, to the phone's alert service."""
import ctypes as C, json, os, time, urllib.parse, urllib.request

HOME = os.environ.get("NOVA_HOME") or os.path.expanduser("~/.claude/nova-voice")
FILE = os.environ.get("NOVA_PHONE") or os.path.join(HOME, "phone.json")
SUBS = FILE[:-5] + "-alerts.json"  # the phones that asked for alerts
CHOICES = os.path.join(HOME, f"float-choices-{os.environ.get('NOVA_PORT', '47613')}.json")
HOSTS = ("web.push.apple.com", "fcm.googleapis.com", "updates.push.services.mozilla.com")
LONG = 45  # seconds that a job of Jarvis takes before its end is worth an alert

def _read(path, other):
    try:
        with open(path, encoding="utf8") as f: return json.load(f)
    except (OSError, ValueError): return other
def _write(what):
    with open(SUBS + ".new", "w", encoding="utf8") as f: json.dump(what, f)
    os.replace(SUBS + ".new", SUBS)
def is_on(): return bool(_read(SUBS, [])) and _read(CHOICES, {}).get("alerts", True)
def keep(sub, is_off=False):
    """Adds or takes away a phone. Only the real alert services are written to."""
    try: end = str(sub["endpoint"]); keys = {k: str(sub["keys"][k])[:200] for k in ("p256dh", "auth")}
    except (KeyError, TypeError): return False
    at = urllib.parse.urlsplit(end)
    if at.scheme != "https" or not (at.hostname in HOSTS or (at.hostname or "").endswith(".notify.windows.com")) or len(end) > 1000: return False
    rest = [s for s in _read(SUBS, []) if s["endpoint"] != end]
    _write(rest if is_off else (rest + [{"endpoint": end, "keys": keys}])[-3:]); return True
def send(title, words="", id="job"):
    """True if a phone took it."""
    subs = _read(SUBS, []); where = _read(FILE, {})
    if not subs or not where.get("push") or not is_on(): return False
    token = _read(os.path.join(where["dir"], "private", "push-key.json"), {}).get("token", "")
    body = {"subs": subs, "alert": {"id": f"jarvis-{id}-{int(time.time())}", "h": " ".join(title.split())[:110], "b": " ".join(words.split())[:230], "g": "jarvis"}}
    q = urllib.request.Request(where["push"], data=json.dumps(body).encode(), headers={"Content-Type": "application/json", "x-phone": token})
    try:
        with urllib.request.urlopen(q, timeout=20) as r: got = json.load(r)
    except (OSError, ValueError): return False
    if got.get("gone"): _write([s for s in subs if s["endpoint"] not in got["gone"]])
    return bool(got.get("ok"))
class _Last(C.Structure): _fields_ = [("size", C.c_uint), ("at", C.c_uint)]
def idle():
    """Seconds since a key or the mouse was last used."""
    a = _Last(8); C.windll.user32.GetLastInputInfo(C.byref(a)); return ((C.windll.kernel32.GetTickCount() - a.at) & 0xFFFFFFFF) / 1000
def is_away(quiet=45, idle=idle, now=time.time, sleep=time.sleep):
    """Whether the person has left: from now on nothing is touched for a while. Somebody who goes on working has seen it already."""
    since = now()
    while True:
        rest = idle()
        if now() - rest > since + 1.5: return False
        if rest >= quiet: return True
        sleep(2)

