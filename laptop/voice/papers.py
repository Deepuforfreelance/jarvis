"""The papers the person wrote for their work (plans, playbooks, notes), for the second brain. Only folders they put into my-places.txt are read, on this computer.
Papers about money owed, identity, banks, passwords and health are never read, and a part that speaks of such things is left out of any other."""
import html, os, re, zipfile
from mine import HOME

PLACES = os.environ.get("NOVA_PLACES") or os.path.join(HOME, "my-places.txt")
START = """# Folders with your own papers that Jarvis may know (.md, .txt, .docx, .xlsx, .pptx, .csv, .html). One folder on each line, such as:
# C:\\Users\\You\\Documents\\My work
# A line that begins with "not" leaves a folder or a word in a name out, such as:   not old drafts
"""
OUT = re.compile(r"(?i)^(?:node_modules|\..+|venv|env|dist.*|build|out|output|.+-output|data|data-.+|vendor|private|secrets?|backups?|te?mp|tests?|__pycache__|public|keys?|finance|bank.*|identity|id proofs?|family|site-packages)$")
NEVER = re.compile(r"(?i)aadh?aa?r|\bpan\b|passport|bank|statement|pay.?slip|salary|secret|password|token|credential|postgres|cibil|debts?|loan|diary|medical|prescription|whatsapp chat|reference number|requirements|robots|licen[cs]e|third.?party|changelog|contributing|code_of_conduct|\bofl\b")
def places():
    if not os.path.exists(PLACES):
        with open(PLACES, "w", encoding="utf8") as f: f.write(START)
    with open(PLACES, encoding="utf8", errors="ignore") as f: rows = [x.strip() for x in f if x.strip() and not x.startswith("#")]
    return [x for x in rows if os.path.isdir(x)], [x[4:].strip().lower() for x in rows if x.lower().startswith("not ")]
def find(most=3000):
    """(path, stamp) of every paper."""
    roots, no = places(); got = {}
    for r in roots:
        for d, ds, fs in os.walk(r):
            ds[:] = [x for x in ds if not OUT.match(x) and not NEVER.search(x) and not any(n in x.lower() for n in no)]
            for f in fs:
                if not re.search(r"(?i)\.(?:md|txt|docx|xlsx|pptx|csv|html?)$", f) or NEVER.search(f) or any(n in f.lower() for n in no): continue
                p = os.path.normpath(os.path.join(d, f))
                try: s = os.stat(p)
                except OSError: continue
                if 60 < s.st_size < 2_000_000 and len(got) < most: got[p] = f"{s.st_size}-{int(s.st_mtime)}"
    return got
def text(path):
    if path.lower().endswith(".docx"):
        with zipfile.ZipFile(path) as z:
            if z.getinfo("word/document.xml").file_size > 20_000_000: return ""
            x = z.read("word/document.xml").decode("utf8", "ignore")
        return html.unescape(re.sub(r"<[^>]+>", "", re.sub(r"</w:p>", "\n\n", x)))
    if path.lower().endswith((".xlsx", ".pptx")):
        with zipfile.ZipFile(path) as z:
            names = sorted((x for x in z.namelist() if re.fullmatch(r"ppt/slides/slide\d+\.xml|xl/worksheets/sheet\d+\.xml|xl/sharedStrings\.xml", x)), key=lambda x: (len(x), x)); parts_ = {x: z.read(x).decode("utf8", "ignore") for x in names if z.getinfo(x).file_size < 8_000_000}
        bare = lambda x: html.unescape(re.sub(r"<[^>]+>", "", x)).strip()
        if path.lower().endswith(".pptx"): return "\n\n".join(f"# Slide {i + 1}\n\n" + "\n".join(filter(None, (bare(q) for q in re.findall(r"<a:p[ >].*?</a:p>", x, re.S)))) for i, x in enumerate(parts_.values()))
        said, out = [bare(x) for x in re.findall(r"<si>(.*?)</si>", parts_.pop("xl/sharedStrings.xml", ""), re.S)], []
        for x in parts_.values():  # row by row, as it stands in the table
            for row in re.findall(r"<row[ >].*?</row>", x, re.S)[:3000]:
                cells = [(said[int(v)] if 's' in kind and v.isdigit() and int(v) < len(said) else bare(v)) for kind, v in ((re.search(r'\bt="(\w+)"', a) and re.search(r'\bt="(\w+)"', a)[1] or "", (re.search(r"<(?:v|t)[^>]*>(.*?)</(?:v|t)>", c, re.S) or ["", ""])[1]) for a, c in re.findall(r"<c([^>]*)>(.*?)</c>", row, re.S))]
                if any(cells): out.append(" | ".join(x for x in cells if x))
        return "\n".join(out)
    with open(path, encoding="utf8", errors="ignore") as f: got = f.read()
    return html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"(?is)<(script|style|svg)\b.*?</\1>", " ", re.sub(r"(?i)</(?:p|h\d|li|tr|div)>", "\n\n", got)))) if path.lower().endswith((".html", ".htm")) else got
def parts(t, size=1100):
    """The paper in pieces, each under its heading."""
    head, now, out = "", "", []
    def put():
        nonlocal now
        if len(now.strip()) > 40: out.append((head, now.strip()))
        now = ""
    t = re.sub(r"```.*?```", " ", t, flags=re.S)  # code is no knowledge about the person
    for p in re.split(r"\n\s*\n", t):
        m = re.match(r"\s*#{1,6}\s+(.+)", p)
        if m: put(); head = m[1].strip()[:120]; p = p[m.end():]
        for i in range(0, len(p), size):
            if len(now) + len(p[i:i + size]) > size: put()
            now += p[i:i + size] + "\n"
    put(); return out
