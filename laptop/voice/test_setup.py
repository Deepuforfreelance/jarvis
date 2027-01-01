"""The setup page and whose data Jarvis may read, tried as a brand-new person in an empty place. Nothing of yours is touched and no account is used.
   python laptop/voice/test_setup.py"""
import http.client, json, os, sqlite3, sys, tempfile, time, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); T = tempfile.mkdtemp(prefix="jarvis-setup-"); CHATS = os.path.join(T, "projects"); WHO = os.path.join(T, "who.json"); BAD = []
os.environ.update(NOVA_HOME=os.path.join(T, "home"), NOVA_CHATS=CHATS, NOVA_CLAUDE=os.path.join(T, "claude.cmd")); [os.environ.pop(x, None) for x in ("NOVA_SECOND", "NOVA_WORDS", "NOVA_PLACES", "NOVA_CALL")]
os.makedirs(os.environ["NOVA_HOME"]); os.makedirs(os.path.join(CHATS, "one")); sys.path.insert(0, HERE)
with open(os.environ["NOVA_CLAUDE"], "w") as f: f.write(f'@type "{WHO}"\n')
def signed(email):
    with open(WHO, "w") as f: json.dump({"loggedIn": bool(email), "email": email, "subscriptionType": "pro"}, f)
def ok(name, is_ok, got=""): print("ok  " if is_ok else "FAIL", name, "" if is_ok else got); BAD.append(name) if not is_ok else None
def chat(name, words, at):
    with open(os.path.join(CHATS, "one", name + ".jsonl"), "w", encoding="utf8") as f:
        for i, w in enumerate(words): f.write(json.dumps({"type": "user", "uuid": f"{name}{i}", "timestamp": at, "cwd": "C:\\work", "origin": {"kind": "human"}, "message": {"role": "user", "content": w}}) + "\n" + json.dumps({"type": "assistant", "message": {"content": [{"type": "text", "text": "Done, the oven is booked."}]}}) + "\n")
signed(""); chat("first", ["Please plan the sourdough course for Maya", "My password is: hunter2hunter2 and my number is +44 7700 900123"], "2026-01-02T10:00:00.000Z")
import allow, friend, memory, papers, second, setup

class App:
    """Stands in for Jarvis."""
    choices, level_of_asking, has_mic, state, did = {"wake": True}, "important", True, "need", []
    def renew_all(self): self.did.append("renew")
    def start_again(self): self.did.append("again")
    def use_voice(self, v): self.choices["voice"] = v
    def set_level(self, v, *a): self.level_of_asking = v
    def wait_for_name(self, on): self.choices["wake"] = on
    def keep_choices(self): pass
    def order(self, m): self.did.append(m)
    def mic(self, on): pass
    def log(self, words): print("    ", words)
app = App(); S = setup.Setup(app, [("a", "Ava, warm"), ("b", "Emma, bright")], {"all": ("Everything", "x"), "important": ("Important", "y"), "full": ("Full", "z")}); S.start(); port = S.web.server_address[1]
def call(what="state", v=None, key=None, method="POST", path="do", **head):
    c = http.client.HTTPConnection("127.0.0.1", port, timeout=30); c.request(method, f"/{key or S.key}/{path}", json.dumps({"do": what, "v": v}) if method == "POST" else None, {"Content-Type": "application/json", **{k.replace("_", "-"): x for k, x in head.items()}}); r = c.getresponse(); b = r.read(); c.close()
    return r.status, (json.loads(b) if r.status == 200 and method == "POST" else b), r
def do(*a): return call(*a)[1]
def wait():
    for _ in range(300):
        s = do("state")
        if not s["busy"]: return s
        time.sleep(0.1)
def words(): return second.recall("sourdough course")

