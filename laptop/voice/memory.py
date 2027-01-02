"""What Jarvis remembers by itself: facts the person told it (facts.txt, plain lines they can change) and what it was asked and did (journal.jsonl).
Both stay on this computer. Secrets are left out, and nothing private such as debts or a diary is kept."""
import json, os, re, sys, threading, time
from mine import HOME
import allow, friend, second, talks

PORT = os.environ.get("NOVA_PORT", "47613"); END = "" if PORT == "47613" else "-" + PORT
FACTS, JOURNAL = os.path.join(HOME, f"facts{END}.txt"), os.path.join(HOME, f"journal{END}.jsonl")
HEAD = "# What Jarvis remembers about you. One fact on each line. Change or delete any line you want.\n"
lock = threading.Lock()

def facts():
    try:
        with open(FACTS, encoding="utf8", errors="ignore") as f: return [x.strip() for x in f if x.strip() and not x.startswith("#")]
    except OSError: return []
def write(all_):
    with open(FACTS + ".new", "w", encoding="utf8") as f: f.write(HEAD + "\n".join(all_) + "\n")
    os.replace(FACTS + ".new", FACTS)
def save(fact, instead=""):
    """Keeps a fact. instead: words of an older one that is no longer true."""
    if allow.is_paused(): return second.ASIDE
    fact = second.clean(fact, 300)
    if len(fact) < 6: return "There is nothing to keep."
    if "(left out)" in fact or second.PRIVATE.search(fact): return "That is private or secret, so it is not kept. Tell the person."
    with lock:
        old = facts(); gone = [x for x in old if fits(x, instead)] if instead else []
        if len(gone) > 1: return "More than one memory fits those words, so none was changed: " + " / ".join(gone[:6])
        kept = [x for x in old if x not in gone and x.lower() != fact.lower()] + [fact]; write(kept[-200:])
    return "I will remember: " + fact + (". Instead of: " + "; ".join(gone) if gone else "")
def fits(line, words): want = second.terms(words); return bool(want) and all(re.search(r"\b" + re.escape(w), line, re.I) for w in want)
def forget(words):
    with lock:
        old = facts(); gone = [x for x in old if fits(x, words)]
        if not gone: return "There is no memory like that. I remember: " + ("; ".join(old[-12:]) or "nothing yet")
        if len(gone) > 1: return "More than one fits. Ask which one, then use its own words: " + " / ".join(gone[:8])
        write([x for x in old if x not in gone]); return "Forgotten: " + gone[0]
# ---- The Memory page of the phone: f are the facts, w is how the person likes things (my-way.txt), and the name they are called by.
def _lines(path):
    try:
        with open(path, encoding="utf8", errors="ignore") as f: return [x.rstrip("\n") for x in f]
    except OSError: return []
def _replace(path, rows):
    with open(path + ".new", "w", encoding="utf8") as f: f.write("\n".join(rows) + "\n")
    os.replace(path + ".new", path)
def rows(): return [["f", x] for x in facts()] + [["w", x] for x in second.way().split("\n") if x]
def change(do, k, old, new):
    """Adds, changes or takes out one line, exactly the one that was meant. Gives back why not, or nothing when it is done."""
    path = FACTS if k == "f" else second.WAY
    if do != "drop":
        was, new = new, second.clean(new, 600)
        if len(new) < 3: return "Write a few words first."
        if "(left out)" in new or second.PRIVATE.search(was): return "That is private. Jarvis does not keep passwords, email addresses, phone numbers, debts or diary notes."
    with lock:
        second.way(); all_ = _lines(path) or ([HEAD.strip()] if k == "f" else []); said = [x.strip() for x in all_]; is_line = lambda x: x and not x.startswith("#")
        at = next((i for i, x in enumerate(said) if is_line(x) and (x == old or len(old) == 600 and x.startswith(old))), -1) if old else -1; twin = next((i for i, x in enumerate(said) if do != "drop" and is_line(x) and x.lower() == new.lower() and i != at), -1)
        if do == "drop":
            if at < 0: return ""  # gone already
            all_.pop(at)
        elif do == "set":
            if at < 0: return "" if twin >= 0 else "This one was changed on your laptop meanwhile. Here is how it is now."
            all_[at] = new
            if twin >= 0: all_.pop(twin)
        elif twin >= 0: return ""
        elif sum(map(is_line, said)) >= (200 if k == "f" else 60) or k == "w" and sum(map(len, said)) > 5500: return "The memory is full. Delete something first."
        else: all_.append(new)
        _replace(path, all_)
    return ""
