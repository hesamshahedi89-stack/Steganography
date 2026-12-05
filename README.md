# Stego – پنهان‌نگاری در تصویر با پایتون

پنهان کردن **متن یا هر فایل دلخواه** داخل یک تصویر با روش **LSB** (کم‌ارزش‌ترین بیت)، همراه با رمزگذاری اختیاری.
پروژه یک رابط گرافیکی و یک ابزار خط فرمان دارد و روی **ویندوز** و **لینوکس** اجرا می‌شود.


---

## فهرست

1. [روش کار](#روش-کار)
2. [ساختار پروژه](#ساختار-پروژه)
3. [اجرا روی ویندوز](#اجرا-روی-ویندوز)
4. [اجرا روی لینوکس (Ubuntu / Zorin / Debian)](#اجرا-روی-لینوکس)
5. [استفاده از رابط گرافیکی](#استفاده-از-رابط-گرافیکی)
6. [استفاده از خط فرمان](#استفاده-از-خط-فرمان)
7. [ساخت فایل اجرایی (.exe و لینوکس)](#ساخت-فایل-اجرایی)
8. [تست](#تست)
9. [نکات مهم و محدودیت‌ها](#نکات-مهم-و-محدودیت‌ها)
10. [رفع مشکلات رایج](#رفع-مشکلات-رایج)

---

## روش کار

هر پیکسل تصویر سه کانال رنگی (R, G, B) دارد و هر کانال یک عدد ۰ تا ۲۵۵ است. بیت آخر (کم‌ارزش‌ترین بیت) هر کانال با
یک بیت از پیام جایگزین می‌شود. این تغییر حداکثر یک واحد در رنگ ایجاد می‌کند و برای چشم انسان نامحسوس است.

ساختار داده‌ی پنهان‌شده:

    [MAGIC "STG1" – 4 بایت][FLAGS – 1 بایت][طول – 4 بایت][داده]

اگر رمز داده شود، داده شامل `salt` (۱۶ بایت) + متن رمزشده + `HMAC-SHA256` (۳۲ بایت) است. کلیدها با
PBKDF2-SHA256 (۲۰۰ هزار تکرار) از رمز ساخته می‌شوند. با رمز اشتباه یا تصویر دستکاری‌شده، استخراج با خطا متوقف می‌شود.

**ظرفیت تصویر** = `عرض × ارتفاع × ۳ ÷ ۸` بایت (منهای ۹ بایت هدر).
برای مثال یک تصویر ۱۰۸۰×۱۹۲۰ حدود ۷۷۷ کیلوبایت داده جا می‌دهد.

---

## ساختار پروژه

    stego_project/
    ├── stego.py            # هسته: پنهان‌سازی، استخراج، رمزنگاری + خط فرمان
    ├── gui.py              # رابط گرافیکی (Tkinter) با تم لوگو
    ├── assets/             # لوگو (logo.png, logo.ico, logo.svg)
    ├── main.py             # رابط اندروید (Kivy) برای ساخت APK
    ├── buildozer.spec      # تنظیمات ساخت APK
    ├── packaging/build_deb.sh   # ساخت بسته‌ی .deb
    ├── test_stego.py       # تست‌های خودکار
    ├── requirements.txt    # وابستگی‌ها (Pillow)
    └── .github/workflows/build.yml   # ساخت خودکار فایل اجرایی (اختیاری)

---

## اجرا روی ویندوز

### ۱) نصب پایتون
از [python.org](https://www.python.org/downloads/) پایتون ۳.۱۰ یا بالاتر را نصب کنید.
در صفحه‌ی اول نصب، تیک **Add python.exe to PATH** را حتماً بزنید. Tkinter همراه پایتون نصب می‌شود.

### ۲) ساخت محیط مجازی و نصب وابستگی
در پوشه‌ی پروژه، PowerShell یا CMD را باز کنید:

```powershell
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

اگر PowerShell اجازه‌ی فعال‌سازی نداد، یک بار این را بزنید و دوباره تلاش کنید:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

### ۳) اجرا
```powershell
python gui.py
```

دفعه‌های بعد فقط این دو خط کافی است:

```powershell
venv\Scripts\activate
python gui.py
```

برای خروج از محیط مجازی: `deactivate`

---

## اجرا روی لینوکس

دستورها برای Ubuntu، Zorin OS، Linux Mint و Debian هستند.

### ۱) نصب پیش‌نیازهای سیستمی (یک بار)
```bash
sudo apt update
sudo apt install -y python3 python3-venv python3-pip python3-tk
```
بسته‌ی `python3-tk` را فقط با `apt` می‌توان نصب کرد. با `pip` نصب نمی‌شود.

### ۲) ساخت محیط مجازی و نصب وابستگی
```bash
cd ~/stego_project
/usr/bin/python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```
عمداً `/usr/bin/python3` نوشته شده تا venv با پایتون سیستمی ساخته شود (نه conda یا pyenv). در غیر این
صورت ممکن است خطای `No module named 'tkinter'` بگیرید.

### ۳) اجرا
```bash
python gui.py
```

دفعه‌های بعد:
```bash
cd ~/stego_project
source venv/bin/activate
python gui.py
```

برای خروج از محیط مجازی: `deactivate`

> پس از فعال‌سازی venv همیشه با `python` اجرا کنید، نه `python3.13` یا مسیر دیگر.

---

## استفاده از رابط گرافیکی

برنامه دو تب دارد.

### تب Hide message (پنهان کردن)
1. روی **Choose image…** بزنید و تصویر اصلی را انتخاب کنید. پیش‌نمایش، ابعاد و ظرفیت نمایش داده می‌شود.
2. متن پیام را در کادر بنویسید، **یا** با **Or hide a file…** یک فایل انتخاب کنید.
3. نوار پیشرفت نشان می‌دهد چقدر از ظرفیت تصویر پر شده است. اگر پیام بزرگ باشد، هشدار می‌دهد.
4. در صورت نیاز یک رمز وارد کنید (اختیاری).
5. روی **Hide & save as PNG…** بزنید و محل ذخیره را انتخاب کنید.

### تب Reveal message (استخراج)
1. تصویر حاوی پیام را انتخاب کنید.
2. اگر پیام رمزدار است، رمز را وارد کنید.
3. روی **Reveal** بزنید. متن در کادر نتیجه نمایش داده می‌شود.
4. برای داده‌ی باینری یا فایل پنهان‌شده، از **Save result to file…** استفاده کنید.

> برچسب‌های رابط انگلیسی هستند، چون Tkinter نمایش درست فارسی راست‌به‌چپ را در ویندوز و لینوکس پشتیبانی نمی‌کند.
> پیام‌های فارسی ذخیره و استخراج می‌شوند، ولی نمایش‌شان در کادر ممکن است از نظر اتصال حروف کامل نباشد.

---

## استفاده از خط فرمان

(در ویندوز `python` و در لینوکس هم `python` را داخل venv بزنید.)

```bash
# دیدن ظرفیت تصویر
python stego.py capacity photo.png

# پنهان کردن متن
python stego.py embed photo.png secret.png -m "این یک پیام مخفی است"

# پنهان کردن متن با رمز (بدون مقدار بعد از -p: رمز به‌صورت تعاملی پرسیده می‌شود)
python stego.py embed photo.png secret.png -m "متن" -p

# پنهان کردن یک فایل
python stego.py embed photo.png secret.png -f notes.pdf

# استخراج متن
python stego.py extract secret.png

# استخراج با رمز
python stego.py extract secret.png -p

# استخراج و ذخیره در فایل
python stego.py extract secret.png -o notes.pdf
```

---

## ساخت فایل اجرایی

با [PyInstaller](https://pyinstaller.org) می‌توانید برنامه را بدون نیاز به نصب پایتون روی سیستم مقصد اجرا کنید.
فایل خروجی فقط برای همان سیستم‌عاملی ساخته می‌شود که روی آن ساخته‌اید.

### ویندوز (.exe)
```powershell
venv\Scripts\activate
pip install pyinstaller
pyinstaller --onefile --windowed --name stego-gui --icon assets\logo.ico --add-data "assets;assets" gui.py
```
خروجی: `dist\stego-gui.exe`

### لینوکس
```bash
source venv/bin/activate
pip install pyinstaller
pyinstaller --onefile --windowed --name stego-gui --add-data "assets:assets" gui.py
chmod +x dist/stego-gui
./dist/stego-gui
```
خروجی: `dist/stego-gui`

برای نسخه‌ی خط فرمان، `--windowed` را حذف کنید و `stego.py` را بدهید:
```bash
pyinstaller --onefile --name stego-cli stego.py
```

### ساخت خودکار با GitHub Actions
اگر روی هر دو سیستم‌عامل دسترسی ندارید، پروژه را در GitHub بگذارید. فایل
`.github/workflows/build.yml` با هر push (یا اجرای دستی) هم `.exe` و هم نسخه‌ی لینوکس را می‌سازد.
خروجی‌ها را از تب **Actions** و بخش **Artifacts** دانلود کنید.

> اگر در `build.yml` بخش `android` وجود دارد و نسخه‌ی اندروید را نمی‌خواهید، آن job را پاک کنید.

### خروجی‌های .deb و .apk در GitHub

با **Publish** کردن یک Release، workflow چهار فایل می‌سازد و به همان Release اضافه می‌کند:

| فایل | توضیح |
|---|---|
| `Steganography.exe` | ویندوز |
| `Steganography` | فایل اجرایی لینوکس (PyInstaller) |
| `steganography_<نسخه>_all.deb` | بسته‌ی Ubuntu / Zorin / Debian |
| `Steganography.apk` | اندروید (نسخه‌ی debug، امضای آزمایشی) |

نام برچسب (tag) باید مثل `v1.0.0` باشد تا نسخه‌ی `.deb` درست ثبت شود. بدون Release هم می‌توانید از تب
**Actions ← Build and Release ← Run workflow** اجرا کنید و خروجی‌ها را از بخش Artifacts بردارید.

**نصب `.deb`:**
```bash
sudo apt install ./steganography_1.0.0_all.deb
steganography          # رابط گرافیکی (یا از منوی برنامه‌ها)
steganography-cli --help   # خط فرمان
```
وابستگی‌ها (`python3-tk`، `python3-pil`) خودکار نصب می‌شوند.

**نصب `.apk`:** فایل را روی گوشی بریزید و نصب از «منبع ناشناس» را برای مدیر فایل فعال کنید.
خروجی تصویر در `Pictures/Steganography` و فایل استخراج‌شده در `Download/Steganography` ذخیره می‌شود.
رابط اندروید جدا از رابط دسکتاپ است (Kivy)، چون Tkinter روی اندروید اجرا نمی‌شود؛ هسته‌ی `stego.py` همان است.
فونت پیش‌فرض Kivy حروف فارسی ندارد، پس پیام فارسی ذخیره و استخراج می‌شود ولی در رابط اندروید درست نمایش داده نمی‌شود.
پنهان‌سازی در تصویرهای چندمگاپیکسلی روی گوشی ممکن است چند دقیقه طول بکشد.

برای ساخت محلی: `bash packaging/build_deb.sh 1.0.0` و `buildozer android debug`.

---

## تست

```bash
python -m unittest -v
```
تست‌ها رفت‌وبرگشت متن یونیکد و داده‌ی باینری، رمز درست و اشتباه، نبود پیام، پیام بیش از ظرفیت،
و این‌که هر بایت پیکسل حداکثر یک واحد تغییر می‌کند را بررسی می‌کنند.

---

## نکات مهم و محدودیت‌ها

- **خروجی باید PNG باشد.** JPEG داده را فشرده می‌کند و بیت‌های پنهان از بین می‌روند. ذخیره‌ی مجدد تصویر با
  برنامه‌ی ویرایش یا فرستادن آن از پیام‌رسان‌هایی که تصویر را فشرده می‌کنند (مثلاً تلگرام به‌صورت Photo)
  پیام را نابود می‌کند. تصویر را به‌صورت **فایل** بفرستید.
- تصویر ورودی می‌تواند JPEG یا BMP هم باشد، ولی خروجی همیشه PNG است.
- رمزنگاری فقط با کتابخانه‌ی استاندارد پایتون پیاده شده و برای آموزش مناسب است. برای امنیت جدی، پیام را
  قبلاً با `cryptography` (AES-GCM) رمز کنید.
- LSB در برابر **تحلیل آماری (steganalysis)** مقاوم نیست. هدف پروژه یادگیری است، نه پنهان‌کاری حرفه‌ای.
- روی تصاویر خیلی بزرگ یا فایل‌های حجیم، پنهان‌سازی چند ثانیه طول می‌کشد. رابط گرافیکی در این مدت قفل نمی‌شود.

---

## رفع مشکلات رایج

| خطا | علت و راه‌حل |
|---|---|
| `No module named 'tkinter'` (لینوکس) | `sudo apt install python3-tk` را بزنید. اگر venv از قبل ساخته شده، آن را پاک (`rm -rf venv`) و با `/usr/bin/python3 -m venv venv` دوباره بسازید. |
| `ImportError: cannot import name '_imaging'` | پایتونی که اجرا می‌کنید با Pillow سیستمی سازگار نیست. venv را فعال کنید و با `python gui.py` اجرا کنید، نه `python3.13` و مشابه. |
| `ensurepip is not available` | `sudo apt install python3-venv` را بزنید. |
| `python` در ویندوز شناخته نمی‌شود | پایتون را دوباره نصب کنید و تیک **Add python.exe to PATH** را بزنید. |
| PowerShell فعال‌سازی venv را رد می‌کند | `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` را یک بار اجرا کنید. |
| `پیام مخفی‌ای در این تصویر پیدا نشد` | تصویر فشرده یا ذخیره‌ی مجدد شده، یا اصلاً پیامی در آن نبوده است. |
| `رمز اشتباه است یا داده دستکاری شده` | رمز را دوباره بررسی کنید. اگر درست است، تصویر تغییر کرده است. |
| `پیام بزرگ است` | تصویری با ابعاد بزرگ‌تر انتخاب کنید یا پیام را کوتاه کنید. |
| هشدار آنتی‌ویروس روی `.exe` | فایل‌های ساخته‌شده با PyInstaller گاهی به‌اشتباه مشکوک علامت می‌خورند. هشدار الکی است. |
