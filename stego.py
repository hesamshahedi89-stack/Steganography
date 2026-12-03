#!/usr/bin/env python3
"""
stego.py - پنهان‌نگاری (Steganography) در تصویر با روش LSB

پیام در کم‌ارزش‌ترین بیت (LSB) کانال‌های R، G و B پیکسل‌ها مخفی می‌شود.
تغییر ایجادشده برای چشم انسان نامحسوس است.

ساختار داده‌ی مخفی‌شده:
    [MAGIC 4B][FLAGS 1B][LEN 4B][PAYLOAD]
    اگر رمز داده شده باشد، PAYLOAD = salt(16B) + ciphertext + hmac(32B)

نکته: خروجی حتماً باید فرمت بدون‌افت (PNG) باشد؛ JPEG بیت‌ها را خراب می‌کند.
"""

import argparse
import getpass
import hashlib
import hmac
import os
import struct
import sys

from PIL import Image

MAGIC = b"STG1"
FLAG_ENCRYPTED = 0x01
HEADER_FMT = ">4sBI"  # magic, flags, length
HEADER_SIZE = struct.calcsize(HEADER_FMT)
SALT_SIZE = 16
TAG_SIZE = 32
PBKDF2_ROUNDS = 200_000


class StegoError(Exception):
    pass


# ---------------------------------------------------------------- crypto ---
def _derive_keys(password: str, salt: bytes) -> tuple[bytes, bytes]:
    material = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, PBKDF2_ROUNDS, dklen=64
    )
    return material[:32], material[32:]  # enc_key, mac_key


def _keystream_xor(data: bytes, key: bytes) -> bytes:
    out = bytearray(len(data))
    for block, offset in enumerate(range(0, len(data), 32)):
        pad = hashlib.sha256(key + block.to_bytes(8, "big")).digest()
        chunk = data[offset : offset + 32]
        for i, b in enumerate(chunk):
            out[offset + i] = b ^ pad[i]
    return bytes(out)


def encrypt(data: bytes, password: str) -> bytes:
    salt = os.urandom(SALT_SIZE)
    enc_key, mac_key = _derive_keys(password, salt)
    cipher = _keystream_xor(data, enc_key)
    tag = hmac.new(mac_key, salt + cipher, hashlib.sha256).digest()
    return salt + cipher + tag


def decrypt(blob: bytes, password: str) -> bytes:
    if len(blob) < SALT_SIZE + TAG_SIZE:
        raise StegoError("داده‌ی رمزشده نامعتبر است.")
    salt, cipher, tag = blob[:SALT_SIZE], blob[SALT_SIZE:-TAG_SIZE], blob[-TAG_SIZE:]
    enc_key, mac_key = _derive_keys(password, salt)
    expected = hmac.new(mac_key, salt + cipher, hashlib.sha256).digest()
    if not hmac.compare_digest(tag, expected):
        raise StegoError("رمز اشتباه است یا داده دستکاری شده.")
    return _keystream_xor(cipher, enc_key)


