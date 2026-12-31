"""The phone numbers of people the person writes to on WhatsApp, as they told them. Kept only on this computer, in ~/.claude/nova-voice/people.json."""
import difflib, json, os, re
FILE = os.environ.get("NOVA_PEOPLE") or os.path.expanduser("~/.claude/nova-voice/people.json")
def all_():
    try:
        with open(FILE, encoding="utf8") as f: return json.load(f)
    except (OSError, ValueError): return {}
def number(text, country="91"):
    """As WhatsApp wants it: country and number, only digits. A plain Indian number gets its country."""
    d = re.sub(r"\D", "", text)
    if text.strip().startswith("+") or len(d) > 10 and not d.startswith("0"): return d if 8 <= len(d) <= 15 else ""
    d = d.lstrip("0"); return country + d if len(d) == 10 else ""
def keep(name, text):
    n = number(text); name = " ".join(name.split())[:60]
    if not n or not name: return ""
    p = all_(); p = {k: v for k, v in p.items() if k.lower() != name.lower()}; p[name] = n
    with open(FILE + ".new", "w", encoding="utf8") as f: json.dump(p, f, ensure_ascii=False, indent=1)
    os.replace(FILE + ".new", FILE); return n
def find(name):
    """Everybody this can mean: [(name, number)]."""
    p, want = all_(), " ".join(name.lower().split())
    same = [(k, v) for k, v in p.items() if k.lower() == want]
    if same: return same
    part = [(k, v) for k, v in p.items() if want in k.lower().split()]
    return part or [(k, v) for k, v in p.items() if any(difflib.SequenceMatcher(None, want, t).ratio() >= 0.8 for t in (k.lower(), *k.lower().split()))]
