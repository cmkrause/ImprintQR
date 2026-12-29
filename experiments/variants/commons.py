"""Decode public Commons source images. Never request the payload."""

import csv, io, json, urllib.request, sys
from pathlib import Path
from PIL import Image
import zxingcpp

with open(Path(__file__).with_name("commons.csv")) as f:
    for row in csv.DictReader(f):
        url = row["image"]
        if not url.startswith(
            ("https://upload.wikimedia.org/", "https://thumb.wikimedia.org/")
        ):
            raise ValueError("Unexpected source")
        req = urllib.request.Request(
            url,
            headers={
                "User-Agent": "ImprintQR/0.7 research (https://github.com/cmkrause/ImprintQR)"
            },
        )
        with urllib.request.urlopen(req, timeout=30) as response:
            img = Image.open(io.BytesIO(response.read(4000000)))
        codes = zxingcpp.read_barcodes(img, formats=zxingcpp.BarcodeFormat.QRCode)
        print(
            json.dumps(
                [
                    row["page"],
                    [
                        b.text
                        for b in codes
                        if b.text.lower().startswith(("https://", "http://"))
                    ],
                ]
            )
        )
