from PIL import Image
import io, zxingcpp, zipfile, concurrent.futures, json

z = zipfile.ZipFile("boof.zip")


def scan(f):
    try:
        return [
            b.text
            for b in zxingcpp.read_barcodes(
                Image.open(io.BytesIO(z.read(f))), formats=zxingcpp.BarcodeFormat.QRCode
            )
            if b.text.lower().startswith(("https://", "http://"))
        ]
    except Exception:
        return []


with concurrent.futures.ThreadPoolExecutor(4) as t:
    json.dump(
        dict(
            zip(
                (
                    files := [
                        f for f in z.namelist() if f.lower().endswith((".jpg", ".png"))
                    ]
                ),
                t.map(scan, files),
            )
        ),
        open("boof.txt", "w"),
    )
