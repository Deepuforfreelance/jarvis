"""Whose data Jarvis may read, and which. Nothing of the person is read before they said yes on the setup page (setup.json).
Every Claude account has its own memory: when another account signs in, Jarvis stops and asks whether it is still the same person. If not, what it knew is put away under that account, and the new person starts empty.
An account is kept only as a fingerprint (account.json), never as an address."""
import hashlib, json, os, subprocess, time
from mine import HOME, program

FILE, WHO, APART = os.path.join(HOME, "setup.json"), os.path.join(HOME, "account.json"), os.path.join(HOME, "other-people")
OWN = ("setup.json", "second.db", "facts.txt", "journal.jsonl", "talks.jsonl", "talk-now.json", "my-way.txt", "my-words.txt", "my-places.txt", "my-chats", "call-me.txt", "routines.json", "areas.json", "phone.json", "camera.dat", "drafts", "chats")  # all that belongs to one person
def load(path):
    try:
        with open(path, encoding="utf8") as f: x = json.load(f); return x if isinstance(x, dict) else {}
    except (OSError, ValueError): return {}
def save(path, what):
    with open(path + ".new", "w", encoding="utf8") as f: json.dump(what, f)
    os.replace(path + ".new", path)
def setup(**new):
    """The choices of the setup page. A Jarvis from before this page goes on as it was."""
    s = load(FILE)
    if not s: was = os.path.exists(os.path.join(HOME, "second.db")) and not os.path.exists(FILE); s = {"done": was, "chats": was}; new = new or s  # settled at the first look, before anything is made here
    if new: s.update(new); save(FILE, s)
    return s
def is_done(): return bool(setup().get("done"))
def may_read_chats(): return bool(setup().get("chats")) and not is_paused()
def since(): return setup().get("since", "")
def account():
    """Who is signed in to Claude on this computer: in, email, plan."""
    exe = os.environ.get("NOVA_CLAUDE") or program()
    if not exe: return {"in": False, "missing": True}
    try: x = json.loads(subprocess.run([exe, "auth", "status", "--json"], capture_output=True, text=True, encoding="utf8", timeout=25, creationflags=0x08000000).stdout or "{}")
    except (OSError, ValueError, subprocess.SubprocessError): return {"in": False}
    return {"in": bool(x.get("loggedIn")), "email": x.get("email") or "", "plan": x.get("subscriptionType") or ""}
def mark(a): return hashlib.sha256(("jarvis " + a["email"].lower()).encode()).hexdigest()[:20] if a.get("in") and a.get("email") else ""
def is_paused(): return bool(load(WHO).get("asks"))
def check(a=None):
    """Looks whether the same person is signed in. True: everything is as before."""
    m, w = mark(a or account()), load(WHO)
    if not m: return not w.get("asks")  # nobody, or not known: nothing changes
    if not w.get("mine"): save(WHO, {"mine": [m]}); return True
    if m in w["mine"]:
        if w.pop("asks", None): save(WHO, w)
        return True
    if w.get("asks") != m: save(WHO, {**w, "asks": m})
    return False
def same():
    """It is still the same person, with a second account."""
    w = load(WHO)
    if w.get("asks"): save(WHO, {"mine": w["mine"] + [w["asks"]]})
def other():
    """Another person: what was known is put away, and what this one had comes back, if there is any."""
    w = load(WHO); new = w.get("asks")
    if not new: return
    away, back, moved = os.path.join(APART, w["mine"][0]), "", []
    for d in os.listdir(APART) if os.path.isdir(APART) else []:
        if new in load(os.path.join(APART, d, "account.json")).get("mine", []): back = os.path.join(APART, d)
    os.makedirs(away, exist_ok=True)
    try:
        for name in OWN:
            a, b = os.path.join(HOME, name), os.path.join(away, name)
            if os.path.exists(a) and not os.path.exists(b): os.rename(a, b); moved.append((a, b))
    except OSError:  # a file is in use: put everything back rather than mix two people
        for a, b in reversed(moved): os.rename(b, a)
        raise
    save(os.path.join(away, "account.json"), {"mine": w["mine"]}); mine = [new]
    if back:
        mine = load(os.path.join(back, "account.json"))["mine"]
        for name in OWN:
            if os.path.exists(os.path.join(back, name)): os.rename(os.path.join(back, name), os.path.join(HOME, name))
        os.remove(os.path.join(back, "account.json")); os.rmdir(back)
    else: save(FILE, {"done": False, "chats": False, "since": time.strftime("%Y-%m-%d %H:%M", time.gmtime())})  # older chats on this computer are the other person's
    save(WHO, {"mine": mine})
