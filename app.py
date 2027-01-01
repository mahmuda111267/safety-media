"""Safety Media - desktop app (Tkinter). Run: python3 app.py"""
import tkinter as tk
import webbrowser
from tkinter import filedialog, messagebox, ttk

import core


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Safety Media")
        self.geometry("820x640")
        self.package = None
        self.media_path = None

        ttk.Label(self, text="Safety Media", font=("Helvetica", 20, "bold")).pack(pady=(10, 0))
        ttk.Label(self, text="Protect yourself: report non-consensual photos/videos and find where they are posted",
                  foreground="#555").pack()
        nb = ttk.Notebook(self)
        nb.pack(fill="both", expand=True, padx=10, pady=10)
        self.tab_report = ttk.Frame(nb)
        self.tab_find = ttk.Frame(nb)
        self.tab_evid = ttk.Frame(nb)
        nb.add(self.tab_report, text="Report / Remove post")
        nb.add(self.tab_find, text="Find where my media is posted")
        nb.add(self.tab_evid, text="Evidence log")
        self._build_report()
        self._build_find()
        self._build_evidence()

    # ---------------- report tab
    def _build_report(self):
        f = self.tab_report
        ttk.Label(f, text="Paste post link (Facebook / Instagram / TikTok):").pack(anchor="w", padx=10, pady=(10, 0))
        self.url_var = tk.StringVar()
        ttk.Entry(f, textvariable=self.url_var).pack(fill="x", padx=10, pady=4)
        row = ttk.Frame(f)
        row.pack(fill="x", padx=10)
        ttk.Button(row, text="1. Prepare report", command=self.prepare).pack(side="left")
        ttk.Button(row, text="Save evidence", command=self.save_ev).pack(side="left", padx=5)
        ttk.Button(row, text="2. Open official report page", command=self.open_report).pack(side="left")
        ttk.Button(row, text="Copy English text", command=lambda: self.copy("text_en")).pack(side="left", padx=5)
        ttk.Button(row, text="Copy Bangla text", command=lambda: self.copy("text_bn")).pack(side="left")
        self.platform_lbl = ttk.Label(f, text="Platform: -", font=("Helvetica", 11, "bold"))
        self.platform_lbl.pack(anchor="w", padx=10, pady=5)
        self.report_box = tk.Text(f, wrap="word", height=22)
        self.report_box.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        self.report_box.insert("1.0", "Note: no app can delete another person's post directly - only the platform "
                               "can. This tool prepares everything and takes you to the official report page.")

    def prepare(self):
        try:
            self.package = core.build_report_package(self.url_var.get())
        except ValueError as e:
            messagebox.showerror("Safety Media", str(e))
            return
        p = self.package
        self.platform_lbl.config(text=f"Platform: {p['platform']}")
        out = ["STEPS\n" + "\n".join(p["steps"]), "\nREPORT TEXT (English)\n" + p["text_en"],
               "\nREPORT TEXT (Bangla)\n" + p["text_bn"], "\nOFFICIAL PAGES\n" + p["report_page"] + "\n" + p["help_page"],
               "\nMORE HELP\n" + "\n".join(f"- {n}: {u}" for n, u in p["extra"])]
        self.report_box.delete("1.0", "end")
        self.report_box.insert("1.0", "\n".join(out))

    def open_report(self):
        if not self.package:
            self.prepare()
        if self.package:
            self.copy("text_en", quiet=True)
            webbrowser.open(self.package["report_page"])
            messagebox.showinfo("Safety Media", "Report page opened. Report text copied - paste it in the form.")

    def copy(self, key, quiet=False):
        if not self.package:
            self.prepare()
        if self.package:
            self.clipboard_clear()
            self.clipboard_append(self.package[key])
            if not quiet:
                messagebox.showinfo("Safety Media", "Copied to clipboard.")

    def save_ev(self):
        if core.detect_platform(self.url_var.get()) is None:
            messagebox.showerror("Safety Media", "Unsupported link.")
            return
        core.save_evidence(self.url_var.get())
        self.refresh_evidence()
        messagebox.showinfo("Safety Media", "Evidence saved. Also take a screenshot of the post.")

    # ---------------- find tab
    def _build_find(self):
        f = self.tab_find
        row = ttk.Frame(f)
        row.pack(fill="x", padx=10, pady=10)
        ttk.Button(row, text="Choose image / video...", command=self.choose).pack(side="left")
        self.file_lbl = ttk.Label(row, text="No file selected")
        self.file_lbl.pack(side="left", padx=10)
        r2 = ttk.Frame(f)
        r2.pack(fill="x", padx=10)
        ttk.Label(r2, text="Name/caption/username (optional):").pack(side="left")
        self.kw_var = tk.StringVar()
        ttk.Entry(r2, textvariable=self.kw_var, width=30).pack(side="left", padx=5)
        ttk.Label(r2, text="Public image URL (optional):").pack(side="left")
        self.imgurl_var = tk.StringVar()
        ttk.Entry(r2, textvariable=self.imgurl_var, width=25).pack(side="left", padx=5)
        ttk.Button(f, text="Scan", command=self.scan).pack(anchor="w", padx=10, pady=8)
        self.links_frame = ttk.Frame(f)
        self.links_frame.pack(fill="x", padx=10)
        self.find_box = tk.Text(f, wrap="word", height=18)
        self.find_box.pack(fill="both", expand=True, padx=10, pady=10)

    def choose(self):
        p = filedialog.askopenfilename(filetypes=[("Media", "*.jpg *.jpeg *.png *.webp *.bmp *.gif *.mp4 *.mov *.mkv *.avi *.webm *.3gp")])
        if p:
            self.media_path = p
            self.file_lbl.config(text=p)

    def scan(self):
        if not self.media_path:
            messagebox.showerror("Safety Media", "Choose a file first.")
            return
        try:
            r = core.scan_report(self.media_path, self.imgurl_var.get().strip() or None, self.kw_var.get())
        except Exception as e:
            messagebox.showerror("Safety Media", str(e))
            return
        for w in self.links_frame.winfo_children():
            w.destroy()
        for name, url in r["reverse_search"] + r["keyword_search"]:
            ttk.Button(self.links_frame, text=name, command=lambda u=url: webbrowser.open(u)).pack(side="left", padx=2, pady=2)
        m = r["media"]
        lines = [f"File: {m['file']}", f"Type: {m['kind']}   Size: {m['size_bytes']} bytes",
                 f"SHA-256: {m['sha256']}", f"Perceptual hash: {m['dhash']}"]
        if m["search_file"] and m["kind"] == "video":
            lines.append(f"Video frame for searching: {m['search_file']}")
        if m["kind"] == "video" and not m["search_file"]:
            lines.append("(Install ffmpeg to auto-extract a video frame; or screenshot a frame and scan that.)")
        lines.append("\nClick a search button, then upload the file "
                     f"({m['search_file'] or m['file']}) in the page that opens. "
                     "The file never leaves your PC unless you upload it there.")
        lines.append("\nPLACES TO CHECK")
        for plat, places in r["check_places"].items():
            lines.append(f"{plat}: " + ", ".join(places))
        lines.append("\nFor private/intimate images, also hash them at https://stopncii.org")
        self.find_box.delete("1.0", "end")
        self.find_box.insert("1.0", "\n".join(lines))

    # ---------------- evidence tab
    def _build_evidence(self):
        self.ev_box = tk.Text(self.tab_evid, wrap="word")
        self.ev_box.pack(fill="both", expand=True, padx=10, pady=10)
        self.refresh_evidence()

    def refresh_evidence(self):
        self.ev_box.delete("1.0", "end")
        recs = core.list_evidence()
        if not recs:
            self.ev_box.insert("1.0", "No evidence saved yet.")
        for r in recs:
            self.ev_box.insert("end", f"{r['saved_at']}  [{r['platform']}]  {r['url']}  {r['note']}\n")


if __name__ == "__main__":
    App().mainloop()
