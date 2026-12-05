#!/usr/bin/env python3
"""
main.py - رابط اندروید (Kivy) برای stego.py

برای ساخت APK با buildozer استفاده می‌شود. روی دسکتاپ هم قابل اجرا است:
    pip install kivy plyer pillow
    python main.py

همان تم لوگو: قرمز، مشکی، سفید.
"""

import os
import tempfile
import threading
import time

from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.graphics import Color, Line, Rectangle
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.image import Image as KivyImage
from kivy.uix.label import Label
from kivy.uix.popup import Popup
from kivy.uix.progressbar import ProgressBar
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput
from kivy.uix.togglebutton import ToggleButton
from kivy.utils import get_color_from_hex as hexc, platform
from PIL import Image

import stego

RED = hexc("#E10600")
RED_DARK = hexc("#870400")
BLACK = hexc("#000000")
WHITE = hexc("#FFFFFF")
GRAY_LINE = hexc("#CFCFCF")
GRAY_TEXT = hexc("#5A5A5A")

HERE = os.path.dirname(os.path.abspath(__file__))

# پیام‌های فارسی هسته به انگلیسی ترجمه می‌شوند، چون فونت پیش‌فرض Kivy حروف فارسی ندارد.
ERRORS = [
    ("رمز اشتباه", "Wrong password, or the image was modified."),
    ("رمزدار", "This message is password-protected. Enter the password."),
    ("پیدا نشد", "No hidden message found in this image."),
    ("پیام بزرگ", "The message is too large for this image."),
    ("خیلی کوچک", "The image is too small."),
    ("هدر خراب", "The hidden data header is corrupted."),
    ("نامعتبر", "The encrypted data is invalid."),
]


def friendly_error(err: Exception) -> str:
    text = str(err)
    for needle, english in ERRORS:
        if needle in text:
            return english
    return text if text.isascii() else "Something went wrong."


# ------------------------------------------------------------ ذخیره‌سازی ---
def save_to_shared_storage(filename: str, mime: str, data: bytes, folder: str) -> str:
    """روی اندروید در Pictures یا Download ذخیره می‌کند (بدون نیاز به مجوز)؛ روی دسکتاپ در home."""
    if platform != "android":
        out_dir = os.path.join(os.path.expanduser("~"), "Steganography")
        os.makedirs(out_dir, exist_ok=True)
        path = os.path.join(out_dir, filename)
        with open(path, "wb") as fh:
            fh.write(data)
        return path

    from jnius import autoclass

    activity = autoclass("org.kivy.android.PythonActivity").mActivity
    Build = autoclass("android.os.Build$VERSION")
    if Build.SDK_INT >= 29:
        ContentValues = autoclass("android.content.ContentValues")
        MediaStore = autoclass("android.provider.MediaStore")
        values = ContentValues()
        values.put("_display_name", filename)
        values.put("mime_type", mime)
        if folder == "Pictures":
            collection = MediaStore.Images.Media.EXTERNAL_CONTENT_URI
        else:
            collection = MediaStore.Downloads.EXTERNAL_CONTENT_URI
        values.put("relative_path", f"{folder}/Steganography")
        resolver = activity.getContentResolver()
        uri = resolver.insert(collection, values)
        stream = resolver.openOutputStream(uri)
        stream.write(data)
        stream.close()
        return f"{folder}/Steganography/{filename}"

    # اندروید ۹ و قدیمی‌تر: پوشه‌ی اختصاصی برنامه
    base = activity.getExternalFilesDir(None).getAbsolutePath()
    path = os.path.join(base, filename)
    with open(path, "wb") as fh:
        fh.write(data)
    return path


def pick_file(callback, filters=None):
    """انتخاب فایل؛ callback با مسیر (یا None) روی thread اصلی صدا زده می‌شود."""
    from plyer import filechooser

    def done(selection):
        Clock.schedule_once(lambda _dt: callback(selection[0] if selection else None))

    kwargs = {"on_selection": done}
    if filters:
        kwargs["filters"] = filters
    filechooser.open_file(**kwargs)


