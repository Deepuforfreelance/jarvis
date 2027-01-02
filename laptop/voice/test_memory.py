"""The Memory page of the phone, tried in an empty place. Nothing of yours is touched.
   python laptop/voice/test_memory.py"""
import json, os, sys, tempfile, time, types
HERE = os.path.dirname(os.path.abspath(__file__)); T = tempfile.mkdtemp(prefix="jarvis-memory-"); BAD = []
os.environ.update(NOVA_HOME=T, NOVA_CHATS=os.path.join(T, "none"), NOVA_CALL=os.path.join(T, "call-me.txt")); [os.environ.pop(x, None) for x in ("NOVA_SECOND", "NOVA_PORT")]; sys.path.insert(0, HERE)
import allow, friend, memory, phone, second
allow.is_paused = lambda: False
def ok(name, is_ok, got=""): print("ok  " if is_ok else "FAIL", name, "" if is_ok else got); BAD.append(name) if not is_ok else None
assert all(p.startswith(T) for p in (memory.FACTS, second.WAY, friend.FILE)), "not in the empty place"
S = lambda **m: memory.serve(m); F = lambda r: [x for k, x in r["rows"] if k == "f"]; W = lambda r: [x for k, x in r["rows"] if k == "w"]
ok("empty at first", F(S(do="list")) == [] and S(do="list")["name"] == "")
r = S(do="add", k="f", x="My sister Lena likes lilies"); S(do="add", k="f", x="I drink tea, no sugar"); S(do="add", k="f", x="The studio opens at nine")
ok("a new fact is kept, and the brain gets it", F(r) == ["My sister Lena likes lilies"] and "My sister Lena likes lilies" in memory.facts())
r = S(do="set", k="f", old="I drink tea, no sugar", x="I drink coffee, \n no sugar"); ok("a change stays in its place", F(r)[1] == "I drink coffee, no sugar" and len(F(r)) == 3, r)
r = S(do="set", k="f", old="I drink tea, no sugar", x="I drink coffee, no sugar"); ok("the same change twice does no harm", "why" not in r and len(F(r)) == 3, r)
r = S(do="set", k="f", old="Not there", x="Something else"); ok("a line that changed meanwhile is not written over", "meanwhile" in r["why"] and len(F(r)) == 3)
r = S(do="add", k="f", x="the studio OPENS at nine"); ok("nothing stands twice", len(F(r)) == 3)
r = S(do="drop", k="f", old="The studio opens at nine"); ok("deleting takes only that one", F(r) == ["My sister Lena likes lilies", "I drink coffee, no sugar"] and "why" not in S(do="drop", k="f", old="The studio opens at nine"))
with open(second.WAY, encoding="utf8") as f: head = f.readline()
n = len(W(S(do="list"))); r = S(do="add", k="w", x="Short answers, please"); ok("how they like things is kept apart", W(r)[-1] == "Short answers, please" and len(W(r)) == n + 1 and "Short answers" in second.way() and "Short answers, please" not in memory.facts())
with open(second.WAY, encoding="utf8") as f: ok("the explanation in the file stays", f.readline() == head and head.startswith("#"))
before = memory.rows(); ok("private things are refused, with the reason", all("private" in S(do="add", k="f", x=x).get("why", "") for x in ("My password is hunter22hunter22", "My loan is large")) and memory.rows() == before, memory.rows())
ok("nothing empty is kept", "why" in S(do="add", k="f", x="  ") and "why" in S(do="set", k="f", old="I drink coffee, no sugar", x="") and memory.rows() == before); r = S(do="add", k="f", x="# not a remark"); ok("a remark sign cannot hide a line", "not a remark" in F(r), r)
r = S(do="name", x="Captain"); ok("the name is changed", r["name"] == friend.call() == "Captain" and "“Captain”" in friend.manner()); ok("and can be none", S(do="name", x="")["name"] == "")
for i in range(260): r = S(do="add", k="f", x=f"Fact “number” {i}: " + "ä\"\\ " * 40)
ok("it says when it is full, and loses nothing", "full" in r["why"] and len(memory.facts()) == 200 and "My sister Lena likes lilies" in memory.facts())
out, got, at, big = [], [], 0, 0; p = phone.Phone.__new__(phone.Phone); renewed = []; p.nova = types.SimpleNamespace(renew_all=lambda: renewed.append(1), news=None); p.call = lambda name, **x: out.append(x["answer"])
def far(age=0, **m): p.memory("jarvis-mem", {"n": 7, "mem": m}, time.time() - age); return json.loads(out[-1]["reply"])
while at is not None: r = far(do="list", **({"from": at} if at else {})); got += r["rows"]; at = r.get("next"); big = max(big, len(json.dumps(out[-1], ensure_ascii=False)))
ok("a long memory comes in parts that fit", got == memory.rows() and big < 4000 and r["n"] == 7, (big, len(got))); ok("only looking changes nothing", not renewed)
far(do="drop", k="f", old=got[0][1]); ok("a change gives Jarvis a fresh mind at once", renewed == [1] and len(memory.facts()) == 199)
r = far(age=9999, do="drop", k="f", old=got[1][1]); ok("a late tap changes nothing, and is told", "why" in r and len(memory.facts()) == 199 and renewed == [1])
k = memory.rows(); far(do="set"); far(do="add", k="x", x="abc"); far(do="drop", k="f", old=5); far(); far(do="list", **{"from": -3}); ok("odd requests do no harm", memory.rows() == k)
allow.is_paused = lambda: True; r = S(do="add", k="f", x="From another person"); ok("another person's account sees and changes nothing", r == {"rows": [], "shut": 1} and memory.rows() == k)
print("FAILED: " + ", ".join(BAD) if BAD else "all memory page checks passed"); sys.exit(bool(BAD))
