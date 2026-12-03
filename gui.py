#!/usr/bin/env python3
"""
gui.py - رابط گرافیکی (Tkinter) برای stego.py

اجرا:  python gui.py
"""

import os
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from PIL import Image, ImageTk

import stego

PREVIEW_SIZE = (320, 240)
IMG_TYPES = [("Images", "*.png *.bmp *.jpg *.jpeg *.gif *.tiff"), ("All files", "*.*")]


class ImagePicker(ttk.Frame):
    """انتخاب تصویر + پیش‌نمایش + نمایش ظرفیت."""

    def __init__(self, master, on_change=None):
        super().__init__(master)
        self.path = None
        self.on_change = on_change
        self._photo = None

        self.canvas = tk.Label(self, text="No image selected", relief="groove",
                               width=44, height=14, anchor="center")
        self.canvas.pack(fill="both", expand=True)
        row = ttk.Frame(self)
        row.pack(fill="x", pady=(6, 0))
        ttk.Button(row, text="Choose image…", command=self.choose).pack(side="left")
        self.info = ttk.Label(row, text="")
        self.info.pack(side="left", padx=10)

    def choose(self):
        path = filedialog.askopenfilename(filetypes=IMG_TYPES)
        if not path:
            return
        try:
            with Image.open(path) as img:
                img.load()
                size, cap = img.size, stego.capacity_bytes(img)
                thumb = img.convert("RGB")
                thumb.thumbnail(PREVIEW_SIZE)
        except Exception as err:
            messagebox.showerror("Error", f"Cannot open image:\n{err}")
            return
        self.path = path
        self._photo = ImageTk.PhotoImage(thumb)
        self.canvas.configure(image=self._photo, text="", width=0, height=0)
        self.info.configure(
            text=f"{os.path.basename(path)}  |  {size[0]}×{size[1]}  |  capacity: {cap:,} bytes")
        if self.on_change:
            self.on_change(cap)


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Steganography – LSB")
        self.minsize(720, 560)
        self.capacity = 0
        self.payload_file = None

        nb = ttk.Notebook(self)
        nb.pack(fill="both", expand=True, padx=10, pady=10)
        self.embed_tab = ttk.Frame(nb, padding=10)
        self.extract_tab = ttk.Frame(nb, padding=10)
        nb.add(self.embed_tab, text="  Hide message  ")
        nb.add(self.extract_tab, text="  Reveal message  ")

        self.status = tk.StringVar(value="Ready")
        ttk.Label(self, textvariable=self.status, relief="sunken", anchor="w").pack(
            fill="x", side="bottom")

        self._build_embed()
        self._build_extract()

    # ------------------------------------------------------------ embed ---
    def _build_embed(self):
        t = self.embed_tab
        self.cover = ImagePicker(t, on_change=self._on_cover)
        self.cover.grid(row=0, column=0, sticky="nsew", padx=(0, 12))

        right = ttk.Frame(t)
        right.grid(row=0, column=1, sticky="nsew")
        t.columnconfigure(1, weight=1)
        t.rowconfigure(0, weight=1)

        ttk.Label(right, text="Message:").pack(anchor="w")
        self.msg = tk.Text(right, height=8, wrap="word")
        self.msg.pack(fill="both", expand=True)
        self.msg.bind("<<Modified>>", self._update_usage)

        frow = ttk.Frame(right)
        frow.pack(fill="x", pady=6)
        ttk.Button(frow, text="Or hide a file…", command=self._pick_payload).pack(side="left")
        ttk.Button(frow, text="Clear", command=self._clear_payload).pack(side="left", padx=6)
        self.file_lbl = ttk.Label(frow, text="")
        self.file_lbl.pack(side="left")

        self.usage = ttk.Label(right, text="")
        self.usage.pack(anchor="w")
        self.bar = ttk.Progressbar(right, maximum=100)
        self.bar.pack(fill="x", pady=(2, 8))

        prow = ttk.Frame(right)
        prow.pack(fill="x")
        ttk.Label(prow, text="Password (optional):").pack(side="left")
        self.e_pw = ttk.Entry(prow, show="•")
        self.e_pw.pack(side="left", fill="x", expand=True, padx=6)

        self.btn_embed = ttk.Button(right, text="Hide & save as PNG…", command=self._do_embed)
        self.btn_embed.pack(fill="x", pady=(12, 0))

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
            self.usage.configure(
                text=f"{used:,} / {self.capacity:,} bytes" + ("  ⚠ too large" if over else ""))
        else:
            self.usage.configure(text=f"{used:,} bytes (choose a cover image)")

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
        self.stego_pick = ImagePicker(t)
        self.stego_pick.grid(row=0, column=0, sticky="nsew", padx=(0, 12))

        right = ttk.Frame(t)
        right.grid(row=0, column=1, sticky="nsew")
        t.columnconfigure(1, weight=1)
        t.rowconfigure(0, weight=1)

        prow = ttk.Frame(right)
        prow.pack(fill="x")
        ttk.Label(prow, text="Password (if any):").pack(side="left")
        self.x_pw = ttk.Entry(prow, show="•")
        self.x_pw.pack(side="left", fill="x", expand=True, padx=6)

        self.btn_extract = ttk.Button(right, text="Reveal", command=self._do_extract)
        self.btn_extract.pack(fill="x", pady=8)

        ttk.Label(right, text="Result:").pack(anchor="w")
        self.result = tk.Text(right, height=10, wrap="word", state="disabled")
        self.result.pack(fill="both", expand=True)
        self.btn_save = ttk.Button(right, text="Save result to file…",
                                   command=self._save_result, state="disabled")
        self.btn_save.pack(fill="x", pady=(6, 0))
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
            self.status.set(f"Saved {len(self._extracted):,} bytes to {path}")

    # ----------------------------------------------------------- helpers ---
    def _run(self, button, busy_text, work, on_success):
        """اجرای کار سنگین در thread تا رابط قفل نشود."""
        button.configure(state="disabled")
        self.status.set(busy_text)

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
            self.status.set("Failed")
            messagebox.showerror("Error", str(err))
        else:
            self.status.set("Done")
            on_success(res)


if __name__ == "__main__":
    App().mainloop()
