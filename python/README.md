# ImprintQR for Python

Generate a QR with a readable imprint. Scanners recover the encoded data. The visible lettering can be different.

```python
from imprintqr import generate, load

qr = generate("https://example.org", imprint="MENU", colors="#05a", background="outline")
qr.save("menu.svg")
load("menu.svg").regenerate(imprint="ORDER").save("order.png", metadata=False)
```

Editable exports include the destination and styling by default. Inspect destinations before opening links. The generator checks software decoding. Test actual prints at their intended size.

Selection 0.8 preserves the original search and tries alternate segments for failed ASCII text designs with a version ceiling below 40 in byte mode. Default byte encoding labels non-ASCII text as UTF-8 using ECI 26. Editable PNG and SVG files use design format 1.

[Documentation and source](https://github.com/cmkrause/ImprintQR) · MIT code · Tiny5 under SIL OFL 1.1