s = do("state"); ok("a new person starts empty", not s["way"] and not second.way() and not s["account"]["in"] and not s["done"] and not s["chats"] and not any(s["known"][x] for x in ("chats", "said", "papers", "facts")), s)
ok("the chats here are only counted", s["here"] == 1, s["here"]); second.build(); ok("nothing is read before a yes", "sourdough" not in words(), words()); ok("nor live chats looked into", not allow.may_read_chats())
ok("a wrong key opens nothing", call(key="x" * 32)[0] == 404 and call(key="x" * 32, method="GET", path="")[0] == 404); ok("another website cannot ask", call(Origin="https://example.com")[0] == 404); ok("nor under another name", call(Host="example.com")[0] == 404); ok("nor with a plain form", call(Content_Type="text/plain")[0] == 404)
code, page, r = call(method="GET", path=""); ok("the page opens, and loads nothing from outside", code == 200 and b"http://" not in page and b"https://" not in page and "default-src 'none'" in r.getheader("Content-Security-Policy"))
signed("maya@example.com"); s = do("look"); ok("the sign-in is noticed", s["account"]["in"] and not s["asks"], s["account"])
with open(allow.WHO, encoding="utf8") as f: ok("the address is not kept", "maya" not in f.read())
s = do("name", "  Maya \n "); ok("the name", s["name"] == "Maya" and friend.sir("Hello.") == "Hello, Maya.", s["name"]); ok("the voice, only one that exists", do("voice", "b")["voice"] == "b" and do("voice", "evil")["voice"] == "b"); ok("how much it asks", do("level", "all")["level"] == "all" and do("level", "zzz")["level"] == "all")
do("chats", True); do("read"); s = wait(); ok("after a yes the chats are read", s["known"]["said"] == 2 and "sourdough" in words(), (s["known"], words())); ok("without secrets", "hunter2" not in second.recall("password number") and "7700" not in second.recall("password number"), second.recall("password number"))
mine = os.path.join(T, "notes"); os.makedirs(mine)
with open(os.path.join(mine, "plan.md"), "w") as f: f.write("# Bakery plan\n\n" + "The bakery opens on Monday with rye bread and a long table for guests.\n" * 2)
with zipfile.ZipFile(os.path.join(mine, "prices.xlsx"), "w") as z: z.writestr("xl/sharedStrings.xml", "<sst><si><t>Rye loaf price list</t></si><si><t>Baguette with seeds</t></si></sst>"); z.writestr("xl/worksheets/sheet1.xml", '<sheetData><row r="1"><c r="A1" t="s"><v>0</v></c><c r="B1"><v>240</v></c></row><row r="2"><c r="A2" t="s"><v>1</v></c><c r="B2"><v>90</v></c></row></sheetData>')
with zipfile.ZipFile(os.path.join(mine, "talk.pptx"), "w") as z: z.writestr("ppt/slides/slide1.xml", "<p><a:p><a:r><a:t>Why slow fermentation makes better bread for everybody</a:t></a:r></a:p></p>")
with open(os.path.join(mine, "page.html"), "w") as f: f.write("<html><style>x{}</style><h1>Oven guide</h1><p>Heat the stone oven for two hours before the first loaf goes in.</p></html>")
with open(os.path.join(mine, "bank statement.csv"), "w") as f: f.write("date,amount\n" * 20)
setup.pick = lambda: mine; do("add"); s = wait(); ok("a folder is added", s["folders"] == [mine], s["folders"]); do("read"); s = wait(); ok("four papers are read, the bank one is not", s["known"]["papers"] == 4, s["known"])
for q, w in (("rye loaf price", "240"), ("slow fermentation", "fermentation"), ("heat stone oven", "two hours")): ok("found: " + q, w in second.recall(q), second.recall(q))
setup.pick = lambda: os.path.expanduser("~"); do("add"); ok("not the whole user folder", wait()["folders"] == [mine])
memory.save("Likes rye bread best"); do("done"); ok("the setup is done", allow.is_done())
signed("noah@example.com"); s = do("look"); ok("another account: everything stops and asks", s["asks"] and allow.is_paused() and "sourdough" not in words() and "closed" in memory.save("Hates rye bread"), words())
do("same"); ok("the same person goes on as before", not allow.is_paused() and "sourdough" in words())
signed("olga@example.com"); do("look"); do("other"); s = do("state"); ok("another person starts empty", app.did[-1] == "again" and not s["done"] and not s["chats"] and not s["name"] and not s["folders"] and not any(s["known"][x] for x in ("said", "papers", "facts")), s)
time.sleep(0.1); do("chats", True); do("read"); s = wait(); ok("and never gets the first one's old chats", not s["known"]["said"] and "sourdough" not in words(), s["known"])
chat("second", ["Teach me to repair my old bicycle brakes"], time.strftime("%Y-%m-%dT%H:%M:59.000Z", time.gmtime())); do("read"); wait(); ok("only the new ones", "bicycle" in second.recall("bicycle brakes"))
signed("maya@example.com"); do("look"); do("other"); s = do("state"); ok("the first person comes back to everything", s["name"] == "Maya" and s["known"]["said"] == 2 and s["folders"] == [mine] and memory.facts() == ["Likes rye bread best"] and "bicycle" not in second.recall("bicycle brakes"), s)
do("chats", False); s = wait(); ok("chats switched off are forgotten, papers stay", not s["known"]["said"] and s["known"]["papers"] == 4, s["known"])
do("forget"); s = wait(); second.build(); ok("forget everything", not any(count for k, count in setup.count().items() if k != "skills") and not s["folders"] and os.path.exists(os.path.join(mine, "plan.md")), (s["note"], s["folders"], setup.count()))
S.close(); print("All passed." if not BAD else f"{len(BAD)} failed: {BAD}"); sys.exit(bool(BAD))
