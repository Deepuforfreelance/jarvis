"""Windows keeps a volume for each program, and remembers it. If this program's own was turned down to nothing, Jarvis speaks and nobody hears it.
Only that is put right: a low volume stays as it is, and so does the computer's own. To silence Jarvis there is its own voice switch."""
import ctypes as C, threading, uuid

def _id(text): return (C.c_byte * 16).from_buffer_copy(uuid.UUID(text).bytes_le)
def _call(o, slot, *a):
    kinds = [type(x) if isinstance(x, C._SimpleCData) else C.c_void_p for x in a]
    r = C.WINFUNCTYPE(C.c_long, C.c_void_p, *kinds)(C.cast(o, C.POINTER(C.POINTER(C.c_void_p)))[0][slot])(o, *a)
    if r < 0: raise OSError(f"sound {slot}: {r & 0xFFFFFFFF:08x}")

def mine():
    """The volume of this program on the speakers in use, and what to let go of afterwards."""
    ole = C.WinDLL("ole32"); ole.CoInitializeEx(None, 0); held = []
    def got(p): held.append(p); return p
    finder, device, manager, volume = (C.c_void_p() for _ in range(4))
    if ole.CoCreateInstance(_id("BCDE0395-E52F-467C-8E3D-C4579291692E"), None, 23, _id("A95664D2-9614-4F35-A746-DE8DB63617E6"), C.byref(finder)): raise OSError("no sound")
    got(finder); _call(finder, 4, C.c_int(0), C.c_int(0), C.addressof(device)); got(device)
    _call(device, 3, C.addressof(_id_manager), C.c_ulong(23), None, C.addressof(manager)); got(manager)
    _call(manager, 4, None, C.c_ulong(0), C.addressof(volume)); got(volume)
    return volume, held
_id_manager = _id("BFA971F1-4D5E-40BB-935E-967039BFBEE4")

def look():
    """(volume from 0 to 1, is it muted)"""
    v, held = mine()
    try:
        level, off = C.c_float(), C.c_int(); _call(v, 4, C.addressof(level)); _call(v, 6, C.addressof(off)); return level.value, bool(off.value)
    finally:
        for p in reversed(held): _call(p, 2)

def set_to(level, is_off):
    v, held = mine()
    try: _call(v, 3, C.c_float(level), None); _call(v, 5, C.c_int(is_off), None)
    finally:
        for p in reversed(held): _call(p, 2)

def _put_right(said):
    try:
        level, off = look()
        if level >= 0.02 and not off: return
        set_to(level if level >= 0.02 else 1.0, False); said.append(True)
    except Exception: pass  # no speakers, or something else is wrong: the voice still tries

def be_heard():
    """Gives back True if it had been silenced. In a thread of its own: what it needs from Windows would stop the player in the caller's."""
    said = []; t = threading.Thread(target=_put_right, args=(said,), daemon=True); t.start(); t.join(2)
    return bool(said)
