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

    def test_constrained_recovery(self):
        q = generate("https://example.org/menu/0", "2027", background="outline",
                     colors="#1b4840", max_version=4, min_error_correction="H", border=5)
        self.assertTrue(q.diagnostics.encoding_recovered)
        self.assertEqual((q.version, q.error_correction, q.mask, q.diagnostics.minimum_reserve),
                         (4, "H", 0, 1))
        self.assertEqual(q.recommended_pixels, (q.module_count + 10) * 4)
        self.assertEqual(q.pixels_per_module(500, q.preferred_pixels), 6)
        with self.assertRaises(ValueError):
            q.pixels_per_module(0)

    def test_segment_modes(self):
        from imprintqr import CapacityError
        path = Path(__file__).resolve().parents[2] / "test-vectors/recovery.json"
        opts = dict(max_version=4, min_error_correction="H")
        for case in json.loads(path.read_text()):
            data = case["data"]
            q = generate(data, "A", **opts)
            self.assertTrue(q.diagnostics.encoding_recovered)
            self.assertEqual((q.version, q.error_correction, q.mask), (4, "H", case["mask"]))
            with self.assertRaises(CapacityError):
                generate(data, **opts)
            with self.assertRaises(CapacityError):
                generate(data + "é", "A", **opts)

    def test_vectors(self):
        path = Path(__file__).resolve().parents[2] / "test-vectors/cases.json"
        for case in json.loads(path.read_text()):
            with self.subTest(mode=case["background"]):
                result = generate(**case)
                self.assertEqual(result.module_count, 17 + 4 * result.version)
                self.assertEqual(zxingcpp.read_barcode(result.render(8)).text, case["data"])
                print(case["background"], result.version, result.error_correction, result.mask)

    def test_ambiguous_ink(self):
        from imprintqr import core
        data = "ROOM 663 PASS QJ61CRWMLE"
        result = generate(data, "2027", colors="#f58220", background="lines")
        self.assertEqual((result.version, result.error_correction, result.mask), (5, "H", 2))
        self.assertIn((245, 130, 32), {c for row in result.matrix for c in row})
        raw = core._encode(data, 3, "H", 3, "byte")
        overlay = core._make_text_overlay(
            (core._text_bitmap("2027"),), ((245, 130, 32),), "lines"
        )
        matrix = core._candidate_matrix(raw, overlay)
        self.assertEqual(core.damage(raw, matrix, 3, "H")[0], 1)
        self.assertEqual(core.damage(raw, matrix, 3, "H", 160000)[0], 0)

    def test_invalid(self):
        for url, text in [(" ", "A"), ("data", ""), ("data", "X" * 100)]:
            with self.assertRaises(ValueError):
                generate(url, text)

    def test_byte(self):
        url = "https://example.com/café/東京"
        qr = generate(url, "CAFE", colors="#0054a4", background="lines")
        self.assertEqual(qr.version, 5)
        self.assertEqual(set(vars(qr.diagnostics)), {"weakest_margin", "damaged_codewords", "minimum_reserve", "alignment_changes", "encoding_recovered"})
        self.assertEqual(zxingcpp.read_barcode(qr.image).text, url)
        with self.assertRaises(ValueError):
            generate(url, "A", encoding="invalid")

    def test_ranked_recovery(self):
        from imprintqr import core

        case = dict(data="https://development.example.org/go/58ET3VL5",
                    imprint="GEOG001", colors="#959595", background="outline")
        with self.assertRaises(core.GenerationError):
            generate(**case, max_version=5)
        q = generate(**case)
        self.assertEqual((q.version, q.error_correction), (6, "H"))
        self.assertGreaterEqual(q.diagnostics.weakest_margin, 1)
        self.assertEqual(q.imprint.text, ("GEOG001",))
        self.assertEqual((q.mask, q.diagnostics.damaged_codewords), (6, 33))
        self.assertEqual(q.diagnostics.weakest_margin, 5)
        with self.assertRaises(TypeError):
            generate(**case, profile="fast")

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

        self.assertIsNone(generate("test").imprint)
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
