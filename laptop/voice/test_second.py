"""Checks the second brain with made-up chats, in a folder of its own: run it with Jarvis's Python."""
import json, os, sys, tempfile
d = tempfile.mkdtemp(prefix="jarvis-second-"); os.environ.update(NOVA_SECOND=os.path.join(d, "second.db"), NOVA_CHATS=os.path.join(d, "chats"), NOVA_WORDS=os.path.join(d, "my-words.txt"))
import mine; mine.HOME = d
with open(os.path.join(d, "areas.json"), "w", encoding="utf8") as f: json.dump({"bakery": {"folder": "bakery-site", "words": "bakery|sourdough", "apart": True}, "school": {"words": "homework"}}, f)
os.makedirs(os.path.join(d, "chats", "one"))
def say(i, cwd, text, answer): return [{"type": "user", "uuid": f"u{i}", "timestamp": f"2026-12-0{i}T10:00:00Z", "cwd": cwd, "origin": {"kind": "human"}, "message": {"role": "user", "content": text}}, {"type": "assistant", "message": {"role": "assistant", "content": [{"type": "text", "text": answer}]}}]
rows = say(1, "C:/bakery-site", "Make the opening hours bigger on the page", "The opening hours are bigger.") + say(2, "C:/x", "Plan my homework hours for the week", "Planned.") + say(3, "C:/x", "my password: hunter22 and mail a@b.com about opening a shop", "Noted.")
with open(os.path.join(d, "chats", "one", "a.jsonl"), "w", encoding="utf8") as f: f.write("\n".join(json.dumps(r) for r in rows))
import second
bad = 0
def ok(name, is_ok):
    global bad; bad += not is_ok; print("ok  " if is_ok else "FAIL", name)
os.makedirs(os.path.join(d, "papers", "bank")); paper = lambda n, t: open(os.path.join(d, "papers", n), "w", encoding="utf8").write(t)
paper("plan.md", "# Market plan\n\n## Stall\n\nThe Saturday market stall opens at eight and sells lemonade to walkers from the park.\n\n## Money\n\nThe loan for the lemonade stall is paid back in May, a little every month.\n"); paper("dough.md", "# Bakery\n\nThe sourdough starter of the bakery is fed every evening with warm water and rye flour.\n"); paper("bank/a.md", "The lemonade bank account is at the corner of the street, next to the post office.\n"); paper("passwords.txt", "The lemonade shop door opens with the blue card that lies in the first drawer.\n")
with open(os.path.join(d, "my-places.txt"), "w", encoding="utf8") as f: f.write(os.path.join(d, "papers") + "\n")
second.build(); all_ = second.recall("opening hours")
ok("areas are read", second.AREAS == ("bakery", "school", "jarvis", "general") and second.APART == ("bakery",))
ok("a part kept apart stays out", "bigger" not in all_ and "Kept apart" in second.recall("zzz"))
ok("it comes when it is named", "bigger" in second.recall("bakery opening hours") and "bigger" in second.recall("opening hours", about="bakery"))
got = second.recall("lemonade"); num = got.split("number ")[-1][:6]
ok("the person's papers are found, without money, banks and passwords", "Saturday market" in got and "loan" not in got and "corner" not in got and "drawer" not in got)
ok("a whole paper can be read, and the part kept apart only by name", "Saturday market" in second.read_chat(num) and "sourdough" not in second.recall("starter rye") and "starter" in second.recall("bakery starter rye"))
import friend; friend.FILE = os.path.join(d, "call-me.txt"); none = friend.sir("Done.")
with open(friend.FILE, "w", encoding="utf8") as f: f.write("# a name\nboss\n")
ok("it uses the name the person likes, once, or none", (none, friend.sir("Done."), friend.sir("Yes, boss."), friend.sir("Send it?")) == ("Done.", "Done, boss.", "Yes, boss.", "Send it, boss?") and "boss" in friend.manner())
ok("the rest is found", "homework" in second.recall("homework"))
ok("passwords and addresses are left out", "hunter22" not in second.recall("shop") and "a@b.com" not in second.recall("shop") and "shop" in second.recall("shop"))
with open(os.path.join(d, "chats", "one", "b.jsonl"), "w", encoding="utf8") as f: f.write("\n".join(json.dumps(r, separators=(',', ':')) for r in say(4, "C:/x", "Paint the school wall blue", "The wall is planned.")))
second.build(); free, named = second.chats(), second.chats(about="bakery")
num = next((l.split(":")[0] for l in free.splitlines() if "wall" in l), "")
ok("chats are listed and one is read", bool(num) and "wall is planned" in second.read_chat(num) and "no chat" in second.read_chat("czzzzz"))
ok("in a mixed chat the part kept apart is left out", all("opening hours bigger" not in second.read_chat(l.split(":")[0]) for l in (free + "\n" + named).splitlines()))
import memory, talks
memory.FACTS, memory.JOURNAL = os.path.join(d, "facts.txt"), os.path.join(d, "journal.jsonl"); talks.FILE, talks.NOW, talks.JOURNAL = (os.path.join(d, n) for n in ("talks.jsonl", "talk-now.json", "journal.jsonl"))
memory.save("They like tea in the morning"); memory.save("The password is hunter22"); had = memory.facts(); memory.forget("tea")
ok("facts are kept and forgotten, secrets never kept", had == ["They like tea in the morning"] and memory.facts() == [])
memory.log("Order bakery flour", "Ordered."); memory.log("Open the planner", "It is open.")
ok("its own tasks are found, and the part kept apart only by name", "planner" in talks.find("") and "flour" not in talks.find("") and "flour" in talks.find("bakery"))
print("FAIL" if bad else "all passed"); sys.exit(1 if bad else 0)
