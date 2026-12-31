"""Speaks the text on its input with a natural Microsoft voice, printing "@<letter>;" as each word is said.
The text goes to Microsoft's online voice service. Ends with code 3 if nothing was spoken, so the Windows voice can step in."""
import asyncio, ctypes as C, os, re, sys, tempfile, threading, time
import edge_tts, loud

def main():
    text = sys.stdin.buffer.read().decode("utf8")  # it may be started before there is anything to say: then it is ready sooner
    if not text.strip(): return 0
    cut = re.search(r"[.!?…]\s+(?=\S)", text[12:]); cut = cut.end() + 12 if cut and len(text) - cut.end() - 12 > 12 else len(text)
    path = os.path.join(tempfile.gettempdir(), f"nova-{os.getpid()}")
    def dot(): sys.stdout.write("."); sys.stdout.flush()
    class Part:
        """A piece of the text as sound, fetched at once in the background."""
        def __init__(self, i, begin, end):
            self.file, self.text, self.begin, self.marks, self.is_good = f"{path}-{i}.mp3", text[begin:end], begin, [], False
            self.t = threading.Thread(target=self.get, daemon=True); self.t.start()
        async def fetch(self):
            at = 0; self.marks.clear()
            with open(self.file, "wb") as f:
                async for part in edge_tts.Communicate(self.text, sys.argv[1], boundary="WordBoundary").stream():
                    if part["type"] == "audio": f.write(part["data"])
                    elif part["type"] == "WordBoundary":
                        found = self.text.find(part["text"], at)
                        if found >= 0: self.marks.append((part["offset"] / 10000, self.begin + found)); at = found + len(part["text"])
        def get(self):
            for more in (1, 0):  # the voice service sometimes hangs up at once: a second try nearly always works
                try: asyncio.run(asyncio.wait_for(self.fetch(), 12)); self.is_good = True; return
                except Exception: time.sleep(0.4 * more)
        def wait(self):
            while self.t.is_alive(): self.t.join(0.25); dot()
            return self.is_good
    m = C.WinDLL("winmm")
    def mci(command):
        out = C.create_unicode_buffer(128)
        if m.mciSendStringW(command, out, 128, None): raise OSError(command.split()[0])
        return out.value
    k = C.WinDLL("kernel32")
    one = k.CreateMutexW(None, False, "ClaudeNovaVoice")
    loud.be_heard()
    parts = [Part(0, 0, cut)] + ([Part(1, cut, len(text))] if cut < len(text) else [])
    try:
        for i, p in enumerate(parts):
            try:
                if not p.wait(): raise OSError("no sound")
                mci(f'open "{p.file}" type mpegvideo alias nova{i}')
            except Exception:
                if i == 0: return 3
                p = parts[1] = Part(2, cut, len(text))  # the rest did not come: once more
                if not p.wait(): return 0
                mci(f'open "{p.file}" type mpegvideo alias nova{i}')
            while i == 0 and k.WaitForSingleObject(one, 250) not in (0, 0x80): dot()
            mci(f"play nova{i}"); marks = p.marks
            while mci(f"status nova{i} mode") == "playing":
                now, said = int(mci(f"status nova{i} position")), "."
                while marks and marks[0][0] <= now: said = f"@{marks.pop(0)[1]};"
                sys.stdout.write(said); sys.stdout.flush(); time.sleep(0.04)
            mci(f"close nova{i}")
        return 0
    finally:
        for i in range(3):
            try: os.remove(f"{path}-{i}.mp3")
            except OSError: pass

if __name__ == "__main__": sys.exit(main())