# ------------------------------------------------------------------- LSB ---
def capacity_bytes(img: Image.Image) -> int:
    """حداکثر تعداد بایت قابل پنهان‌سازی (بدون هدر)."""
    w, h = img.size
    return max((w * h * 3) // 8 - HEADER_SIZE, 0)


def _bytes_to_bits(data: bytes):
    for byte in data:
        for i in range(7, -1, -1):
            yield (byte >> i) & 1


def embed(cover_path: str, out_path: str, message: bytes, password: str | None = None):
    if not out_path.lower().endswith(".png"):
        raise StegoError("فایل خروجی باید PNG باشد (فرمت بدون افت).")

    img = Image.open(cover_path).convert("RGB")
    payload = encrypt(message, password) if password else message
    flags = FLAG_ENCRYPTED if password else 0
    blob = struct.pack(HEADER_FMT, MAGIC, flags, len(payload)) + payload

    cap = capacity_bytes(img) + HEADER_SIZE
    if len(blob) > cap:
        raise StegoError(
            f"پیام بزرگ است: {len(blob)} بایت لازم، ظرفیت تصویر {cap} بایت."
        )

    flat = bytearray(img.tobytes())
    for idx, bit in enumerate(_bytes_to_bits(blob)):
        flat[idx] = (flat[idx] & 0xFE) | bit

    Image.frombytes("RGB", img.size, bytes(flat)).save(out_path, format="PNG")
    return len(blob), cap


def _read_bytes(flat: bytes, start_byte: int, count: int) -> bytes:
    out = bytearray()
    for n in range(count):
        base = (start_byte + n) * 8
        val = 0
        for i in range(8):
            val = (val << 1) | (flat[base + i] & 1)
        out.append(val)
    return bytes(out)


def extract(stego_path: str, password: str | None = None) -> bytes:
    img = Image.open(stego_path).convert("RGB")
    flat = img.tobytes()
    total_bytes = len(flat) // 8
    if total_bytes < HEADER_SIZE:
        raise StegoError("تصویر برای حمل داده خیلی کوچک است.")

    magic, flags, length = struct.unpack(HEADER_FMT, _read_bytes(flat, 0, HEADER_SIZE))
    if magic != MAGIC:
        raise StegoError("پیام مخفی‌ای در این تصویر پیدا نشد.")
    if length > total_bytes - HEADER_SIZE:
        raise StegoError("هدر خراب است.")

    payload = _read_bytes(flat, HEADER_SIZE, length)
    if flags & FLAG_ENCRYPTED:
        if not password:
            raise StegoError("این پیام رمزدار است؛ رمز را وارد کنید (-p).")
        return decrypt(payload, password)
    return payload


# ------------------------------------------------------------------- CLI ---
def _get_password(args) -> str | None:
    if args.password is not None:
        return args.password or getpass.getpass("رمز: ")
    return None


def main():
    p = argparse.ArgumentParser(description="پنهان‌نگاری LSB در تصاویر")
    sub = p.add_subparsers(dest="cmd", required=True)

    e = sub.add_parser("embed", help="پنهان کردن پیام در تصویر")
    e.add_argument("cover", help="تصویر اصلی")
    e.add_argument("output", help="تصویر خروجی (PNG)")
    g = e.add_mutually_exclusive_group(required=True)
    g.add_argument("-m", "--message", help="متن پیام")
    g.add_argument("-f", "--file", help="فایلی که باید پنهان شود")
    e.add_argument("-p", "--password", nargs="?", const="", default=None,
                   help="رمز (بدون مقدار = پرسیدن تعاملی)")

    x = sub.add_parser("extract", help="استخراج پیام از تصویر")
    x.add_argument("stego", help="تصویر حاوی پیام")
    x.add_argument("-o", "--output", help="ذخیره در فایل (پیش‌فرض: چاپ متن)")
    x.add_argument("-p", "--password", nargs="?", const="", default=None)

    c = sub.add_parser("capacity", help="نمایش ظرفیت تصویر")
    c.add_argument("image")

    args = p.parse_args()
    try:
        if args.cmd == "embed":
            if args.message is not None:
                data = args.message.encode("utf-8")
            else:
                with open(args.file, "rb") as fh:
                    data = fh.read()
            used, cap = embed(args.cover, args.output, data, _get_password(args))
            print(f"✔ انجام شد: {used} از {cap} بایت ظرفیت استفاده شد → {args.output}")

        elif args.cmd == "extract":
            data = extract(args.stego, _get_password(args))
            if args.output:
                with open(args.output, "wb") as fh:
                    fh.write(data)
                print(f"✔ {len(data)} بایت در {args.output} ذخیره شد.")
            else:
                try:
                    print(data.decode("utf-8"))
                except UnicodeDecodeError:
                    sys.exit("داده متنی نیست؛ از گزینه‌ی -o برای ذخیره در فایل استفاده کنید.")

        elif args.cmd == "capacity":
            with Image.open(args.image) as img:
                print(f"ظرفیت: {capacity_bytes(img)} بایت ({img.size[0]}x{img.size[1]})")

    except (StegoError, OSError) as err:
        sys.exit(f"خطا: {err}")


if __name__ == "__main__":
    main()
