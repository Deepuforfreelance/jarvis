"""Every conversation with Jarvis, kept in full: what the person said and what Jarvis answered (talks.jsonl, only on this computer).
A conversation goes on for as long as the two keep talking; after a long pause, or "new chat", the next one begins. An older one can be taken up again.
Secrets are left out, and private things such as debts or a diary are not kept, as in memory.py."""
import json, math, os, re, threading, time
from mine import HOME
import allow, second

PORT = os.environ.get("NOVA_PORT", "47613"); END = "" if PORT == "47613" else "-" + PORT
FILE, NOW, JOURNAL = (os.path.join(HOME, f"{n}{END}.{x}") for n, x in (("talks", "jsonl"), ("talk-now", "json"), ("journal", "jsonl")))
PAUSE = 45 * 60  # seconds of silence after which a new conversation begins
lock = threading.RLock()
stamp = lambda s: time.strftime("%Y-%m-%d %H:%M", time.localtime(s))
def secs(at):
    try: return time.mktime(time.strptime(at, "%Y-%m-%d %H:%M"))
    except ValueError: return 0
is_apart = lambda r, words="": (a := second.area("", r["asked"] + " " + r["said"])) in second.APART and a not in words.lower()

def read(path):
    out = []
    try:
        with open(path, encoding="utf8", errors="ignore") as f:
            for l in f:
                try: r = json.loads(l)
                except ValueError: continue
                if isinstance(r, dict) and isinstance(r.get("asked"), str) and isinstance(r.get("said"), str) and isinstance(r.get("at"), str): out.append(r)
    except OSError: pass
    return out
def write(path, all_):
    with open(path + ".new", "w", encoding="utf8") as f: f.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in all_)
    os.replace(path + ".new", path)
_held = (None, [])
def rows():
    """All turns, oldest first. The first time, the tasks from before this file existed are taken over."""
    global _held
    with lock:
        if not os.path.exists(FILE):
            old, c, last = read(JOURNAL), 0, 0
            for r in old:
                t = secs(r["at"]); c = c if c and t - last <= PAUSE else int(t * 1000) if int(t * 1000) > c else c + 1; last = t; r["c"] = c
            if not old: return []
            write(FILE, old)
        s = os.stat(FILE); key = (s.st_mtime_ns, s.st_size)
        if _held[0] != key: _held = (key, [r for r in read(FILE) if isinstance(r.get("c"), int)])
        return _held[1]
def _point(c, at):
    with open(NOW + ".new", "w", encoding="utf8") as f: json.dump({"c": c, "at": at}, f)
    os.replace(NOW + ".new", NOW)
def current():
    """The conversation that goes on now, or 0: the next words begin a new one."""
    try:
        with open(NOW, encoding="utf8") as f: n = json.load(f)
        return n["c"] if time.time() - n["at"] <= PAUSE else 0
    except (OSError, ValueError, KeyError, TypeError): return 0
def new(): _point(0, time.time())
def go(c):
    """Takes up an older conversation. Gives back its title."""
    t = next((t for t in chats(0) if t["i"] == c), None)
    if t: _point(c, time.time())
    return t["t"] if t else ""
def keep(asked, said, is_done=True):
    """One turn, after it is over."""
    if allow.is_paused(): return
    a, b = second.clean(asked, 2000), second.clean(said or "", 4000)
    if not a or second.PRIVATE.search(a) or second.PRIVATE.search(b): return
    with lock:
        rows(); now = time.time(); c = current() or int(now * 1000); _point(c, now)
        with open(FILE, "a", encoding="utf8") as f: f.write(json.dumps({"c": c, "at": stamp(now), "asked": a, "said": b, "done": is_done}, ensure_ascii=False) + "\n")
def chats(most=40, words=""):
    """The conversations, newest first: i its number, t its title, a when it was last used, n how many turns, s the last answer."""
    by = {}
    for r in rows(): by.setdefault(r["c"], []).append(r)
    want = second.terms(words); out = []
    for c, l in by.items():
        if want and not all(any(w in (r["asked"] + " " + r["said"]).lower() for r in l) for w in want): continue
        t = l[0]["asked"]; out.append({"i": c, "t": t[:1].upper() + t[1:70] + ("…" if len(t) > 70 else ""), "a": int(secs(l[-1]["at"])), "n": len(l), "s": l[-1]["said"][:90]})
    now = current(); out.sort(key=lambda t: (t["i"] == now, t["a"], t["i"]), reverse=True); return out[:most] if most else out
