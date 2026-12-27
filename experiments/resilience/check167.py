"""Identify decoder format on the one nonmatching stress read."""

from repeat import matrix, core, samples
import zxingcpp as zx

im = list(samples(core._render(matrix(167, 2), 8), 20167))[12]
for formats in (None, zx.BarcodeFormat.QRCode):
    code = zx.read_barcode(
        im,
        text_mode=zx.TextMode.Plain,
        **({} if formats is None else {"formats": formats})
    )
    print(None if code is None else (code.format, repr(code.text)))
