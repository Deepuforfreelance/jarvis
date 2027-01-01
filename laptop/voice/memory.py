"""What Jarvis remembers by itself: facts the person told it (facts.txt, plain lines they can change) and what it was asked and did (journal.jsonl).
Both stay on this computer. Secrets are left out, and nothing private such as debts or a diary is kept."""
import json, os, re, sys, threading, time
from mine import HOME
import allow, second

PORT = os.environ.get("NOVA_PORT", "47613"); END = "" if PORT == "47613" else "-" + PORT
FACTS, JOURNAL = os.path.join(HOME, f"facts{END}.txt"), os.path.join(HOME, f"journal{END}.jsonl")
HEAD = "# What Jarvis remembers about you. One fact on each line. Change or delete any line you want.\n"
lock = threading.Lock()
is_apart = lambda t, words="": (a := second.area("", t)) in second.APART and a not in words.lower()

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
def log(asked, said, seconds=0, is_done=True):
    """One task, after it is over."""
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
def recent(n=6): return told([r for r in tasks() if not is_apart(r["asked"] + " " + r["said"])][-n:])
def find(words="", days=0):
    """What Jarvis was asked and did before, newest last."""
    rows = [r for r in tasks() if not is_apart(r["asked"] + " " + r["said"], words)]
    if days: since = time.strftime("%Y-%m-%d", time.localtime(time.time() - (days - 1) * 86400)); rows = [r for r in rows if r["at"][:10] >= since]
    want = second.terms(words)
    if want:
        score = lambda r: sum(w in (r["asked"] + " " + r["said"]).lower() for w in want)
        rows = sorted((r for r in rows if score(r)), key=lambda r: (score(r), r["at"]))[-12:]
    return told(rows[-25:]) or "Nothing like that among my own tasks."
# Words that point back to something: then the brain gets what fits without having to ask for it.
BACK = re.compile(r"\b(?:last time|again|as before|like before|earlier|previous(?:ly)?|yesterday|last (?:week|month|night|chat|conversation)|the other day|continue|carry on|where (?:we|i) (?:left|stopped)|we (?:talked|discussed|decided|spoke|agreed|planned|made|built|did)|i (?:told|said|asked|mentioned)|you (?:said|told|did|made)|remember|remind me what|my (?:plan|idea|project|usual)|the same)\b", re.I)
def hint(words):
    if not BACK.search(words): return ""
    got = [x for x in (told([r for r in tasks() if not is_apart(r["asked"] + r["said"])][-5:]), second.recall(words)[:2600] if len(second.terms(words)) > 1 else "") if x]
    return "\n".join(got)
AGAIN = re.compile(r"^\s*(?:(?:hey|ok|okay|please|jarvis|nova|now|and)[\s,.]+)*(?:do|run|try)\s+(?:it|that|this|the (?:same|last) (?:thing|task|one))\s+(?:once\s+)?(?:again|once more|one more time)(?:[\s,.]+(?:please|jarvis|now))*[\s.!]*$", re.I)
def last_task():
    """The last real request, for "do that again"."""
    for r in reversed(tasks()[-15:]):
        if not AGAIN.match(r["asked"]): return r["asked"]

if __name__ == "__main__": print(find(" ".join(sys.argv[1:])))
