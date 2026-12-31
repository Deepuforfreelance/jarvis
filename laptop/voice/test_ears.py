"""Checks the shortcut with no keyboard, microphone or window: run it with Nova's Python."""
src = open(__file__.replace("test_ears.py", "ears.py"), encoding="utf8").read().replace("\nmain()\nos._exit(0)\n", "\n")
e = {"__file__": __file__, "__name__": "ears"}; exec(compile(src, "ears.py", "exec"), e)
clock = [100.0]; e["time"].time = lambda: clock[0]
class U:
    def __init__(s, k): s.k = k
    def GetAsyncKeyState(s, v): return 0x8000 if v in s.k.down else 0
    def keybd_event(s, *a): pass
def make(combo):
    k = e["Keys"].__new__(e["Keys"]); k.combo, k.capturing, k.down, k.fired, k.seen = combo, False, {}, 0.0, []; k.waits = 0.0; return k, U(k)
def play(k, u, steps):
    out = []
    for gap, vk, down in steps: clock[0] += gap; k.due(clock[0]); out.append(k.key(u, vk, down))
    return out
def events():
    got = []
    while not e["todo"].empty(): got.append(e["todo"].get()[0])
    return got
S, Cc = 0x20, 0x43
k, u = make([S, Cc]); r = play(k, u, [(0, S, 1), (.3, Cc, 1), (.05, S, 1), (.1, Cc, 0), (.05, S, 0)])
assert r == [False, True, True, True, False] and events() == ["press", "release"], r
k, u = make([S, Cc]); assert not any(play(k, u, [(0, S, 1), (.06, Cc, 1), (.05, S, 0), (.05, Cc, 0)])) and events() == []   # typing " c" fast
k, u = make([S, Cc]); assert not any(play(k, u, [(0, 0x11, 1), (.1, Cc, 1), (.1, Cc, 0), (.1, 0x11, 0)])) and events() == []  # Ctrl + C still copies
k, u = make([0x11, 0x5B]); assert play(k, u, [(0, 0x11, 1), (.02, 0x5B, 1), (.1, 0x5B, 0)]) == [False, False, False] and events() == ["press", "release"]
k, u = make([S, Cc]); k.capturing = True; assert all(play(k, u, [(0, 0x12, 1), (.1, 0x4E, 1), (.1, 0x4E, 0)])) and events() == ["captured"] and not k.capturing
Win, Sh = 0x5B, 0x10
k, u = make([Win, Sh]); assert not any(play(k, u, [(0, Win, 1), (.1, Sh, 1), (.4, Sh, 1), (1, Sh, 0), (.1, Win, 0)])) and events() == ["press", "release"]
k, u = make([Win, Sh]); play(k, u, [(0, Sh, 1), (.1, Win, 1), (1, Win, 0), (.1, Sh, 0)]); assert events() == ["press", "release"]  # either one first
k, u = make([Win, Sh]); play(k, u, [(0, Win, 1), (.1, Sh, 1), (.1, 0x53, 1), (.1, 0x53, 0), (.1, Sh, 0), (.1, Sh, 1), (.1, Sh, 0), (.1, Win, 0)]); assert events() == []  # a picture of the screen: nothing opens
k, u = make([Win, Sh]); play(k, u, [(0, Win, 1), (.1, Sh, 1), (.6, 0x53, 1), (.1, 0x53, 0), (.1, Sh, 0), (.1, Win, 0)]); assert events() == ["press", "cancel"]  # the same, slowly
k, u = make([Win, Sh]); play(k, u, [(0, Sh, 1), (.1, 0x41, 1), (.1, 0x41, 0), (.1, Sh, 0), (.1, Win, 1), (.1, 0x45, 1), (.1, 0x45, 0), (.1, Win, 0), (0, 0x11, 1), (0, Win, 1), (0, Sh, 1)]); assert events() == []  # typing, Windows + E, Ctrl too
f = e["refuse"]; assert not f([Win, Sh]); assert f([0x41]) and f([0x11, 0x43]) and f([0x10, 0x41]) and not f([S, Cc]) and not f([0x77]) and not f([0x12, 0x4E])
assert e["label"]([S, Cc]) == "Space + C" and e["label"]([0x11, 0x5B, 0x77]) == "Ctrl + Windows + F8"
print("shortcut checks passed")
