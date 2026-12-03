# پروژه‌ی Steganography با پایتون

پنهان کردن متن یا فایل داخل تصویر با روش **LSB** (کم‌ارزش‌ترین بیت). رمزگذاری اختیاری با رمز عبور.

## نصب
    pip install -r requirements.txt

## استفاده
    # ظرفیت تصویر
    python stego.py capacity photo.png

    # پنهان کردن متن
    python stego.py embed photo.png secret.png -m "سلام، این یک پیام مخفی است"

    # پنهان کردن با رمز (بدون مقدار بعد از -p = پرسیدن تعاملی)
    python stego.py embed photo.png secret.png -m "متن" -p

    # پنهان کردن یک فایل
    python stego.py embed photo.png secret.png -f notes.pdf

    # استخراج
    python stego.py extract secret.png
    python stego.py extract secret.png -p
    python stego.py extract secret.png -o notes.pdf

## تست
    python -m unittest -v

## نکات
- خروجی باید PNG باشد. ذخیره‌ی دوباره یا ارسال از پیام‌رسان‌هایی که فشرده‌سازی می‌کنند پیام را از بین می‌برد.
- ظرفیت = (عرض × ارتفاع × ۳) / ۸ بایت.
- رمزنگاری با کتابخانه‌ی استاندارد پیاده شده (PBKDF2 + جریان‌کلید SHA-256 + HMAC) و برای آموزش مناسب است؛
  برای امنیت جدی، پیام را قبلاً با `cryptography` (AES-GCM) رمز کنید.
- LSB در برابر تحلیل آماری (steganalysis) مقاوم نیست؛ هدف این پروژه یادگیری است.
