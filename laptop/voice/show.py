"""Jarvis's drawings: what it explains, it can also show. Six kinds: steps, bars, share, line, compare and map.
The brain writes one drawing at the end of its answer, as <show>{…}</show>. Here it is taken out, checked and drawn; what does not fit is left out, never guessed."""
import json, math, re

KINDS = {"steps": (2, 6), "bars": (2, 6), "share": (2, 5), "line": (3, 12), "compare": (2, 5), "map": (3, 6)}  # the fewest and the most things each can hold
RULES = """This person understands by looking, not by reading. So whenever you explain how something works, compare things, tell numbers, a plan, an order of events or how things belong together, end your last message with one drawing. It appears on their screen while you speak, and is never read out:
<show>{"kind":"steps","title":"How a fridge cools","items":[["Press","The gas is squeezed and gets hot"],["Cool","It gives its heat to the room"],["Spread","It opens up and turns cold"]]}</show>
Choose the kind by what they should see:
steps: what happens one after the other, a process, a plan, a day; 2 to 6 of ["short name","what happens, at most 8 words"]
bars: which is more; 2 to 6 of ["name",number], with "unit":"₹" or "%" or "km"
share: parts of one whole; 2 to 5 of ["name",number]
line: how a number changes over time; 3 to 12 of ["Mon",number], with "unit"
compare: two things side by side; "heads":["A","B"] and 2 to 5 of ["Price","₹40,000","₹52,000"], each at most 3 words
map: one idea and its parts; the title is the idea, and 3 to 6 of ["part","two or three words"]
For bars, line and compare you can add "mark": the name of the one thing to look at, such as the cheapest or your advice; it is lit, and the rest stays quiet.
Names are at most 3 words. Numbers only from what you found or surely know, as plain numbers; if you have none, use a kind without numbers. Say the main point aloud as always, so that it also works without the drawing, and do not say "as you can see". No drawing for small things, such as opening a program, a yes or no, the time, or when a job is simply done. If they ask to see, draw, picture or visualise something, always draw."""
SHOW = re.compile(r"```(?:json)?\s*(?=<show>)|<show>(.*?)(?:</show>\s*(?:```)?|$)", re.S | re.I)

