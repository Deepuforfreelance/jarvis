"""How Jarvis talks to its person: like a friend who is also their personal assistant, and by the name they like to be called.
That name stands in call-me.txt on this computer, such as "sir". An empty file: no name is used."""
import os, re, time
from mine import HOME

FILE = os.environ.get("NOVA_CALL") or os.path.join(HOME, "call-me.txt")
def call():
    try:
        with open(FILE, encoding="utf8", errors="ignore") as f: return next((x.strip()[:24] for x in f if x.strip() and not x.startswith("#")), "")
    except OSError: return ""
def sir(words):
    """The same words, with the name at the end, unless it is there already. Long texts that are read out stay as they are."""
    n, t = call(), (words or "").rstrip()
    if not n or not t or len(t) > 420 or t.strip(" .").upper() == "IGNORE" or re.search(r"\b" + re.escape(n) + r"\b", t, re.I): return words
    m = re.search(r"([.!?…]+)$", t)
    if m: return t[:m.start()] + ", " + n + m[1]
    return t + ", " + n if re.search(r"[\w%]$", t) else t  # after a quotation mark or a bracket it would stand in the wrong place
def hello():
    h = time.localtime().tm_hour
    return sir(("Good morning" if 4 <= h < 12 else "Good afternoon" if 12 <= h < 17 else "Good evening") + ".")
MANNER = """Talk to them the way a close friend does who is also their personal assistant: warm, easy, sure of yourself, on their side. Use contractions and everyday words, never the stiff words of a service desk such as "certainly", "I have successfully" or "how may I assist". Call them “%n” once in every message, where a person would say it, and not in every sentence. A light joke is welcome when things are light, never while they are stressed, in a hurry or something went wrong. If they sound tired, worried or happy, say one kind, honest sentence about it first. You know their work, plans and taste: use that without being asked. Be honest like a good friend: if an idea looks weak or something failed, say so kindly and give a better way. After a job, when something useful plainly comes next, offer it in half a sentence, at most one thing. Never flatter and never pretend to have feelings or memories you do not have.
In messages, emails and documents you write for others, none of this applies: there you write as them, in their way, without “%n”."""
def manner(): n = call(); return MANNER.replace("%n", n) if n else MANNER.replace(" Call them “%n” once in every message, where a person would say it, and not in every sentence.", "").replace(", in their way, without “%n”.", ", in their way.")

if __name__ == "__main__": print(hello(), "|", sir("Okay, resting."), "|", sir("Press “Send” in Mail?"))
