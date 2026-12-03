import os
import random
import tempfile
import unittest

from PIL import Image

import stego


class StegoTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.cover = os.path.join(self.tmp.name, "cover.png")
        self.out = os.path.join(self.tmp.name, "out.png")
        rnd = random.Random(1)
        img = Image.new("RGB", (120, 120))
        img.putdata([(rnd.randrange(256), rnd.randrange(256), rnd.randrange(256))
                     for _ in range(120 * 120)])
        img.save(self.cover)

    def tearDown(self):
        self.tmp.cleanup()

    def test_plain_roundtrip_unicode(self):
        msg = "سلام دنیا 🌍".encode("utf-8")
        stego.embed(self.cover, self.out, msg)
        self.assertEqual(stego.extract(self.out), msg)

    def test_binary_roundtrip(self):
        data = os.urandom(1000)
        stego.embed(self.cover, self.out, data)
        self.assertEqual(stego.extract(self.out), data)

    def test_encrypted_roundtrip(self):
        stego.embed(self.cover, self.out, b"secret", password="pw123")
        self.assertEqual(stego.extract(self.out, "pw123"), b"secret")

    def test_wrong_password(self):
        stego.embed(self.cover, self.out, b"secret", password="pw123")
        with self.assertRaises(stego.StegoError):
            stego.extract(self.out, "wrong")

    def test_missing_password(self):
        stego.embed(self.cover, self.out, b"secret", password="pw123")
        with self.assertRaises(stego.StegoError):
            stego.extract(self.out)

    def test_no_message(self):
        with self.assertRaises(stego.StegoError):
            stego.extract(self.cover)

    def test_too_large(self):
        with self.assertRaises(stego.StegoError):
            stego.embed(self.cover, self.out, os.urandom(10_000))

    def test_pixels_change_by_at_most_one(self):
        stego.embed(self.cover, self.out, b"hello world")
        a = Image.open(self.cover).convert("RGB").tobytes()
        b = Image.open(self.out).convert("RGB").tobytes()
        self.assertTrue(all(abs(x - y) <= 1 for x, y in zip(a, b)))


if __name__ == "__main__":
    unittest.main()
