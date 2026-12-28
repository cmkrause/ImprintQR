"""Keep generated-symbol validation separate from imported artwork inspection."""
import io
import unittest

import segno
from PIL import Image

from imprintqr import core, verification


def image(text, micro):
    stream = io.BytesIO()
    segno.make(text, micro=micro).save(stream, kind="png", scale=6)
    return Image.open(stream).convert("RGB")


class FormatScope(unittest.TestCase):
    def test_generated_symbol_requires_model_two(self):
        self.assertTrue(core._decodes_exactly(image("12345", False), "12345"))
        self.assertFalse(core._decodes_exactly(image("12345", True), "12345"))
        self.assertFalse(core._decodes_exactly(image("12345", False), "54321"))

    def test_import_still_detects_mixed_artwork(self):
        canvas = Image.new("RGB", (500, 500), "white")
        canvas.paste(image("12345", False), (10, 10))
        canvas.paste(image("67890", True), (300, 300))
        stream = io.BytesIO()
        canvas.save(stream, format="PNG")
        with self.assertRaisesRegex(ValueError, "Multiple QR codes"):
            verification.verify(stream.getvalue(), "12345", False)
