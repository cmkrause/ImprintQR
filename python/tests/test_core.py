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
        self.assertEqual(qr.version, 5)
        self.assertEqual(zxingcpp.read_barcode(qr.image).text, url)
        with self.assertRaises(ValueError):
            generate(url, "A", encoding="invalid")

    def test_profiles(self):
        from imprintqr import core

        case = dict(data="https://development.example.org/go/58ET3VL5",
                    imprint="GEOG001", colors="#959595", background="outline")
        for profile in ("fast", "resilient"):
            with self.assertRaises(core.GenerationError):
                generate(**case, profile=profile, max_version=5)
            q = generate(**case, profile=profile)
            self.assertEqual((q.version, q.error_correction), (6, "H"))
            self.assertGreaterEqual(q.diagnostics.weakest_margin, 1)
            self.assertEqual(q.imprint.text, ("GEOG001",))
        self.assertEqual((q.mask, q.diagnostics.damaged_codewords), (6, 33))
        self.assertEqual(q.diagnostics.weakest_margin, 5)
        with self.assertRaises(ValueError):
            generate(**case, profile="invalid")

    def test_reject_unverified_exports(self):
        from dataclasses import replace
        from imprintqr import GenerationError
        q = generate("exact", "OK", scale=7, border=5)
        self.assertEqual(q.image.width, (q.module_count + 10) * 7)
        wrong = replace(q, data="different")
        for export in (wrong.render, wrong.to_png, wrong.to_svg):
            with self.assertRaises(GenerationError):
                export()

    def test_all_block_layouts(self):
        from imprintqr.damage import layout
        from qrcode import base, constants

        for v in range(1, 41):
            for level in "HQML":
                cells, owners, count, budget = layout(v, level)
                blocks = base.rs_blocks(v, getattr(constants, "ERROR_CORRECT_" + level))
                self.assertEqual(len(cells) // 8, sum(b.total_count for b in blocks))
                self.assertEqual(len(set(cells)), len(cells))
                self.assertEqual(count, len(blocks))
                self.assertEqual(budget, (blocks[0].total_count - blocks[0].data_count) // 2)
                self.assertEqual([owners.count(i) for i in range(count)], [b.total_count for b in blocks])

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

    def test_shared_mask_encoding(self):
        from imprintqr import core

        for level in "HQML":
            for v in (1, 5, 10, 27, 40):
                with self.subTest(version=v, level=level):
                    grids = list(core._masks("X", v, level, "byte"))
                    self.assertEqual(len(grids), 8)
                    for mask, actual in enumerate(grids):
                        self.assertEqual(actual, core._encode("X", v, level, mask, "byte"))