# ------------------------------------------------------------- ویجت‌ها ---
class RedButton(Button):
    def __init__(self, primary=True, **kw):
        super().__init__(background_normal="", background_down="", background_disabled_normal="",
                         font_size=sp(15), bold=True, size_hint_y=None, height=dp(48), **kw)
        self.primary = primary
        if not primary:  # دکمه‌ی فرعی: لبه‌ی مشکی
            with self.canvas.after:
                Color(*BLACK)
                self._line = Line(rectangle=(self.x, self.y, self.width, self.height), width=1)
            self.bind(pos=self._relayout, size=self._relayout)
        self._paint()
        self.bind(state=lambda *_: self._paint(), disabled=lambda *_: self._paint())

    def _paint(self):
        if self.disabled:
            self.background_color, self.color = GRAY_LINE, WHITE
        elif self.primary:
            self.background_color = RED_DARK if self.state == "down" else RED
            self.color = WHITE
        else:
            self.background_color = BLACK if self.state == "down" else WHITE
            self.color = WHITE if self.state == "down" else BLACK

    def _relayout(self, *_):
        self._line.rectangle = (self.x, self.y, self.width, self.height)


class Field(TextInput):
    """کادر ورودی با لبه‌ی خاکستری که هنگام فوکوس قرمز می‌شود."""

    def __init__(self, **kw):
        kw.setdefault("multiline", False)
        super().__init__(background_normal="", background_active="", background_color=WHITE,
                         foreground_color=BLACK, cursor_color=RED, selection_color=RED[:3] + [0.35],
                         padding=[dp(10), dp(12)], font_size=sp(15), **kw)
        with self.canvas.after:
            self._c = Color(*GRAY_LINE)
            self._l = Line(rectangle=(self.x, self.y, self.width, self.height), width=1)
        self.bind(pos=self._sync, size=self._sync, focus=self._sync)

    def _sync(self, *_):
        self._c.rgba = RED if self.focus else GRAY_LINE
        self._l.rectangle = (self.x, self.y, self.width, self.height)


def heading(text):
    lbl = Label(text=text, color=BLACK, bold=True, font_size=sp(14), halign="left",
                size_hint_y=None, height=dp(24))
    lbl.bind(size=lambda w, s: setattr(w, "text_size", s))
    return lbl


def muted(text=""):
    lbl = Label(text=text, color=GRAY_TEXT, font_size=sp(12), halign="left", valign="top",
                size_hint_y=None, height=dp(20))
    lbl.bind(width=lambda w, v: setattr(w, "text_size", (v, None)))
    lbl.bind(texture_size=lambda w, ts: setattr(w, "height", max(dp(20), ts[1])))
    return lbl


class Preview(BoxLayout):
    """قاب مشکی پیش‌نمایش؛ با لمس آن تصویر انتخاب می‌شود."""

    def __init__(self, on_tap, **kw):
        super().__init__(size_hint_y=None, height=dp(220), **kw)
        with self.canvas.before:
            Color(*BLACK)
            self._bg = Rectangle(pos=self.pos, size=self.size)
        self.bind(pos=lambda *_: setattr(self._bg, "pos", self.pos),
                  size=lambda *_: setattr(self._bg, "size", self.size))
        self.on_tap = on_tap
        self.hint = Label(text="Tap to choose an image", color=WHITE, font_size=sp(15))
        self.img = KivyImage(allow_stretch=True, keep_ratio=True)
        self.add_widget(self.hint)

    def show(self, path):
        self.clear_widgets()
        self.img.source = path
        self.img.reload()
        self.add_widget(self.img)

    def on_touch_up(self, touch):
        if self.collide_point(*touch.pos) and touch.grab_current is None:
            self.on_tap()
            return True
        return super().on_touch_up(touch)


