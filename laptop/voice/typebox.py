"""A small box to write to Jarvis in, for when its microphone is off. Prints what was written."""
import ctypes as C, sys, tkinter as tk
sys.stdout.reconfigure(encoding="utf8")
try: C.windll.shcore.SetProcessDpiAwareness(1)
except Exception: pass
x, y = int(sys.argv[1]), int(sys.argv[2])
w = tk.Tk(); w.title("Write to Jarvis"); w.configure(bg="#0B1C26"); w.attributes("-topmost", True); w.resizable(False, False)
tk.Label(w, text="What should I do?", bg="#0B1C26", fg="#DFF7FF", font=("Segoe UI", 12, "bold"), anchor="w").pack(fill="x", padx=16, pady=(14, 6))
e = tk.Entry(w, width=44, font=("Segoe UI", 13), bg="#03070B", fg="#FFFFFF", insertbackground="#9FE8FF", relief="flat", highlightthickness=1, highlightbackground="#2A5566", highlightcolor="#9FE8FF"); e.pack(padx=16, ipady=7)
def done(*_): print(e.get().strip(), flush=True); w.destroy()
tk.Button(w, text="Do it", command=done, bg="#FFB53D", fg="#14100A", activebackground="#FFC766", relief="flat", font=("Segoe UI", 11, "bold"), padx=18, pady=5).pack(anchor="e", padx=16, pady=12)
e.bind("<Return>", done); w.bind("<Escape>", lambda _: w.destroy()); w.update_idletasks()
wide, high = w.winfo_reqwidth(), w.winfo_reqheight()
w.geometry(f"+{max(8, min(x - wide // 2, w.winfo_screenwidth() - wide - 16))}+{max(8, min(y - high - 60, w.winfo_screenheight() - high - 80))}"); w.after(80, lambda: (w.focus_force(), e.focus_set())); w.mainloop()
