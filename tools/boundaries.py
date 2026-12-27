"""Executed by validate_packages.py in an isolated wheel installation."""

from pathlib import Path
from unittest import TestCase
import sys
import imprintqr as qr

t = TestCase()
t.assertTrue(Path(qr.__file__).resolve().is_relative_to(Path(sys.prefix).resolve()))
if sys.argv[1] == "read":
    for ext in ("svg", "png"):
        q = qr.load(f"node.{ext}")
        t.assertEqual(q.data, "Edited 東京")
        t.assertEqual(q.imprint, qr.TextImprint("QR", "#05a", "outline"))
        t.assertEqual((q.scale, q.border), (9, 5))
    print("Wheel and tarball exchanged PNG and SVG designs")
    sys.exit()

for v, level, limit in [(1, "H", 7), (1, "L", 17), (40, "H", 1273), (40, "L", 2953)]:
    opts = dict(min_version=v, max_version=v, min_error_correction=level)
    unicode_limit = "é" + "a" * (limit - 3)
    t.assertEqual(qr.generate(unicode_limit, **opts).version, v)
    with t.assertRaises(qr.CapacityError):
        qr.generate(unicode_limit + "a", **opts)
    q = qr.generate("a" * limit, **opts)
    t.assertEqual((q.version, q.error_correction), (v, level))
    with t.assertRaises(qr.CapacityError):
        qr.generate("a" * (limit + 1), **opts)
for data in ["é", "e\u0301", "汉字", "🌎", "a\0b", "a\r\nb", "  data  "]:
    qr.generate(data).save("unicode.png")
    t.assertEqual(qr.load("unicode.png").data, data)
for error, opts in [
    (qr.ConstraintError, dict(max_version=0)),
    (qr.UnsupportedGlyphError, dict(imprint="🌎")),
    (qr.InvalidOptionError, dict(data="\ud800")),
    (qr.InvalidImprintError, dict(imprint="X", colors=[255, 0, 300])),
    (TypeError, dict(unknown=True)),
]:
    with t.assertRaises(error):
        qr.generate(**{"data": "x", **opts})
for ext in ("png", "svg"):
    q = qr.generate("New 🌎", "QR", colors="#05a", background="outline")
    q.save("py." + ext, scale=9, border=5)
print("Installed Python boundary checks passed")