def text(x, most): x = " ".join(str(x if x is not None else "").replace("*", "").split()); return x if len(x) <= most else (x[:most].rsplit(" ", 1)[0] if " " in x[most // 2:most] else x[:most - 1]).rstrip(" ,;:") + "…"
def number(x):
    if isinstance(x, str): x = re.sub(r"[^\d.\-]", "", x)
    try: v = float(x)
    except (TypeError, ValueError): return
    return v if math.isfinite(v) and abs(v) < 1e15 and not isinstance(x, bool) else None
def check(d):
    """The drawing as it will be drawn: kind, title, unit, heads, items, and which one is lit (-1: none is named). None: it cannot be drawn."""
    if not isinstance(d, dict) or d.get("kind") not in KINDS or not isinstance(d.get("items"), list): return
    kind = d["kind"]; few, most = KINDS[kind]; rows = [x for x in d["items"] if isinstance(x, (list, tuple)) and len(x) > 1 and text(x[0], 9)]; items, heads = [], ()
    if len(rows) > most and kind in ("bars", "share", "line"): return  # leaving some out would make the picture untrue
    for x in rows[:most]:
        if kind in ("bars", "share", "line"):
            v = number(x[1])
            if v is None or v < 0 and kind != "line": return
            items.append((text(x[0], 8 if kind == "line" else 26), v))
        elif kind == "compare":
            if len(x) < 3: return
            items.append((text(x[0], 16), text(x[1], 20), text(x[2], 20)))
        else: items.append((text(x[0], 18 if kind == "map" else 34), text(x[1], 30 if kind == "map" else 70)))
    if len(items) < few or kind in ("bars", "share") and not sum(v for _, v in items): return
    if kind == "compare":
        h = d.get("heads"); heads = tuple(text(x, 18) for x in h[-2:]) if isinstance(h, list) and len(h) > 1 else ()
        if not heads: return
    want = text(d.get("mark"), 99).lower(); names = [x.lower() for x in heads] if heads else [x[0].lower() for x in items]
    mark = next((i for i, x in enumerate(names) if want and (x == want or x.rstrip("…") in want or want in x)), -1)
    return kind, text(d.get("title"), 40), text(d.get("unit"), 6), heads, tuple(items), mark
def take(words):
    """What is said, without the drawing, and the drawing or None."""
    found = []
    def out(m): found.append(m[1]) if m[1] else None; return " "
    said = SHOW.sub(out, words or ""); pic = None
    for x in found:
        try: pic = pic or check(json.loads(x.strip()))
        except ValueError: pass
    return (re.sub(r"[ \t]{2,}", " ", said).strip() if found else words), pic

def count(v, unit="", like=None):
    """A number as people write it; in rupees with lakhs."""
    n = 0 if like is None and v == int(v) or like is not None and like == int(like) else 1 if abs(v if like is None else like) >= 10 else 2
    s = f"{abs(v):.{n}f}"; whole, _, rest = s.partition(".")
    if unit in ("₹", "Rs", "Rs.", "INR") and len(whole) > 3: a, b = whole[:-3], whole[-3:]; whole = re.sub(r"(?<=\d)(?=(\d\d)+$)", ",", a) + "," + b
    else: whole = f"{int(whole):,}"
    s = ("−" if v < 0 and float(s) else "") + whole + ("." + rest if rest.strip("0") and n else "")
    return s if not unit else unit + s if unit in ("₹", "$", "€", "£", "Rs", "Rs.") else s + unit if unit == "%" else s + " " + unit
def ease(p): p = max(0, min(1, p)); return 1 - (1 - p) ** 3
def part(p, i, n, each=0.45): return ease((p - (1 - each) * i / max(1, n - 1)) / each) if n > 1 else ease(p)  # one after the other

COLORS = 0xFF3987E5, 0xFFD98A1F, 0xFF1FA97A, 0xFF9B78E8, 0xFFD9608C  # told apart also by people who see colours differently; in this order
BLUE = COLORS[0]
def seen(color, a): return int((color >> 24) * max(0, min(1, a))) << 24 | color & 0xFFFFFF
PAD = 16  # inside the card
QUIET, LIT, CARD, RIM = 0xFF3B4E5C, BLUE, 0xFF111920, 0xFF25323C
def tall(ink, pic, w):
    """How high its card will be."""
    kind, title, unit, heads, items, mark = pic; z = ink.z; w -= 2 * PAD * z; n = len(items)
    if kind == "compare": return (78 + 37 * n + (26 if title else 0)) * z
    body = sum(step(ink, x, w) for x in items) if kind == "steps" else {"bars": 44 + 41 * n, "share": max(122, 29 * n), "line": 44 + 138, "map": 222}[kind] * z
    return body + (26 * z if title and kind != "map" else 0) + 2 * PAD * z - (8 * z if kind in ("steps", "bars") else 0)
def step(ink, x, w): z = ink.z; return max(38 * z, 23 * z + min(38 * z, ink.measure(x[1], 13.5, False, w - 44 * z)[1]) + 12 * z if x[1] else 38 * z)
def card(k, g, x, y, w, h, z, a, back=CARD, rim=RIM, r=20):
    """The raised plate everything stands on: a fine rim, a little light on its upper edge."""
    for i in (3, 2, 1): k.rounded(g, x - i * z, y + i * z, w + 2 * i * z, h + i * z, (r + i) * z, seen(0x22000000, a))
    k.rounded(g, x, y, w, h, r * z, seen(rim, a)); k.rounded(g, x + z, y + z, w - 2 * z, h - 2 * z, (r - 1) * z, seen(back, a)); k.line(g, x + r * z, y + z * .6, x + w - r * z, y + z * .6, z, seen(0x38D8ECFF, a))
def tag(k, ink, g, s, x, y, a, color=0xFF9CCBFF, back=0xFF16304D):
    z = ink.z; wide = ink.measure(s, 12.5, True)[0] + 14 * z; k.rounded(g, x, y, wide, 23 * z, 11.5 * z, seen(back, a)); ink.write(g, s, 12.5, True, seen(color, a), x, y, wide, 23 * z, 1); return wide
def head(k, ink, g, big, small, x, y, w, a):
    """One large number, and a small tag that says what it is."""
    z = ink.z; wide = ink.measure(big, 26, True)[0]; ink.write(g, big, 26, True, seen(k.WHITE, a), x - 4 * z, y - 2 * z, wide + 8 * z, 36 * z, 0)
    room, s = w - wide - 30 * z, small
    while small and len(s) > 4 and ink.measure(s, 12.5, True)[0] > room: s = s[:-2].rstrip("… ") + "…"
    if small: tag(k, ink, g, s, x + wide + 8 * z, y + 6 * z, a)

def draw(k, ink, g, pic, x, y, w, p):
    """k: the drawing tools (float.py). p: how far it has come, 0 to 1."""
    kind, title, unit, heads, items, mark = pic; z, n = ink.z, len(items); white, grey = (lambda a: seen(k.WHITE, a)), (lambda a: seen(k.GREY, a)); full = tall(ink, pic, w); come = ease(p * 4)
    if kind != "compare":
        card(k, g, x, y, w, full, z, come); pad = PAD if kind != "map" else 12; x += pad * z; w -= 2 * pad * z; y += PAD * z
    if title and kind != "map": ink.write(g, title, 13.5, False, grey(ease(p * 3)), x - 2 * z, y - 3 * z, w, 24 * z, 0); y += 26 * z
    if kind == "steps":
        cx = x + 14 * z; at = y
        for i, (name, what) in enumerate(items):
            a, h = part(p, i, n), step(ink, items[i], w)
            if i < n - 1: b = part(p, i + 0.6, n); k.line(g, cx, at + 30 * z, cx, at + 30 * z + (h - 32 * z) * b, 2 * z, seen(QUIET, b)) if b > 0 and h > 34 * z else None
            if a > 0:
                q = 14 * z * (0.6 + 0.4 * a); k.rounded(g, cx - q, at + 14 * z - q, 2 * q, 2 * q, 9 * z, seen(0xFF2E5F93, a)); k.rounded(g, cx - q + z, at + 14 * z - q + z, 2 * q - 2 * z, 2 * q - 2 * z, 8 * z, seen(0xFF17314F, a)); ink.write(g, str(i + 1), 13.5, True, seen(0xFFB9DBFF, a), cx - 14 * z, at + 1 * z, 29 * z, 26 * z, 1)
                sx = x + 42 * z + 10 * z * (1 - a); ink.write(g, name, 15, True, white(a), sx, at + 1 * z, w - 42 * z, 25 * z, 0)
                if what: ink.write(g, what, 13.5, False, grey(a), sx, at + 24 * z, w - 44 * z, min(38 * z, h - 32 * z) + 4 * z)
            at += h
    elif kind == "bars":
        top = max(v for _, v in items); lit = mark if mark >= 0 else max(range(n), key=lambda i: items[i][1]); head(k, ink, g, count(items[lit][1] * ease(p * 1.4), unit, items[lit][1]), items[lit][0], x, y, w, ease(p * 3)); y += 44 * z
        for i, (name, v) in enumerate(items):
            a = part(p, i, n, 0.6); at = y + i * 41 * z
            if a <= 0: continue
            room = ink.measure(count(v, unit), 13.5, True)[0] + 6 * z; ink.write(g, name, 13.5, i == lit, white(a) if i == lit else grey(a), x - 2 * z, at, w - room, 21 * z, 0); ink.write(g, count(v * a, unit, v), 13.5, True, white(a) if i == lit else grey(a), x + w - room + 2 * z, at, room, 21 * z, 2)
            k.rounded(g, x, at + 22 * z, w, 9 * z, 4.5 * z, seen(0xFF1B262F, a)); long = w * v / top * a
            if long >= 1:
                if i == lit: k.rounded(g, x - 2 * z, at + 20 * z, max(long, 9 * z) + 4 * z, 13 * z, 6.5 * z, seen(0x303987E5, a))
                k.rounded(g, x, at + 22 * z, max(long, 9 * z), 9 * z, 4.5 * z, LIT if i == lit else QUIET)
    elif kind == "share":
        whole = sum(v for _, v in items); r = 48 * z; cx, cy = x + r + 10 * z, y + max(61 * z, 14.5 * z * n); start, left = -90.0, 360 * ease(p / 0.75); gap = 3; k.arc(g, cx, cy, r, 0, 360, 15 * z, seen(0xFF1B262F, come))
        for i, (name, v) in enumerate(items):
            sweep = 360 * v / whole; now = min(sweep, left)
            if now > gap: k.arc(g, cx, cy, r, start + gap / 2, now - gap, 15 * z, COLORS[i])
            start += sweep; left -= now
        big = max(items, key=lambda q: q[1]); ink.write(g, f"{100 * big[1] / whole * ease(p):.0f}%", 22, True, white(ease(p * 2)), cx - r, cy - 23 * z, 2 * r, 30 * z, 1); ink.write(g, text(big[0], 11), 12, False, grey(ease(p * 2)), cx - 38 * z, cy + 5 * z, 76 * z, 20 * z, 1)
        lx, at = x + 2 * r + 36 * z, cy - 14.5 * z * n
        for i, (name, v) in enumerate(items):
            a = part(p, i, n)
            if i: k.line(g, lx, at, x + w, at, z, seen(0xFF202C35, a))
            k.rounded(g, lx, at + 7 * z, 4 * z, 15 * z, 2 * z, seen(COLORS[i], a)); ink.write(g, name, 13.5, False, grey(a), lx + 10 * z, at + 2.5 * z, x + w - lx - 50 * z, 24 * z, 0); ink.write(g, f"{100 * v / whole:.0f}%", 13.5, True, white(a), x + w - 46 * z, at + 2.5 * z, 48 * z, 24 * z, 2); at += 29 * z
    elif kind == "line":
        v = [q[1] for q in items]; lo, hi = min(v), max(v); change = (v[-1] / v[0] - 1) * 100 if v[0] > 0 and v[-1] >= 0 else None; way_ = f"{'+' if change >= 0 else '−'}{abs(change):,.0f}% since {items[0][0]}" if change is not None and abs(change) < 9999 else items[-1][0]
        head(k, ink, g, count(v[-1] * ease(p * 1.3), unit, v[-1]), way_, x, y, w, ease(p * 3)); y += 44 * z
        lo = 0 if lo >= 0 and lo < hi * 0.6 else lo; span = hi - lo or 1; up, h = y + 22 * z, 90 * z; first, step_ = x + 14 * z, (w - 28 * z) / (n - 1); lit = mark if mark >= 0 else v.index(hi)
        spots = [(first + i * step_, up + h - h * (q - lo) / span) for i, q in enumerate(v)]; far = ease(p / 0.85) * (n - 1); whole = int(far)
        for i in (0, 0.5, 1): k.line(g, x, up + h * i, x + w, up + h * i, z, seen(0xFF1E2932, come))
        curve = []  # a soft line that never goes over or under the real points
        for i in range(n - 1):
            (a, b), (c, d) = spots[i], spots[i + 1]
            for j in range(10): q = j / 10; curve.append((i + q, a + (c - a) * q, b + (d - b) * q * q * (3 - 2 * q)))
        curve.append((n - 1, *spots[-1])); way = [(a, b) for q, a, b in curve if q <= far]
        if len(way) > 1:
            k.shade(g, x, up - 2 * z, w, h + 2 * z, 0x703987E5, 0x003987E5, way + [(way[-1][0], up + h), (way[0][0], up + h)])
            for wide, color in ((6, 0x283987E5), (2.4, 0xFF5AA2F5)):
                for a, b in zip(way, way[1:]): k.line(g, *a, *b, wide * z, color)
            if wide: [k.disc(g, *a, 1.15 * z, 0xFF5AA2F5) for a in way]
        every = 1 if n < 7 else 2 if n < 10 else 3
        for i, (name, q) in enumerate(items):
            if far < i: break
            px, py = spots[i]
            if i == lit:
                k.line(g, px, py, px, up + h, z, 0x80B9DBFF); said = count(q, unit); tw = ink.measure(said, 12.5, True)[0] + 12 * z; tx = min(max(x, px - tw / 2), x + w - tw); k.rounded(g, tx, py - 32 * z, tw, 23 * z, 8 * z, 0xFFE9F4FF); ink.write(g, said, 12.5, True, 0xFF0B2038, tx, py - 32 * z, tw, 23 * z, 1); k.disc(g, px, py, 7 * z, 0x503987E5); k.disc(g, px, py, 4.5 * z, 0xFFFFFFFF); k.disc(g, px, py, 2.4 * z, BLUE)
            elif i == n - 1: k.disc(g, px, py, 4 * z, 0xFF5AA2F5)
            if (n - 1 - i) % every == 0: ink.write(g, name, 12, i == lit, k.WHITE if i == lit else k.DIM, px - 30 * z, up + h + 5 * z, 60 * z, 20 * z, 1)
    elif kind == "compare":
        gap = 10 * z; cw = (w - gap) / 2; high = (78 + 37 * n) * z
        for j in (0, 1):
            a = ease(p * 3 - j * 0.35); cx = x + j * (cw + gap); dy = 10 * z * (1 - a); lit = j == mark; card(k, g, cx, y + dy, cw, high, z, a, 0xFF13273D if lit else CARD, 0xFF3A78BE if lit else RIM)
            ink.write(g, heads[j], fit(ink, heads[j], cw - (70 if lit else 28) * z, 17), True, white(a), cx + 12 * z, y + 12 * z + dy, cw - 20 * z, 30 * z, 0)
            if lit: tw = ink.measure("My pick", 12.5, True)[0] + 14 * z; tag(k, ink, g, "My pick", cx + cw - tw - 10 * z, y + 15 * z + dy, a, 0xFF0B2038, 0xFFA9D2FF)
            for i, row in enumerate(items):
                b = part(p, i + 0.6, n + 0.6); at = y + (54 + 37 * i) * z + (high - 78 * z - 37 * z * n) / 2 + 6 * z * (1 - b); ink.write(g, row[0], 11.5, False, seen(k.DIM, b), cx + 12 * z, at - 4 * z, cw - 20 * z, 18 * z, 0); ink.write(g, row[1 + j], fit(ink, row[1 + j], cw - 28 * z), True, white(b), cx + 12 * z, at + 11 * z, cw - 18 * z, 23 * z, 0)
    elif kind == "map":
        for i in range(1, 16):
            for j in range(1, 11): k.disc(g, x + w * i / 16, y + 222 * z * j / 11 - 6 * z, 0.9 * z, seen(0xFF22303B, come))
        cx, cy = x + w / 2, y + 108 * z; rows = [(i * 2 // n if n != 3 else int(i > 1)) for i in range(n)]; many = [rows.count(0), rows.count(1)]; spots, used = [], [0, 0]
        for q in rows: each = w / many[q]; spots.append((x + each * (used[q] + 0.5), y + 23 * z if q == 0 else y + 193 * z, each - 7 * z)); used[q] += 1
        for i, (px, py, _) in enumerate(spots):
            a = part(p, i + 0.5, n + 0.5); s = 1 if py > cy else -1; x0, y0, y1 = cx + (px - cx) * 0.25, cy + s * 20 * z, py - s * 25 * z
            dots = [(x0 + (px - x0) * (q * q * (3 - 2 * q)), y0 + (y1 - y0) * q) for q in (j / 14 for j in range(int(14 * a) + 1))]
            for d, e in zip(dots, dots[1:]): k.line(g, *d, *e, 2 * z, seen(0xFF3E6E96, a))
            if a == 1: k.disc(g, px, y1, 3.5 * z, 0xFF5AA2F5)
        a = ease(p * 3); title = title or "Idea"; tw = min(w * 0.8, ink.measure(title, 15, True)[0] + 34 * z); k.glow(g, cx, cy, tw * 0.75, 42 * z, seen(0x703987E5, a)); k.rounded(g, cx - tw / 2, cy - 20 * z, tw, 40 * z, 20 * z, seen(0xFF7DB8F5, a)); k.rounded(g, cx - tw / 2 + z, cy - 19 * z, tw - 2 * z, 38 * z, 19 * z, seen(0xFF2B74CF, a)); ink.write(g, title, fit(ink, title, tw - 18 * z, 15), True, white(a), cx - tw / 2 + 6 * z, cy - 19 * z, tw - 12 * z, 38 * z, 1)
        for i, (px, py, each) in enumerate(spots):
            a = part(p, i + 1, n + 1); what = items[i][1]; k.rounded(g, px - each / 2, py - 25 * z, each, 50 * z, 14 * z, seen(0xFF30434F, a)); k.rounded(g, px - each / 2 + z, py - 24 * z, each - 2 * z, 48 * z, 13 * z, seen(0xFF17222B, a)); name = items[i][0]
            ink.write(g, name, fit(ink, name, each - 10 * z, 14), True, white(a), px - each / 2 + 2 * z, py - (23 if what else 13) * z, each - 4 * z, 26 * z, 1)
            if what: ink.write(g, what, fit(ink, what, each - 8 * z, 12.5, False), False, grey(a), px - each / 2 + 1 * z, py - 1 * z, each - 2 * z, 21 * z, 1)
def fit(ink, s, room, size=14, is_bold=True):
    while size > 11 and ink.measure(s, size, is_bold)[0] > room: size -= 0.5
    return size