def call_me(name):
    """An empty name: none is used."""
    name = " ".join(re.sub(r"[#<>\n]", " ", name).split())[:24]; _replace(friend.FILE, [x for x in _lines(friend.FILE) if x.startswith("#")] + ([name] if name else []))
def serve(m, most=3300):
    """do: list, add, set, drop, name. k: f or w; old: the line that is meant; x: the new words; from: where the list goes on, because one answer holds only so much."""
    do, text = str(m.get("do")), lambda n: m[n].strip() if isinstance(m.get(n), str) else ""
    if allow.is_paused(): return {"rows": [], "shut": 1}
    out = {}
    if do == "name": call_me(text("x"))
    elif do in ("add", "set", "drop") and m.get("k") in ("f", "w"):
        why = change(do, m["k"], text("old"), text("x"))
        if why: out["why"] = why
    at = m.get("from") if do == "list" and isinstance(m.get("from"), int) and m["from"] > 0 else 0; all_ = rows()
    out.update(name=friend.call(), all=len(all_), at=at, rows=[]); size = lambda: len(json.dumps(json.dumps(out, ensure_ascii=False), ensure_ascii=False))
    for r in all_[at:]:
        out["rows"].append([r[0], r[1][:600]])
        if size() > most and len(out["rows"]) > 1: out["rows"].pop(); break
    if at + len(out["rows"]) < len(all_): out["next"] = at + len(out["rows"])
    return out
def log(asked, said, seconds=0, is_done=True):
    """One task, after it is over."""
    talks.keep(asked, said, is_done)
    a, b = second.clean(asked, 400), second.clean(said or "", 400)
    if not a or second.PRIVATE.search(a) or second.PRIVATE.search(b): return
    with lock:
        with open(JOURNAL, "a", encoding="utf8") as f: f.write(json.dumps({"at": time.strftime("%Y-%m-%d %H:%M"), "asked": a, "said": b, "took": round(seconds), "done": is_done}, ensure_ascii=False) + "\n")
        if os.path.getsize(JOURNAL) > 3_000_000:
            with open(JOURNAL, encoding="utf8") as f: rows = f.readlines()[-3000:]
            with open(JOURNAL + ".new", "w", encoding="utf8") as f: f.writelines(rows)
            os.replace(JOURNAL + ".new", JOURNAL)
def tasks():
    out = []
    try:
        with open(JOURNAL, encoding="utf8", errors="ignore") as f:
            for l in f:
                try: out.append(json.loads(l))
                except ValueError: pass
    except OSError: pass
    return out
def told(rows): return "\n".join(f"[{r['at']}] Asked: {r['asked'][:200]} | {'Result' if r.get('done', True) else 'Stopped'}: {r['said'][:220] or '(none)'}" for r in rows)
# Words that point back to something: then the brain gets what fits without having to ask for it.
BACK = re.compile(r"\b(?:last time|again|as before|like before|earlier|previous(?:ly)?|yesterday|last (?:week|month|night|chat|conversation)|the other day|continue|carry on|where (?:we|i) (?:left|stopped)|we (?:talked|discussed|decided|spoke|agreed|planned|made|built|did)|i (?:told|said|asked|mentioned)|you (?:said|told|did|made)|remember|remind me what|my (?:plan|idea|project|usual)|the same)\b", re.I)
def hint(words, now=0):
    """What comes to mind by itself. now: the conversation that the brain has before it already."""
    is_back = BACK.search(words)
    got = [talks.fits(words, now) or (is_back and talks.told([r for r in talks.rows() if r["c"] != now and not talks.is_apart(r)][-5:])), is_back and len(second.terms(words)) > 1 and second.recall(words)[:2600]]
    return "\n".join(x for x in got if x)
AGAIN = re.compile(r"^\s*(?:(?:hey|ok|okay|please|jarvis|nova|now|and)[\s,.]+)*(?:do|run|try)\s+(?:it|that|this|the (?:same|last) (?:thing|task|one))\s+(?:once\s+)?(?:again|once more|one more time)(?:[\s,.]+(?:please|jarvis|now))*[\s.!]*$", re.I)
def last_task():
    """The last real request, for "do that again"."""
    for r in reversed(tasks()[-15:]):
        if not AGAIN.match(r["asked"]): return r["asked"]

if __name__ == "__main__": print(talks.find(" ".join(sys.argv[1:])))
