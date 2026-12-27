import json
from pathlib import Path
import unittest
import zxingcpp
from imprintqr import generate


class TestGeneration(unittest.TestCase):
    def test_bitmap_version(self):
        from imprintqr import core
        from unittest.mock import patch

        with patch.object(Path, "read_bytes", return_value=b'{"formatVersion":2}'):
            with self.assertRaisesRegex(ValueError, "Unsupported internal bitmap"):
                core._bitmap_resource.__wrapped__()
        self.assertEqual(core._bitmap_resource()["formatVersion"], 1)

    def test_vectors(self):
        path = Path(__file__).resolve().parents[2] / "test-vectors/cases.json"
        for case in json.loads(path.read_text()):
            with self.subTest(mode=case["background"]):
                result = generate(**case)
                self.assertEqual(result.module_count, 17 + 4 * result.version)
                self.assertEqual(zxingcpp.read_barcode(result.render(8)).text, case["data"])
                print(case["background"], result.version, result.error_correction, result.mask)

    def test_invalid(self):
        for url, text in [(" ", "A"), ("data", ""), ("data", "X" * 100)]:
            with self.assertRaises(ValueError):
                generate(url, text)

    def test_byte(self):
        url = "https://example.com/café/東京"
        qr = generate(url, "CAFE", colors="#0054a4", background="lines")
        self.assertEqual(qr.version, 4)
        self.assertEqual(zxingcpp.read_barcode(qr.image).text, url)
        with self.assertRaises(ValueError):
            generate(url, "A", encoding="invalid")

    def test_profiles(self):
        from imprintqr import core
        from unittest.mock import patch

        def exhaustive(candidates, url):
            def key(candidate):
                mask, image, matrix = candidate
                score = sum(
                    i
                    for i, profile in enumerate(core._RESILIENCE_PROFILES, 1)
                    if core._decodes_exactly(
                        core._degraded_sample(image, len(matrix), *profile), url
                    )
                )
                return -score, core._mask_penalty(matrix), mask

            winner = min(candidates, key=key)
            return winner[0], -key(winner)[0]

        args = ("https://example.org/field/27", "LAB")
        with patch.object(core, "_rank", side_effect=AssertionError):
            fast = generate(*args, profile="fast")
        ranked = generate(*args, profile="resilient")
        with patch.object(core, "_rank", exhaustive):
            expected = generate(*args)
        self.assertEqual(ranked.mask, expected.mask)
        self.assertEqual(
            (fast.version, fast.error_correction), (ranked.version, ranked.error_correction)
        )
        with self.assertRaises(ValueError):
            generate(*args, profile="invalid")

    def test_options(self):
        qr = generate("1234567890", "A", encoding="auto")
        self.assertEqual(
            (qr.data, qr.imprint.text, qr.imprint.colors, qr.imprint.background),
            ("1234567890", ("A",), ((0, 0, 0),), "block"),
        )
        self.assertEqual(qr.image.width, (qr.module_count + 8) * 16)
        with self.assertRaises(ValueError):
            qr.render(scale=1.5)
        with self.assertRaises(ValueError):
            generate("data", "A", colors=[])

    def test_design(self):
        from imprintqr import TextImprint

        self.assertIsNone(generate("test", profile="fast").imprint)
        imprint = TextImprint("A", "#abc")
        self.assertEqual(imprint.colors, ((170, 187, 204),))
        with self.assertRaises(ValueError):
            generate("test", imprint, background="block")
        with self.assertRaises(ValueError):
            generate("test", max_version=0)
        with self.assertRaises(ValueError):
            generate("12345678901234567890", max_version=1, min_error_correction="H")

    def test_byte_grids(self):
        from imprintqr import core

        path = Path(__file__).resolve().parents[2] / "test-vectors/byte-grids.json"
        for case in json.loads(path.read_text(encoding="utf8")):
            with self.subTest(mask=case["mask"]):
                matrix = core._encode(case["data"], case["version"], case["ec"], case["mask"], "byte")
                rows = ["".join("1" if v else "0" for v in row) for row in matrix]
                self.assertEqual(rows, case["rows"])
