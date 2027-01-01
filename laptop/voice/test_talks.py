"""Whether Jarvis keeps and remembers its conversations, tried in an empty place. Nothing of yours is touched and no account is used.
   python laptop/voice/test_talks.py"""
import json, os, sys, tempfile, time, types
HERE = os.path.dirname(os.path.abspath(__file__)); T = tempfile.mkdtemp(prefix="jarvis-talks-"); BAD = []
os.environ.update(NOVA_HOME=T, NOVA_CHATS=os.path.join(T, "none")); [os.environ.pop(x, None) for x in ("NOVA_SECOND", "NOVA_PORT")]; sys.path.insert(0, HERE)
with open(os.path.join(T, "areas.json"), "w", encoding="utf8") as f: json.dump({"bakery": {"words": "bakery|sourdough", "apart": True}}, f)
import allow, memory, talks, phone
allow.is_paused = lambda: False
def ok(name, is_ok, got=""): print("ok  " if is_ok else "FAIL", name, "" if is_ok else got); BAD.append(name) if not is_ok else None
real, off = time.time, [0]; time.time = lambda: real() + off[0]
with open(memory.JOURNAL, "w", encoding="utf8") as f:
    for at, a, b in (("2026-11-02 09:00", "Plan the pottery class for Maya", "The class is on Tuesday at six."), ("2026-11-02 09:10", "Make it an hour later", "Now it is at seven."), ("2026-11-03 18:00", "What is the weather", "Sunny.")): f.write(json.dumps({"at": at, "asked": a, "said": b, "took": 1, "done": True}) + "\n")
ok("older tasks become conversations", [t["n"] for t in talks.chats()] == [1, 2], talks.chats())
ok("nothing goes on at first", talks.current() == 0)
memory.log("My sister Lena lands on Friday at nine", "Good to know. I can remind you."); a = talks.current()
long = "The plan has many parts. " * 90; memory.log("Write the plan for her visit", long)
ok("one conversation goes on", a and talks.current() == a and len(talks.turns(a)) == 2)
ok("answers are kept in full", len(talks.turns(a)[1]["said"]) > 2000)
memory.log("My password is hunter22hunter22", "I will not keep that."); ok("no secret is kept", "hunter22hunter22" not in open(talks.FILE, encoding="utf8").read())
n = len(talks.rows()); memory.log("How much debt do I have", "Ask me later."); ok("private things are not kept", len(talks.rows()) == n)
off[0] = 3600; ok("after a long pause a new one begins", talks.current() == 0); memory.log("Play some jazz", "Playing."); b = talks.current(); ok("and it is another one", b and b != a)
ok("something told before comes to mind by itself", "Lena" in memory.hint("when does my sister land", b), memory.hint("when does my sister land", b))
ok("and not when nothing fits", memory.hint("make the window bigger", b) == "", memory.hint("make the window bigger", b))
ok("what is before it already does not come twice", "Lena" not in memory.hint("when does my sister land", a))
ok("the brain finds the words", "Tuesday at six" in talks.find("pottery class") and "Sunny" not in talks.find("pottery class")); ok("and finds by day", "jazz" in talks.find(days=1) and "pottery" not in talks.find(days=1))
memory.log("Order flour for the bakery", "Ordered."); ok("the part kept apart comes only by name", "flour" not in talks.find("flour order") and "flour" not in talks.latest() and "flour" in talks.find("bakery flour"))
ok("an older one is taken up again", talks.go(a).startswith("My sister Lena") and talks.current() == a and "lands on Friday" in talks.earlier(a)); memory.log("And what should we cook", "Soup."); ok("and goes on there", len(talks.turns(a)) >= 3 and talks.chats()[0]["i"] == a)
ok("searching the list", [t["i"] for t in talks.chats(40, "jazz")] == [b])
n = types.SimpleNamespace(did=[], renew_all=lambda: n.did.append(1), news=None); p = phone.Phone.__new__(phone.Phone) if hasattr(phone, "Phone") else None
if p is None: c = next(c for c in vars(phone).values() if isinstance(c, type) and hasattr(c, "chats")); p = c.__new__(c)
p.nova, p.soon, out = n, 0, []; p.call = lambda name, **x: out.append(x["answer"])
def far(age=0, **m): p.chats("jarvis-talks", {"n": 7, "talks": m}, time.time() - age); return json.loads(out[-1]["reply"])
for i in range(45): talks.new(); memory.log(f"Question {i} " + "“ä\"\\ " * 30, "“Answer” \"" * 300)
l = far(do="list"); big = max(len(json.dumps(x, ensure_ascii=False)) for x in out); ok("the list fits the phone", l["n"] == 7 and len(l["list"]) > 5 and big < 4000, big)
o = far(do="open", i=a); ok("one chat opens on the phone, its end first", o["turns"][-1]["j"] == "Soup." and max(len(json.dumps(x, ensure_ascii=False)) for x in out) < 4000, o)
o = far(do="open", i=talks.current()); ok("a long one fits too", o["turns"] and len(json.dumps(out[-1], ensure_ascii=False)) < 4000)
n.did.clear(); far(do="go", i=a); ok("going on from the phone wakes a fresh mind", talks.current() == a and n.did == [1])
far(age=9999, do="drop", i=a); ok("a late tap deletes nothing", len(talks.turns(a)) >= 3)
old = next(t["i"] for t in talks.chats(0) if "pottery" in t["t"]); far(do="drop", i=old); ok("a deleted chat is gone everywhere", "pottery" not in open(talks.FILE, encoding="utf8").read() + open(memory.JOURNAL, encoding="utf8").read() and far(do="open", i=old).get("gone") == 1)
far(do="drop", i="x"); far(do="open"); far(); ok("odd requests do no harm", len(talks.rows()) > 40)
allow.is_paused = lambda: True; k = len(talks.rows()); memory.log("Something new", "Yes."); ok("another person's account sees and adds nothing", len(talks.rows()) == k and talks.serve({"do": "open", "i": a}) == {"list": [], "shut": 1} and "Lena" not in talks.find("Lena"))
ok("it belongs to one person", "talks.jsonl" in allow.OWN and "talk-now.json" in allow.OWN)
t0 = real(); [talks.fits("when does my sister land on Friday") for _ in range(5)]; print("    looking back takes", round((real() - t0) * 200, 1), "ms")
print("FAILED: " + ", ".join(BAD) if BAD else "all memory checks passed"); sys.exit(bool(BAD))
