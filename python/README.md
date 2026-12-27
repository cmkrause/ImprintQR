# ImprintQR for Python

Generate a QR with a readable imprint. Scanners recover the encoded data. The visible lettering can be different.

```python
from imprintqr import generate, load

qr = generate("https://example.org", imprint="MENU", colors="#05a", background="outline")
qr.save("menu.svg")
load("menu.svg").regenerate(imprint="ORDER").save("order.png", metadata=False)
```

Editable exports include the destination and styling by default. Inspect destinations before opening links. The generator checks software decoding. Test actual prints at their intended size.

Selection 0.6 uses one ranked search. Omit the retired `profile` option. Default byte encoding labels non-ASCII text as UTF-8 using ECI 26. Editable format 1 files reopen under the current algorithm and new exports use format 2.

[Documentation and source](https://github.com/cmkrause/ImprintQR) · MIT code · Tiny5 under SIL OFL 1.1
