#!/usr/bin/env python3
"""
gui.py - رابط گرافیکی (Tkinter) برای stego.py

تم رنگی از روی لوگوی برنامه: قرمز، مشکی، سفید.

اجرا:  python gui.py
"""

import os
import sys
import threading
import tkinter as tk
from tkinter import filedialog, font as tkfont, messagebox, ttk

from PIL import Image, ImageTk

import stego

# ------------------------------------------------------------------ theme ---
RED = "#E10600"        # رنگ اصلی لوگو
RED_DARK = "#870400"   # حالت hover / فشرده
RED_MID = "#BD0500"
BLACK = "#000000"
WHITE = "#FFFFFF"
GRAY_BG = "#F4F4F4"    # پس‌زمینه‌ی ملایم برای کادرهای غیرفعال
GRAY_LINE = "#CFCFCF"  # خط دور کادرها
GRAY_TEXT = "#5A5A5A"  # متن کم‌اهمیت‌تر

PREVIEW_W, PREVIEW_H = 360, 280
IMG_TYPES = [("Images", "*.png *.bmp *.jpg *.jpeg *.gif *.tiff"), ("All files", "*.*")]


def resource_path(rel: str) -> str:
    """مسیر فایل‌های کنار برنامه؛ هم در حالت عادی و هم داخل PyInstaller."""
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, rel)


def pick_font_family(root) -> str:
    available = set(tkfont.families(root))
    for name in ("Segoe UI", "Ubuntu", "Cantarell", "Noto Sans", "DejaVu Sans", "Helvetica"):
        if name in available:
            return name
    return "TkDefaultFont"


def apply_theme(root: tk.Tk) -> str:
    """ساخت همه‌ی استایل‌های ttk. نام فونت انتخاب‌شده را برمی‌گرداند."""
    family = pick_font_family(root)
    for name in ("TkDefaultFont", "TkTextFont", "TkMenuFont"):
        tkfont.nametofont(name).configure(family=family, size=10)

    root.configure(background=WHITE)
    s = ttk.Style(root)
    s.theme_use("clam")

    s.configure(".", background=WHITE, foreground=BLACK, font=(family, 10),
                bordercolor=GRAY_LINE, focuscolor=WHITE)

    # labels
    s.configure("TLabel", background=WHITE, foreground=BLACK)
    s.configure("Heading.TLabel", font=(family, 10, "bold"))
    s.configure("Muted.TLabel", foreground=GRAY_TEXT)
    s.configure("Usage.TLabel", foreground=GRAY_TEXT)
    s.configure("Over.TLabel", foreground=RED, font=(family, 10, "bold"))

    # tabs
    s.configure("TNotebook", background=WHITE, borderwidth=0, tabmargins=(0, 0, 0, 0))
    s.configure("TNotebook.Tab", background=WHITE, foreground=BLACK,
                padding=(22, 10), borderwidth=0, font=(family, 10, "bold"))
    s.map("TNotebook.Tab",
          background=[("selected", RED), ("active", GRAY_BG)],
          foreground=[("selected", WHITE)])

    # buttons
    common = dict(padding=(16, 10), borderwidth=1, relief="flat",
                  font=(family, 10, "bold"), focuscolor=WHITE)
    s.configure("Primary.TButton", background=RED, foreground=WHITE,
                bordercolor=RED, lightcolor=RED, darkcolor=RED, **common)
    s.map("Primary.TButton",
          background=[("disabled", GRAY_LINE), ("pressed", BLACK), ("active", RED_DARK)],
          bordercolor=[("disabled", GRAY_LINE), ("pressed", BLACK), ("active", RED_DARK)],
          lightcolor=[("disabled", GRAY_LINE), ("pressed", BLACK), ("active", RED_DARK)],
          darkcolor=[("disabled", GRAY_LINE), ("pressed", BLACK), ("active", RED_DARK)],
          foreground=[("disabled", WHITE)])

    s.configure("Secondary.TButton", background=WHITE, foreground=BLACK,
                bordercolor=BLACK, lightcolor=WHITE, darkcolor=WHITE, **common)
    s.map("Secondary.TButton",
          background=[("disabled", GRAY_BG), ("pressed", RED_DARK), ("active", BLACK)],
          foreground=[("disabled", GRAY_LINE), ("active", WHITE)],
          bordercolor=[("disabled", GRAY_LINE), ("active", BLACK)],
          lightcolor=[("pressed", RED_DARK), ("active", BLACK)],
          darkcolor=[("pressed", RED_DARK), ("active", BLACK)])

    # entry
    s.configure("TEntry", fieldbackground=WHITE, foreground=BLACK, padding=8,
                bordercolor=GRAY_LINE, lightcolor=GRAY_LINE, darkcolor=GRAY_LINE,
                insertcolor=RED, selectbackground=RED, selectforeground=WHITE)
    s.map("TEntry",
          bordercolor=[("focus", RED)],
          lightcolor=[("focus", RED)],
          darkcolor=[("focus", RED)])

    # progress bars
    for style, color in (("Horizontal.TProgressbar", RED),
                         ("Over.Horizontal.TProgressbar", BLACK)):
        s.configure(style, background=color, troughcolor=GRAY_BG, borderwidth=0,
                    lightcolor=color, darkcolor=color, thickness=8)

    # scrollbars (برای کادرهای متنی)
    s.configure("Vertical.TScrollbar", background=GRAY_LINE, troughcolor=WHITE,
                bordercolor=WHITE, arrowcolor=BLACK, lightcolor=GRAY_LINE,
                darkcolor=GRAY_LINE, gripcount=0)
    s.map("Vertical.TScrollbar", background=[("active", RED)])

    return family


