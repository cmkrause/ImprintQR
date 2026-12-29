# ImprintQR for Python

Generate a QR with a readable imprint. Scanners recover the encoded data. The visible lettering can be different.

```python
from imprintqr import generate, load

qr = generate("https://example.org", imprint="MENU", colors="#05a", background="outline")
qr.save("menu.svg")
load("menu.svg").regenerate(imprint="ORDER").save("order.png", metadata=False)
```

Editable exports include the destination and styling by default. Inspect destinations before opening links. The generator checks software decoding. Test actual prints at their intended size.

## Constrained designs

[Selection 0.8](https://github.com/cmkrause/ImprintQR/blob/main/specification/algorithm.md) keeps successful 0.7 patterns. For a lettered ASCII destination in default byte mode, setting a maximum version below 40 allows a retry with alternate QR segments if the ordinary search fails. The example keeps correction level H and fits version 4.

```python
from imprintqr import generate

qr = generate("https://example.org/menu/0", imprint="2027", colors="#1b4840",
              background="outline", max_version=4, min_error_correction="H")
print(qr.diagnostics.encoding_recovered, qr.recommended_pixels)  # True 164
```

The recovery flag tells you whether alternate segmentation was used. The suggested 164 px width includes the border at four pixels per module. Test the final placement. If no verified pattern fits, generation fails.

Default byte encoding labels non-ASCII text as UTF-8 using ECI 26. Editable PNG and SVG files still use design format 1.

[Documentation and source](https://github.com/cmkrause/ImprintQR) · MIT code · Tiny5 under SIL OFL 1.1
