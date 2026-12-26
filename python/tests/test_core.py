import json
from pathlib import Path
import unittest
import zxingcpp
from imprintqr import generate

class TestGeneration(unittest.TestCase):
    def test_vectors(self):
        path = Path(__file__).resolve().parents[2] / "test-vectors/cases.json"
        for case in json.loads(path.read_text()):
            with self.subTest(mode=case["mode"]):
                result = generate(case["url"], case["colors"], case["text"], case["mode"])
                self.assertEqual(result.module_count, 17 + 4 * result.version)
                self.assertEqual(zxingcpp.read_barcode(result.render(8)).text, case["url"])
                print(case["mode"], result.version, result.error_correction, result.mask)

    def test_invalid(self):
        for url, text in [(" ", "A"), ("data", ""), ("data", "X"*100)]:
            with self.assertRaises(ValueError):
                generate(url, "black", text)

    def test_byte(self):
        url = "https://example.com/café/東京"
        qr = generate(url, "#0054a4", "CAFE", "boxes", encoding="byte")
        self.assertEqual(qr.version, 4)
        self.assertEqual(zxingcpp.read_barcode(qr.image).text, url)
        with self.assertRaises(ValueError):
            generate(url, "black", "A", encoding="invalid")
