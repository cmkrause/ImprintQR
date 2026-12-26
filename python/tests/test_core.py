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

    def test_profiles(self):
        from imprintqr import core
        from unittest.mock import patch

        def exhaustive(candidates, url):
            def key(candidate):
                mask, image, matrix = candidate
                score = sum(i for i, profile in enumerate(core._RESILIENCE_PROFILES, 1)
                            if core._decodes_exactly(core._degraded_sample(
                                image, len(matrix), *profile), url))
                return -score, core._mask_penalty(matrix), mask
            return min(candidates, key=key)[:2]

        args = ("https://example.org/field/27", "#193555", "LAB")
        with patch.object(core, "_rank", side_effect=AssertionError):
            fast = generate(*args, profile="fast")
        ranked = generate(*args, profile="resilient")
        with patch.object(core, "_rank", exhaustive):
            expected = generate(*args)
        self.assertEqual(ranked.mask, expected.mask)
        self.assertEqual((fast.version, fast.error_correction),
                         (ranked.version, ranked.error_correction))
        with self.assertRaises(ValueError):
            generate(*args, profile="invalid")
