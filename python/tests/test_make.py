import unittest

import qrcode
import zxingcpp
import imprintqr as qr


class MakeTests(unittest.TestCase):
    def test_plain(self):
        opts = dict(version=3, box_size=7, border=2, mask_pattern=5)
        expected = qrcode.make("123456", **opts)
        actual = qr.make("123456", **opts)
        self.assertIs(type(actual), type(expected))
        self.assertEqual(actual.size, expected.size)
        self.assertEqual(actual.tobytes(), expected.tobytes())

    def test_lettered(self):
        data = "https://example.com"
        opts = dict(
            imprint=["HELLO", "WORLD"],
            colors=["#0054a4", "#f58220"],
            background="lines",
            profile="fast",
        )
        image = qr.make(data, box_size=8, border=6, **opts)
        expected = qr.generate(data, **opts).render(8, 6)
        self.assertEqual(image.size, expected.size)
        self.assertEqual(image.tobytes(), expected.tobytes())
        self.assertEqual(zxingcpp.read_barcode(image).text, data)

    def test_errors(self):
        for key in ("version", "mask_pattern", "error_correction", "unknown"):
            with self.assertRaisesRegex(TypeError, key):
                qr.make("data", imprint="A", **{key: 1})
        with self.assertRaises(ValueError):
            qr.make("data", imprint="A", border=3)