def make_text(master, family, **kw) -> tk.Text:
    """کادر متنی هم‌رنگ با تم."""
    return tk.Text(master, wrap="word", relief="flat", bd=0, padx=10, pady=8,
                   font=(family, 11), background=WHITE, foreground=BLACK,
                   insertbackground=RED, selectbackground=RED, selectforeground=WHITE,
                   highlightthickness=1, highlightbackground=GRAY_LINE,
                   highlightcolor=RED, disabledbackground=GRAY_BG,
                   disabledforeground=GRAY_TEXT, **kw)


class ImagePicker(ttk.Frame):
    """انتخاب تصویر + پیش‌نمایش + نمایش ظرفیت."""

    PLACEHOLDER = "Click to choose an image"

    def __init__(self, master, family, on_change=None):
        super().__init__(master)
        self.path = None
        self.on_change = on_change
        self._photo = None

        # قاب مشکی ثابت برای پیش‌نمایش؛ کل قاب قابل کلیک است
        self.frame = tk.Frame(self, width=PREVIEW_W, height=PREVIEW_H, background=BLACK,
                              highlightthickness=2, highlightbackground=BLACK,
                              highlightcolor=RED, cursor="hand2")
        self.frame.pack()
        self.frame.pack_propagate(False)
        self.canvas = tk.Label(self.frame, text=self.PLACEHOLDER, background=BLACK,
                               foreground=WHITE, font=(family, 11), cursor="hand2")
        self.canvas.pack(fill="both", expand=True)
        for w in (self.frame, self.canvas):
            w.bind("<Button-1>", lambda _e: self.choose())
            w.bind("<Enter>", lambda _e: self.frame.configure(highlightbackground=RED))
            w.bind("<Leave>", lambda _e: self.frame.configure(highlightbackground=BLACK))

        self.name_lbl = ttk.Label(self, text="", style="Heading.TLabel",
                                  wraplength=PREVIEW_W)
        self.name_lbl.pack(anchor="w", pady=(10, 0))
        self.info = ttk.Label(self, text="", style="Muted.TLabel", wraplength=PREVIEW_W)
        self.info.pack(anchor="w")

        ttk.Button(self, text="Choose image…", style="Secondary.TButton",
                   command=self.choose).pack(fill="x", pady=(10, 0))

    def choose(self):
        path = filedialog.askopenfilename(filetypes=IMG_TYPES)
        if not path:
            return
        try:
            with Image.open(path) as img:
                img.load()
                size, cap = img.size, stego.capacity_bytes(img)
                thumb = img.convert("RGB")
                thumb.thumbnail((PREVIEW_W - 4, PREVIEW_H - 4))
        except Exception as err:  # noqa: BLE001
            messagebox.showerror("Error", f"Cannot open image:\n{err}")
            return
        self.path = path
        self._photo = ImageTk.PhotoImage(thumb)
        self.canvas.configure(image=self._photo, text="")
        self.name_lbl.configure(text=os.path.basename(path))
        self.info.configure(text=f"{size[0]}×{size[1]} px   •   capacity {cap:,} bytes")
        if self.on_change:
            self.on_change(cap)


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Steganography – LSB")
        self.minsize(860, 640)
        self.capacity = 0
        self.payload_file = None
        self.family = apply_theme(self)
        self._load_logo()

        self._build_header()

        # نوار وضعیت پایین
        self.status = tk.StringVar(value="Ready")
        self.status_bar = tk.Label(self, textvariable=self.status, anchor="w",
                                   background=BLACK, foreground=WHITE,
                                   padx=14, pady=6, font=(self.family, 9))
        self.status_bar.pack(fill="x", side="bottom")

        nb = ttk.Notebook(self)
        nb.pack(fill="both", expand=True, padx=20, pady=(14, 18))
        self.embed_tab = ttk.Frame(nb, padding=(0, 18, 0, 0))
        self.extract_tab = ttk.Frame(nb, padding=(0, 18, 0, 0))
        nb.add(self.embed_tab, text="Hide message")
        nb.add(self.extract_tab, text="Reveal message")

        self._build_embed()
        self._build_extract()

    # ------------------------------------------------------------ chrome ---
    def _load_logo(self):
        self._logo_small = None
        try:
            logo = Image.open(resource_path(os.path.join("assets", "logo.png"))).convert("RGBA")
            self._icon = ImageTk.PhotoImage(logo.resize((128, 128), Image.LANCZOS))
            self.iconphoto(True, self._icon)
            self._logo_small = ImageTk.PhotoImage(logo.resize((52, 52), Image.LANCZOS))
        except Exception:  # noqa: BLE001  (برنامه بدون لوگو هم کار می‌کند)
            pass

    def _build_header(self):
        header = tk.Frame(self, background=BLACK)
        header.pack(fill="x")
        inner = tk.Frame(header, background=BLACK)
        inner.pack(fill="x", padx=20, pady=14)
        if self._logo_small:
            tk.Label(inner, image=self._logo_small, background=BLACK, bd=0).pack(side="left")
        titles = tk.Frame(inner, background=BLACK)
        titles.pack(side="left", padx=14)
        tk.Label(titles, text="Steganography", background=BLACK, foreground=WHITE,
                 font=(self.family, 18, "bold")).pack(anchor="w")
        tk.Label(titles, text="Hide text or files inside an image", background=BLACK,
                 foreground="#D9D9D9", font=(self.family, 10)).pack(anchor="w")
        # خط قرمز زیر هدر
        tk.Frame(self, background=RED, height=4).pack(fill="x")

    # ------------------------------------------------------------ embed ---
    def _build_embed(self):
        t = self.embed_tab
        self.cover = ImagePicker(t, self.family, on_change=self._on_cover)
        self.cover.grid(row=0, column=0, sticky="n", padx=(0, 24))

        right = ttk.Frame(t)
        right.grid(row=0, column=1, sticky="nsew")
        t.columnconfigure(1, weight=1)
        t.rowconfigure(0, weight=1)

        ttk.Label(right, text="Message", style="Heading.TLabel").pack(anchor="w", pady=(0, 6))
        self.msg = make_text(right, self.family, height=8)
        self.msg.pack(fill="both", expand=True)
        self.msg.bind("<<Modified>>", self._update_usage)

        frow = ttk.Frame(right)
        frow.pack(fill="x", pady=(10, 0))
        ttk.Button(frow, text="Or hide a file…", style="Secondary.TButton",
                   command=self._pick_payload).pack(side="left")
        ttk.Button(frow, text="Clear", style="Secondary.TButton",
                   command=self._clear_payload).pack(side="left", padx=8)
        self.file_lbl = ttk.Label(frow, text="", style="Muted.TLabel")
        self.file_lbl.pack(side="left")

        self.usage = ttk.Label(right, text="", style="Usage.TLabel")
        self.usage.pack(anchor="w", pady=(16, 4))
        self.bar = ttk.Progressbar(right, maximum=100)
        self.bar.pack(fill="x", pady=(0, 16))

        ttk.Label(right, text="Password (optional)", style="Heading.TLabel").pack(
            anchor="w", pady=(0, 6))
        self.e_pw = ttk.Entry(right, show="•")
        self.e_pw.pack(fill="x")

        self.btn_embed = ttk.Button(right, text="Hide & save as PNG…", style="Primary.TButton",
                                    command=self._do_embed)
        self.btn_embed.pack(fill="x", pady=(18, 0))

    def _on_cover(self, cap):
        self.capacity = cap
        self._update_usage()

    def _current_data(self) -> bytes | None:
        if self.payload_file:
            with open(self.payload_file, "rb") as fh:
                return fh.read()
        text = self.msg.get("1.0", "end-1c")
        return text.encode("utf-8") if text else None

    def _update_usage(self, *_):
        self.msg.edit_modified(False)
        if self.payload_file:
            used = os.path.getsize(self.payload_file)
        else:
            used = len(self.msg.get("1.0", "end-1c").encode("utf-8"))
        if self.capacity:
            pct = min(used / self.capacity * 100, 100)
            self.bar["value"] = pct
            over = used > self.capacity
            self.bar.configure(style="Over.Horizontal.TProgressbar" if over
                               else "Horizontal.TProgressbar")
            self.usage.configure(
                text=f"{used:,} / {self.capacity:,} bytes" + ("  ⚠ too large" if over else ""),
                style="Over.TLabel" if over else "Usage.TLabel")
        else:
            self.usage.configure(text=f"{used:,} bytes (choose a cover image)",
                                 style="Usage.TLabel")

    def _pick_payload(self):
        path = filedialog.askopenfilename()
        if path:
            self.payload_file = path
            self.file_lbl.configure(text=os.path.basename(path))
            self.msg.configure(state="disabled")
            self._update_usage()

    def _clear_payload(self):
        self.payload_file = None
        self.file_lbl.configure(text="")
        self.msg.configure(state="normal")
        self._update_usage()

    def _do_embed(self):
        if not self.cover.path:
            return messagebox.showwarning("Missing", "Choose a cover image first.")
        data = self._current_data()
        if not data:
            return messagebox.showwarning("Missing", "Enter a message or choose a file.")
        out = filedialog.asksaveasfilename(defaultextension=".png",
                                           filetypes=[("PNG image", "*.png")])
        if not out:
            return
        pw = self.e_pw.get() or None
        self._run(self.btn_embed, "Embedding…",
                  lambda: stego.embed(self.cover.path, out, data, pw),
                  lambda r: messagebox.showinfo(
                      "Done", f"Saved: {out}\nUsed {r[0]:,} of {r[1]:,} bytes."))

    # ---------------------------------------------------------- extract ---
    def _build_extract(self):
        t = self.extract_tab
        self.stego_pick = ImagePicker(t, self.family)
        self.stego_pick.grid(row=0, column=0, sticky="n", padx=(0, 24))

        right = ttk.Frame(t)
        right.grid(row=0, column=1, sticky="nsew")
        t.columnconfigure(1, weight=1)
        t.rowconfigure(0, weight=1)

        ttk.Label(right, text="Password (if any)", style="Heading.TLabel").pack(
            anchor="w", pady=(0, 6))
        self.x_pw = ttk.Entry(right, show="•")
        self.x_pw.pack(fill="x")

        self.btn_extract = ttk.Button(right, text="Reveal", style="Primary.TButton",
                                      command=self._do_extract)
        self.btn_extract.pack(fill="x", pady=(14, 18))

        ttk.Label(right, text="Result", style="Heading.TLabel").pack(anchor="w", pady=(0, 6))
        self.result = make_text(right, self.family, height=10, state="disabled")
        self.result.pack(fill="both", expand=True)
        self.btn_save = ttk.Button(right, text="Save result to file…",
                                   style="Secondary.TButton",
                                   command=self._save_result, state="disabled")
        self.btn_save.pack(fill="x", pady=(10, 0))
        self._extracted = None

    def _show_result(self, data: bytes):
        self._extracted = data
        self.btn_save.configure(state="normal")
        self.result.configure(state="normal")
        self.result.delete("1.0", "end")
        try:
            self.result.insert("1.0", data.decode("utf-8"))
        except UnicodeDecodeError:
            self.result.insert("1.0", f"[Binary data, {len(data):,} bytes – use 'Save result to file']")
        self.result.configure(state="disabled")

    def _do_extract(self):
        if not self.stego_pick.path:
            return messagebox.showwarning("Missing", "Choose an image first.")
        pw = self.x_pw.get() or None
        self._run(self.btn_extract, "Extracting…",
                  lambda: stego.extract(self.stego_pick.path, pw), self._show_result)

    def _save_result(self):
        if self._extracted is None:
            return
        path = filedialog.asksaveasfilename()
        if path:
            with open(path, "wb") as fh:
                fh.write(self._extracted)
            self._set_status(f"Saved {len(self._extracted):,} bytes to {path}")

    # ----------------------------------------------------------- helpers ---
    def _set_status(self, text: str, error: bool = False):
        self.status.set(text)
        self.status_bar.configure(background=RED if error else BLACK)

    def _run(self, button, busy_text, work, on_success):
        """اجرای کار سنگین در thread تا رابط قفل نشود."""
        button.configure(state="disabled")
        self._set_status(busy_text)

        def task():
            try:
                res = work()
                self.after(0, lambda: self._finish(button, on_success, res, None))
            except Exception as err:  # noqa: BLE001
                self.after(0, lambda e=err: self._finish(button, on_success, None, e))

        threading.Thread(target=task, daemon=True).start()

    def _finish(self, button, on_success, res, err):
        button.configure(state="normal")
        if err:
            self._set_status("Failed", error=True)
            messagebox.showerror("Error", str(err))
        else:
            self._set_status("Done")
            on_success(res)


def _enable_hidpi():
    """روی ویندوز تصویر رابط را تار نکن."""
    if sys.platform == "win32":
        try:
            import ctypes
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:  # noqa: BLE001
            pass


if __name__ == "__main__":
    _enable_hidpi()
    App().mainloop()
