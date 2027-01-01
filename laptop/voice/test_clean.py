"""Looks whether anything private has slipped into the files that are shared, and into the whole history of them.
   python laptop/voice/test_clean.py           all that git keeps, and what would be added next
It prints where something was found, never what it was. Names only you know go into .git/info/private-words, one on each line: that file is never shared."""
import os, re, subprocess, sys
TOP = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
def git(*a): return subprocess.run(["git", "-C", TOP, *a], capture_output=True).stdout.decode("utf8", "ignore")
OWNER = {"deepuanurag3120@gmail.com"}  # who built it, named on purpose
RULES = {"a key": r"\b(?:sk-[A-Za-z0-9_-]{20,}|sb_secret_\w{10,}|gh[pousr]_\w{30,}|github_pat_\w{30,}|AKIA[0-9A-Z]{16}|AIza[\w-]{35}|xox[abpr]-[\w-]{10,}|eyJ[\w-]{15,}\.eyJ[\w-]{15,})|-----BEGIN [A-Z ]*PRIVATE KEY", "a user folder": r"(?i)\b[a-z]:[\\/]+users[\\/]+(?!(?:you|name|public|default|someone|maya|me|x|test|sam|ana)\b)[a-z0-9._-]{2,}[\\/]", "a phone number": r"(?<![\w.+-])\+\d{1,3}[ -]?\d{4,5}[ -]?\d{5,6}(?![\w.])", "a database address": r"\b[a-z]{20}\.supabase\.co"}
MAIL = re.compile(r"\b[\w.+-]+@(?!example\.|test\.|\w\.)[\w-]+\.(?:com|in|org|net|io|dev|app|me)\b", re.I); MADE_UP = re.compile(r"7700 ?900|98765 ?43210|99999|00000|12345")
FILES = re.compile(r"(?:^|/)(?:my-(?:way|words|places)\.txt|my-chats/|call-me\.txt|facts[^/]*\.txt|journal[^/]*\.jsonl|setup\.json|account\.json|other-people/|phone\.json|camera\.dat|jarvis-log|private/|[^/]*\.db$|\.env)")
try:
    with open(os.path.join(TOP, ".git", "info", "private-words"), encoding="utf8") as f: words = [x.strip() for x in f if x.strip()]
except OSError: words = []
if words: RULES["a private word"] = "(?i)" + "|".join(map(re.escape, words))
bad = set()
def look(where, line):
    if "RULES = {" in line: return
    for name, rule in RULES.items():
        m = re.search(rule, line)
        if m and not (name == "a phone number" and MADE_UP.search(m[0])): bad.add((where, name))
    if any(m.lower() not in OWNER and not m.lower().startswith(("noreply@", "git@")) for m in MAIL.findall(line)): bad.add((where, "an email address"))
now = [x for x in git("ls-files", "-co", "--exclude-standard").splitlines() if os.path.isfile(os.path.join(TOP, x))]
for p in now:
    if FILES.search(p): bad.add((p, "a file with personal data"))
    with open(os.path.join(TOP, p), "rb") as f: b = f.read()
    if b"\0" in b[:4000]: continue
    for i, line in enumerate(b.decode("utf8", "ignore").splitlines(), 1): look(f"{p}:{i}", line)
where, count = "", 0
for line in git("log", "--all", "-p", "--no-color", "--format=commit %h").splitlines():
    if line.startswith("commit "): at = line[7:]; count += 1
    elif line.startswith("+++ b/"): where = line[6:]; FILES.search(where) and bad.add((f"{at} {where}", "a file with personal data"))
    elif line.startswith("+"): look(f"{at} {where}", line)
for place, what in sorted(bad): print("FOUND", what, "in", place)
print(f"{len(now)} files and {count} saved versions looked through. " + (f"{len(bad)} places to clean." if bad else "Nothing private in them.")); sys.exit(bool(bad))