class ImageSection(BoxLayout):
    def __init__(self, on_change=None, **kw):
        super().__init__(orientation="vertical", spacing=dp(6), size_hint_y=None, **kw)
        self.path, self.on_change = None, on_change
        self.preview = Preview(self.choose)
        self.name = heading("")
        self.info = muted("")
        for w in (self.preview, self.name, self.info,
                  RedButton(text="Choose image…", primary=False, on_release=lambda *_: self.choose())):
            self.add_widget(w)
        self.bind(minimum_height=self.setter("height"))
        self.height = dp(330)

    def choose(self):
        pick_file(self._picked, filters=[["Images", "*.png", "*.jpg", "*.jpeg", "*.bmp", "*.gif"]])

    def _picked(self, path):
        if not path:
            return
        try:
            with Image.open(path) as img:
                img.load()
                size, cap = img.size, stego.capacity_bytes(img)
        except Exception as err:  # noqa: BLE001
            return self.on_error(f"Cannot open image: {err}")
        self.path = path
        self.preview.show(path)
        self.name.text = os.path.basename(path)
        self.info.text = f"{size[0]}×{size[1]} px  -  capacity {cap:,} bytes"
        if self.on_change:
            self.on_change(cap)

    on_error = staticmethod(lambda msg: None)


# --------------------------------------------------------------- برنامه ---
class StegoApp(App):
    title = "Steganography"
    icon = os.path.join("assets", "logo.png")

    def build(self):
        Window.clearcolor = WHITE
        self.capacity = 0
        self.payload_path = None
        self.extracted = None

        root = BoxLayout(orientation="vertical")
        root.add_widget(self._header())
        root.add_widget(self._tabs())
        self.body = BoxLayout()
        root.add_widget(self.body)
        self.status = Label(text="Ready", color=WHITE, font_size=sp(12), size_hint_y=None,
                            height=dp(30), halign="left")
        self.status.bind(size=lambda w, s: setattr(w, "text_size", (s[0] - dp(24), s[1])))
        with self.status.canvas.before:
            self._status_color = Color(*BLACK)
            self._status_rect = Rectangle(pos=self.status.pos, size=self.status.size)
        self.status.bind(pos=lambda *_: setattr(self._status_rect, "pos", self.status.pos),
                         size=lambda *_: setattr(self._status_rect, "size", self.status.size))
        root.add_widget(self.status)

        self.hide_view = self._build_hide()
        self.reveal_view = self._build_reveal()
        self._show(self.hide_view)
        return root

    # ----------------------------------------------------------- chrome ---
    def _header(self):
        box = BoxLayout(size_hint_y=None, height=dp(72), padding=[dp(14), dp(10)], spacing=dp(12))
        with box.canvas.before:
            Color(*BLACK)
            bg = Rectangle(pos=box.pos, size=box.size)
            Color(*RED)
            bar = Rectangle(pos=box.pos, size=(box.width, dp(4)))
        box.bind(pos=lambda *_: (setattr(bg, "pos", box.pos), setattr(bar, "pos", box.pos)),
                 size=lambda *_: (setattr(bg, "size", box.size),
                                  setattr(bar, "size", (box.width, dp(4)))))
        logo = os.path.join(HERE, "assets", "logo.png")
        if os.path.exists(logo):
            box.add_widget(KivyImage(source=logo, size_hint_x=None, width=dp(48)))
        col = BoxLayout(orientation="vertical")
        for text, size, bold, color in (("Steganography", 19, True, WHITE),
                                        ("Hide text or files inside an image", 11, False, hexc("#D9D9D9"))):
            lbl = Label(text=text, bold=bold, font_size=sp(size), color=color, halign="left")
            lbl.bind(size=lambda w, s: setattr(w, "text_size", s))
            col.add_widget(lbl)
        box.add_widget(col)
        return box

    def _tabs(self):
        row = BoxLayout(size_hint_y=None, height=dp(46))
        self.tab_hide = self._tab("Hide message", True, lambda: self._show(self.hide_view))
        self.tab_reveal = self._tab("Reveal message", False, lambda: self._show(self.reveal_view))
        row.add_widget(self.tab_hide)
        row.add_widget(self.tab_reveal)
        return row

    def _tab(self, text, down, cb):
        t = ToggleButton(text=text, group="tabs", allow_no_selection=False,
                         state="down" if down else "normal", background_normal="",
                         background_down="", bold=True, font_size=sp(14))

        def paint(*_):
            t.background_color = RED if t.state == "down" else WHITE
            t.color = WHITE if t.state == "down" else BLACK

        t.bind(state=paint)
        t.bind(on_release=lambda *_: cb())
        paint()
        return t

    def _show(self, view):
        self.body.clear_widgets()
        self.body.add_widget(view)

    def set_status(self, text, error=False):
        self.status.text = "  " + text
        self._status_color.rgba = RED if error else BLACK

    def popup(self, title, msg):
        lbl = Label(text=msg, color=BLACK, font_size=sp(14), halign="center")
        lbl.bind(width=lambda w, v: setattr(w, "text_size", (v - dp(20), None)))
        Popup(title=title, content=lbl, size_hint=(0.85, 0.35), background="",
              background_color=WHITE, title_color=BLACK, separator_color=RED).open()

    # ------------------------------------------------------------- hide ---
    def _scroll(self, content):
        content.size_hint_y = None
        content.bind(minimum_height=content.setter("height"))
        sv = ScrollView(do_scroll_x=False)
        sv.add_widget(content)
        return sv

    def _build_hide(self):
        col = BoxLayout(orientation="vertical", spacing=dp(10), padding=dp(16), size_hint_y=None)
        self.cover = ImageSection(on_change=self._on_cover)
        self.cover.on_error = lambda m: self.set_status(m, True)
        col.add_widget(self.cover)

        col.add_widget(heading("Message"))
        self.msg = Field(multiline=True, size_hint_y=None, height=dp(130))
        self.msg.bind(text=lambda *_: self._update_usage())
        col.add_widget(self.msg)

        row = BoxLayout(size_hint_y=None, height=dp(48), spacing=dp(8))
        row.add_widget(RedButton(text="Or hide a file…", primary=False, on_release=lambda *_: self._pick_payload()))
        row.add_widget(RedButton(text="Clear", primary=False, size_hint_x=0.4,
                                 on_release=lambda *_: self._clear_payload()))
        col.add_widget(row)
        self.file_lbl = muted("")
        col.add_widget(self.file_lbl)

        self.usage = muted("0 bytes (choose a cover image)")
        col.add_widget(self.usage)
        self.bar = ProgressBar(max=100, size_hint_y=None, height=dp(8))
        col.add_widget(self.bar)

        col.add_widget(heading("Password (optional)"))
        self.pw = Field(password=True)
        self.pw.size_hint_y, self.pw.height = None, dp(46)
        col.add_widget(self.pw)

        self.btn_hide = RedButton(text="Hide & save as PNG", on_release=lambda *_: self._do_embed())
        col.add_widget(self.btn_hide)
        return self._scroll(col)

    def _on_cover(self, cap):
        self.capacity = cap
        self._update_usage()

    def _used(self):
        if self.payload_path:
            return os.path.getsize(self.payload_path)
        return len(self.msg.text.encode("utf-8"))

    def _update_usage(self):
        used = self._used()
        if self.capacity:
            self.bar.value = min(used / self.capacity * 100, 100)
            over = used > self.capacity
            self.usage.text = f"{used:,} / {self.capacity:,} bytes" + ("  - too large" if over else "")
            self.usage.color = RED if over else GRAY_TEXT
        else:
            self.usage.text = f"{used:,} bytes (choose a cover image)"

    def _pick_payload(self):
        def got(path):
            if path:
                self.payload_path = path
                self.file_lbl.text = os.path.basename(path)
                self.msg.disabled = True
                self._update_usage()
        pick_file(got)

    def _clear_payload(self):
        self.payload_path = None
        self.file_lbl.text = ""
        self.msg.disabled = False
        self._update_usage()

    def _do_embed(self):
        if not self.cover.path:
            return self.popup("Missing", "Choose a cover image first.")
        if self.payload_path:
            with open(self.payload_path, "rb") as fh:
                data = fh.read()
        else:
            data = self.msg.text.encode("utf-8")
        if not data:
            return self.popup("Missing", "Enter a message or choose a file.")
        cover, pw = self.cover.path, self.pw.text or None

        def work():
            tmp = os.path.join(tempfile.gettempdir(), "stego_out.png")
            used, cap = stego.embed(cover, tmp, data, pw)
            with open(tmp, "rb") as fh:
                png = fh.read()
            os.remove(tmp)
            name = time.strftime("stego_%Y%m%d_%H%M%S.png")
            where = save_to_shared_storage(name, "image/png", png, "Pictures")
            return f"Saved to {where}\nUsed {used:,} of {cap:,} bytes."

        self._run(self.btn_hide, "Embedding…", work, lambda msg: self.popup("Done", msg))

    # ----------------------------------------------------------- reveal ---
    def _build_reveal(self):
        col = BoxLayout(orientation="vertical", spacing=dp(10), padding=dp(16), size_hint_y=None)
        self.stego_img = ImageSection()
        self.stego_img.on_error = lambda m: self.set_status(m, True)
        col.add_widget(self.stego_img)

        col.add_widget(heading("Password (if any)"))
        self.x_pw = Field(password=True)
        self.x_pw.size_hint_y, self.x_pw.height = None, dp(46)
        col.add_widget(self.x_pw)

        self.btn_reveal = RedButton(text="Reveal", on_release=lambda *_: self._do_extract())
        col.add_widget(self.btn_reveal)

        col.add_widget(heading("Result"))
        self.result = Field(multiline=True, readonly=True, size_hint_y=None, height=dp(160))
        col.add_widget(self.result)
        self.btn_save = RedButton(text="Save result to file", primary=False, disabled=True,
                                  on_release=lambda *_: self._save_result())
        col.add_widget(self.btn_save)
        return self._scroll(col)

    def _show_result(self, data: bytes):
        self.extracted = data
        self.btn_save.disabled = False
        try:
            self.result.text = data.decode("utf-8")
        except UnicodeDecodeError:
            self.result.text = f"[Binary data, {len(data):,} bytes - use 'Save result to file']"

    def _do_extract(self):
        if not self.stego_img.path:
            return self.popup("Missing", "Choose an image first.")
        path, pw = self.stego_img.path, self.x_pw.text or None
        self._run(self.btn_reveal, "Extracting…", lambda: stego.extract(path, pw), self._show_result)

    def _save_result(self):
        if self.extracted is None:
            return
        try:
            name = time.strftime("stego_result_%Y%m%d_%H%M%S")
            where = save_to_shared_storage(name, "application/octet-stream", self.extracted, "Download")
            self.set_status(f"Saved {len(self.extracted):,} bytes to {where}")
        except Exception as err:  # noqa: BLE001
            self.set_status(friendly_error(err), True)

    # ---------------------------------------------------------- helpers ---
    def _run(self, button, busy, work, on_success):
        """کار سنگین در thread جدا تا رابط قفل نشود."""
        button.disabled = True
        self.set_status(busy)

        def task():
            try:
                res, err = work(), None
            except Exception as e:  # noqa: BLE001
                res, err = None, e
            Clock.schedule_once(lambda _dt: self._finish(button, on_success, res, err))

        threading.Thread(target=task, daemon=True).start()

    def _finish(self, button, on_success, res, err):
        button.disabled = False
        if err:
            msg = friendly_error(err)
            self.set_status("Failed", True)
            self.popup("Error", msg)
        else:
            self.set_status("Done")
            on_success(res)


if __name__ == "__main__":
    StegoApp().run()
