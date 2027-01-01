"""The sign of the laptop camera, always on top. While the camera is on: a red bar with a Stop button; the camera lives only as long as this sign does, and stays on until it is turned off here or on the phone.
With "pair": asks, on this screen only, whether a phone may see the camera. Exit code 7 means yes; closing it, or no answer in 90 seconds, means no."""
import ctypes as C, sys, tkinter as tk
try: C.windll.shcore.SetProcessDpiAwareness(1)
except Exception: pass
w = tk.Tk(); w.attributes("-topmost", True); answer = 0
def lift(): w.attributes("-topmost", True); w.deiconify(); w.lift(); w.after(700, lift)
def end(code):
    global answer
    answer = code; w.destroy()
if sys.argv[1:2] == ["pair"]:
    w.title("Jarvis"); w.configure(bg="#0B1C26"); w.resizable(False, False); w.protocol("WM_DELETE_WINDOW", lambda: end(1))
    def text(t, size, color, **k): tk.Label(w, text=t, bg="#0B1C26", fg=color, font=("Segoe UI", size, "bold" if k.pop("bold", 0) else "normal"), wraplength=460, justify="left", anchor="w").pack(fill="x", padx=24, **k)
    text("A phone wants to see this laptop", 14, "#FFFFFF", bold=1, pady=(20, 8)); text("Say yes only if you asked for it just now, and your phone shows this number:", 11, "#C5D8E0")
    text(sys.argv[2], 30, "#FFB53D", bold=1, pady=10); text("After that, only this phone can see the camera or the live screen, only when it asks, and a red sign here always shows it.", 11, "#C5D8E0")
    row = tk.Frame(w, bg="#0B1C26"); row.pack(anchor="e", padx=24, pady=20)
    no = tk.Button(row, text="No", command=lambda: end(1), bg="#22333D", fg="#FFFFFF", relief="flat", font=("Segoe UI", 11, "bold"), padx=22, pady=6); no.pack(side="left", padx=10); no.focus_set()
    tk.Button(row, text="Yes, it is the same", command=lambda: end(7), bg="#FFB53D", fg="#14100A", relief="flat", font=("Segoe UI", 11, "bold"), padx=18, pady=6).pack(side="left")
    w.after(90000, lambda: end(1))
else:
    is_screen = sys.argv[1:2] == ["screen"]; w.title("Jarvis sign"); w.overrideredirect(True); w.configure(bg="#C81E2B")
    dot = tk.Label(w, text="●", bg="#C81E2B", fg="#FFFFFF", font=("Segoe UI", 15)); dot.pack(side="left", padx=(18, 8), pady=9)
    tk.Label(w, text="Your phone sees this screen live" if is_screen else "Camera is on. Your phone can see it.", bg="#C81E2B", fg="#FFFFFF", font=("Segoe UI", 12, "bold")).pack(side="left")
    tk.Button(w, text="Stop", command=lambda: end(0), bg="#FFFFFF", fg="#C81E2B", relief="flat", font=("Segoe UI", 11, "bold"), padx=16, pady=2).pack(side="left", padx=16)
    def blink(on=True): dot.configure(fg="#FFFFFF" if on else "#C81E2B"); w.after(600, blink, not on)
    blink()
w.update_idletasks(); wide, high = w.winfo_reqwidth(), w.winfo_reqheight()
w.geometry(f"+{(w.winfo_screenwidth() - wide) // 2 if sys.argv[1:2] == ['pair'] else max(0, int(w.winfo_screenwidth() * 0.335) - wide)}+{(w.winfo_screenheight() - high) // 2 if sys.argv[1:2] == ['pair'] else 0}")
def ready():
    if w.winfo_viewable(): print("ready", flush=True)
    else: w.after(50, ready)
w.after(120, ready); lift(); w.mainloop(); sys.exit(answer)
