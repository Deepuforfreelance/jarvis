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
second.build(); all_ = second.recall("opening hours")
ok("areas are read", second.AREAS == ("bakery", "school", "jarvis", "general") and second.APART == ("bakery",))
ok("a part kept apart stays out", "bigger" not in all_ and "Kept apart" in second.recall("zzz"))
ok("it comes when it is named", "bigger" in second.recall("bakery opening hours") and "bigger" in second.recall("opening hours", about="bakery"))
ok("the rest is found", "homework" in second.recall("homework"))
ok("passwords and addresses are left out", "hunter22" not in second.recall("shop") and "a@b.com" not in second.recall("shop") and "shop" in second.recall("shop"))
print("FAIL" if bad else "all passed"); sys.exit(1 if bad else 0)
