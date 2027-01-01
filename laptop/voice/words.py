"""Puts right, at once and only on this computer, names that the speech service cannot know. It compares how words sound with the person's own
words: their list (my-words.txt), names they often write, and their programs. Words they use themselves as everyday words are left alone."""
import collections, difflib, json, os, re, sqlite3, sys, threading, time
from mine import HOME, lines

# What "Claude" is heard as. It is short, so only these, and only where somebody is spoken to or a program is meant.
CLAUDE = r"(?:clot|cloth|clothe|clothes|clod|clawed|claud|claught|claw|klaud|klaude|lod|loud|cloud|clout|clad)"
TOLD = re.compile(r"\b(?:ask|tell)\s+" + CLAUDE + r"\b|\bopen\s+(?:clot|clod|clawed|claud|claught|claw|klaude?|lod|clad)\b|\b(?:chat|session|conversation|message)s?\s+(?:in|on|to|from|with)\s+" + CLAUDE + r"\b|\b(?:in|to)\s+(?:claught|claud|klaude?|clod|clot|lod)\b", re.I)
GOOGLE = re.compile(r"^\s*(?:google|hey google|ok google|a|he|hay|hey|hi)[\s,]+(jarvis)\b[\s,]*", re.I)  # the speech service likes its own name better

def key(text):
    """How it sounds, roughly: the consonants, with those that are mixed up made the same."""
    t = re.sub(r"[^a-z]", "", text.lower())
    for a, b in (("ph", "f"), ("sch", "s"), ("sh", "s"), ("th", "t"), ("ch", "c"), ("ck", "k"), ("q", "k"), ("x", "ks"), ("gh", "g"), ("wh", "w")): t = t.replace(a, b)
    t = re.sub(r"c(?=[eiy])", "s", t).translate(str.maketrans("czvwdj", "ksbbtg")); t = re.sub(r"(?<=.)h", "", t)
    return re.sub(r"(.)\1+", r"\1", re.sub(r"[aeiouy]", "", t))
def flat(t): return re.sub(r"[^a-z]", "", t.lower())

class Words:
    def __init__(self): self.names, self.usual, self.pairs, self.at, self.lock = {}, set(), [], 0.0, threading.Lock()
    def load(self):
        names, pairs, usual, big, low = [], [], set(), collections.Counter(), collections.Counter()
        for x in lines():
            a, _, b = x.partition("=")
            (pairs.append((a.strip(), b.strip())) if b.strip() else names.append(a.strip()))
        try:
            d = sqlite3.connect(f"file:{os.path.join(HOME, 'second.db')}?mode=ro", uri=True, timeout=1)
            for (t,) in d.execute("select asked from said"):
                if not t or len(t) > 3000: continue
                for part in re.split(r"[.!?\n]", t):
                    for i, w in enumerate(re.findall(r"[A-Za-z][A-Za-z]{2,}", part)):
                        if w[0].islower(): low[w] += 1
                        elif i and not w.isupper(): big[w] += 1
            d.close()
        except sqlite3.Error: pass
        names += [w for w, n in big.most_common(300) if n >= 3 and n > 2 * low[w.lower()] and len(w) > 4]
        try:
            with open(os.path.join(HOME, "programs.json"), encoding="utf8") as f: names += [n for n, _ in json.load(f) if re.fullmatch(r"[A-Za-z]{5,}", n)]
        except (OSError, ValueError): pass
        got, all_names = {}, {flat(n) for n in names}
        for n in names:
            if len(key(n)) >= 4 and key(n) not in got: got[key(n)] = n  # a short sound fits too much
        usual = {w for w, n in low.items() if n >= 2 and w not in all_names}
        self.names, self.pairs, self.usual, self.at = got, pairs, usual, time.time()
    def ready(self):
        with self.lock:
            if time.time() - self.at > 900:
                try: self.load()
                except Exception: self.at = time.time()
    def fix(self, text):
        """(the words put right, how many names were found in them)"""
        self.ready(); text = GOOGLE.sub(lambda m: m[1] + " ", text); found = 0
        text, n = TOLD.subn(lambda m: re.sub(rf"\b{CLAUDE}\b", "Claude", m[0], flags=re.I), text); found += n
        for a, b in self.pairs:  # one word, or words nobody says: at once. An ordinary phrase only after "the", "my", "of"
            is_odd = " " not in a and a.lower() not in self.usual
            way = rf"\b{re.escape(a)}\b" if is_odd else rf"\b(the|my|of|our|in|open)\s+{re.escape(a)}\b"
            text, n = re.subn(way, (lambda m: f"{m[1]} {b}") if not is_odd else (lambda m: b), text, flags=re.I); found += n
        w = text.split(); i = 0; out = []
        while i < len(w):
            hit = None
            for size in (4, 3, 2, 1):
                part = w[i:i + size]
                if len(part) < size: continue
                core = " ".join(part); name = self.names.get(key(core))
                if not name: continue
                end = re.search(r"('s)?[.,!?]*$", core)[0]
                if flat(core) == flat(name) or flat(core) == flat(name) + "s": hit = (size, name + end if size == 1 and "'" not in core and flat(core) == flat(name) else core); break
                close = difflib.SequenceMatcher(None, flat(core), flat(name), False).ratio()
                known = all(re.sub(r"[^a-z]", "", x.lower()) in self.usual or len(x) < 3 for x in part)
                before = out[-1].lower() if out else ""
                # Several everyday words that only together sound like a name: only where a name must stand.
                if size > 1 and any(key(x) in self.names for x in part): continue
                if close < (0.35 if size == 1 else 0.5) or known and (size == 1 or before not in ("the", "my", "our", "of", "open")): continue
                if size > 1 and part[0].lower() in ("the", "to", "a", "an", "my", "of", "in", "on", "and", "for", "open"): continue
                hit = (size, name + end); break
            if hit:
                out.append(hit[1]); i += hit[0]; found += 1
            else: out.append(w[i]); i += 1
        return " ".join(out), found
    def best(self, heard, others=()):
        """Of everything that was perhaps said, the one with the most names the person uses. The first counts most."""
        got = [self.fix(x) for x in [heard, *[o for o in others if o and o != heard]][:5]]
        if not got: return heard
        return max(enumerate(got), key=lambda x: x[1][1] - x[0] * 0.3 - (1 if abs(len(x[1][0]) - len(got[0][0])) > 14 else 0))[1][0]