def turns(c): return [r for r in rows() if r["c"] == c]
def drop(c):
    """Takes one conversation out for good, also from the list of tasks."""
    with lock:
        gone = {(r["at"], r["asked"][:400]) for r in turns(c)}
        if not gone: return False
        write(FILE, [r for r in rows() if r["c"] != c]); write(JOURNAL, [r for r in read(JOURNAL) if (r["at"], r["asked"]) not in gone])
        if current() == c: new()
        return True

def told(all_, most=220): return "\n".join(f"[{r['at']}] They: {r['asked'][:most]} | You: {r['said'][:most] or ('(nothing)' if r.get('done', True) else '(stopped)')}" for r in all_)
def earlier(c, most=7000):
    """The end of a conversation, for a mind that was not there or has started again."""
    out = []
    for r in reversed(turns(c)[-30:]):
        out.insert(0, told([r], 900)); most -= len(out[0])
        if most < 0: break
    return "\n".join(out)
def latest(n=8):
    """The newest conversations, one line each."""
    by = {}
    for r in rows():
        if not is_apart(r): by.setdefault(r["c"], []).append(r)
    return "\n".join(f"[{l[-1]['at']}] {l[0]['asked'][:110]}" + (f" … {l[-1]['asked'][:90]}" if len(l) > 1 else "") + f" ({len(l)} turns)" for l in list(by.values())[-n:])
def best(words, n=3, but=0, least=2):
    """The turns that fit, by how rare the words are that they share. Nothing when it is only chance."""
    want = second.terms(words); all_ = [r for r in rows() if r["c"] != but and not is_apart(r, words)]
    if not want or not all_: return []
    texts = [set(re.findall(r"[a-z0-9]+", (r["asked"] + " " + r["said"]).lower())) for r in all_]
    has = {w: [any(x == w or len(w) > 3 and x.startswith(w) for x in t) for t in texts] for w in want}; rare = {w: math.log(1 + len(all_) / (1 + sum(h))) for w, h in has.items()}
    got = [(sum(rare[w] for w in want if has[w][i]), sum(has[w][i] for w in want), i) for i in range(len(all_))]
    need = min(least, len(want)); return [all_[i] for s, k, i in sorted(got, reverse=True)[:n] if k >= need]
def fits(words, but=0):
    """What comes to mind by itself, for any request: only what shares at least two telling words."""
    return told(sorted(best(words, 3, but), key=lambda r: r["at"]), 500) if len(second.terms(words)) > 1 else ""
def find(words="", days=0):
    """For the brain: what the two said before, oldest first."""
    if allow.is_paused(): return second.ASIDE
    since = stamp(time.time() - (days - 1) * 86400)[:10] if days else ""; fit = lambda r: r["at"][:10] >= since and not is_apart(r, words)
    if second.terms(words): out = told(sorted([r for r in best(words, 200, 0, 1) if fit(r)][:10], key=lambda r: r["at"]), 700)
    else: out = told([r for r in rows() if fit(r)][-30:], 260)
    return out or "Nothing like that in our conversations."

def serve(m, most=0):
    """For the pages that show them. do: list, open, go, new, drop. most: how long the answer may be, 0 is any length."""
    do = m.get("do"); c = m.get("i") if isinstance(m.get("i"), int) else 0; size = lambda x: len(json.dumps(json.dumps(x, ensure_ascii=False), ensure_ascii=False))
    if allow.is_paused(): return {"list": [], "shut": 1}
    if do == "open":
        all_ = turns(c)
        if not all_: return {"gone": 1}
        out = {"i": c, "now": int(current() == c), "turns": [{"a": int(secs(r["at"])), "y": r["asked"], "j": r["said"] or ("" if r.get("done", True) else "(stopped)")} for r in all_], "more": 0}
        if most:
            out["turns"] = [{"a": t["a"], "y": t["y"][:400], "j": t["j"][:900]} for t in out["turns"]]
            while size(out) > most and len(out["turns"]) > 1: out["turns"].pop(0); out["more"] = 1
            while size(out) > most: t = out["turns"][0]; t["y"], t["j"] = t["y"][:len(t["y"]) * 2 // 3], t["j"][:len(t["j"]) * 2 // 3]
        return out
    if do == "drop": drop(c)
    elif do == "new": new()
    elif do == "go": go(c)
    l = chats(200 if not most else 30, str(m.get("q") or "")[:80]); out = {"list": l, "now": current(), "all": len(chats(0))}
    while most and size(out) > most and l: l.pop()
    return out
if __name__ == "__main__":
    import sys; print(find(" ".join(sys.argv[1:])))
