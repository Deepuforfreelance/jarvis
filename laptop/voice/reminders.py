"""Reminders: kept in a file on this computer, told aloud here and sent to the phone when it is time."""
import json, os, re, time
from mine import HOME
PORT = os.environ.get("NOVA_PORT", "47613"); LIST = os.path.join(HOME, "reminders.json" if PORT == "47613" else f"reminders-{PORT}.json")
def load():
    try:
        with open(LIST, encoding="utf8") as f: return json.load(f)
    except (OSError, ValueError): return []
def keep(rows):
    with open(LIST + ".new", "w", encoding="utf8") as f: json.dump(rows, f, ensure_ascii=False)
    os.replace(LIST + ".new", LIST)
def when(t):
    a, now = time.localtime(t), time.localtime(); at = time.strftime("%I:%M %p", a).lstrip("0")
    return at if a[:3] == now[:3] else time.strftime("%A %d %B, ", a) + at
def add(words, t): keep(sorted(load() + [{"t": t, "w": words[:200]}], key=lambda r: r["t"])[-100:]); return f"I will remind you at {when(t)}: {words[:200]}"
def ask(a):
    rows = load(); cancel = (a.get("cancel") or "").lower().split()
    if cancel:
        gone = [r for r in rows if all(w in r["w"].lower() for w in cancel)]
        if len(gone) != 1: return "Which one? " + shown(gone or rows)
        keep([r for r in rows if r not in gone]); return "Taken away: " + gone[0]["w"]
    if not (a.get("words") or "").strip(): return shown(rows)
    if a.get("at"):
        try: t = time.mktime(time.strptime(a["at"].strip().replace("T", " ")[:16], "%Y-%m-%d %H:%M"))
        except ValueError: return "The time must look like 2026-12-31 18:30."
    elif a.get("minutes"): t = time.time() + 60 * a["minutes"]
    else: return "Give minutes, or at."
    return add(a["words"].strip(), t) if t > time.time() - 60 else "That time is already over."
def shown(rows): return "; ".join(f"{when(r['t'])}: {r['w']}" for r in rows) or "There are no reminders."
def due():
    """What must be told now, each once."""
    rows = load(); now = [r for r in rows if r["t"] <= time.time()]
    if now: keep([r for r in rows if r["t"] > time.time()])
    return [r["w"] if time.time() - r["t"] < 300 else f"{r['w']} (this was for {when(r['t'])})" for r in now]
UNIT = {"s": 1, "m": 60, "h": 3600}
SOON = re.compile(r"^\s*(?:(?:hey|ok|okay|please|jarvis|nova|can you|could you)[\s,.]+)*(?:remind me|set (?:a |an )?(?:reminder|timer|alarm))\s+(?:(?:to|about|that)\s+(?P<a>.+?)\s+)?(?:in|for|after)\s+(?P<n>\d{1,3}|a|an|half an|one|two|three|five|ten|fifteen|twenty|thirty)\s*(?P<u>seconds?|secs?|minutes?|mins?|hours?|hrs?)(?:\s+(?:to|about|that|for)\s+(?P<b>.+?))?(?:[\s,.]+please)?[\s.!]*$", re.I)
NUMBER = {"a": 1, "an": 1, "half an": .5, "one": 1, "two": 2, "three": 3, "five": 5, "ten": 10, "fifteen": 15, "twenty": 20, "thirty": 30}
def at_once(words):
    """"Remind me in ten minutes to call Ravi", without the brain."""
    m = SOON.match(words)
    if not m: return
    n = NUMBER.get(m["n"].lower()) or int(m["n"]); return add((m["a"] or m["b"] or "Your time is up").strip(" ."), time.time() + n * UNIT[m["u"][0].lower()])
