"""Offline, local input archives only. Never follow destinations."""

import json, zipfile, csv, hashlib, re, sys
from xml.etree import ElementTree as ET
from pathlib import Path
from urllib.parse import urlsplit
from collections import Counter


def urls(d):
    with zipfile.ZipFile(d / "codes.zip") as z:
        for name in sorted(z.namelist()):
            if "/ABBYY/Markup/" in name and name.endswith(".xml"):
                for v in ET.fromstring(z.read(name)).findall(
                    './/Barcode[@Type="QRCode"]/Value'
                ):
                    yield "abbyy", v.text
    with zipfile.ZipFile(d / "zx.zip") as z:
        for name in sorted(z.namelist()):
            if "/qrcode-" in name and name.endswith(".txt"):
                try:
                    yield "zxing", z.read(name).decode("ascii")
                except UnicodeError:
                    pass
    for row in open(d / "broken"):
        yield "broken", json.loads(row)["payload"]
    for values in json.load(open(d / "boof.txt")).values():
        for s in values:
            yield "boof", s
    for row in open(d / "wiki.txt"):
        k, values = json.loads(row)
        if isinstance(values, list):
            for s in values:
                yield "commons", s


def corpus(d):
    seen = set()
    for source, s in urls(d):
        if (
            not s
            or s in seen
            or not s.isascii()
            or not re.fullmatch(r"https?://[!-~]+", s, re.I)
        ):
            continue
        try:
            u = urlsplit(s)
        except ValueError:
            continue
        if not u.hostname or "." not in u.hostname or u.username or len(s) > 300:
            continue
        seen.add(s)
        yield hashlib.sha256(s.encode()).hexdigest()[:16], source, s


if __name__ == "__main__":
    rows = sorted(corpus(Path(sys.argv[1])))
    print(
        Counter(r[1] for r in rows),
        Counter(len(r[2]) // 25 for r in rows),
        len(set(urlsplit(r[2]).hostname for r in rows)),
    )
    with open("inputs.csv", "w") as f:
        csv.writer(f).writerows(rows)
    root = Path(__file__).resolve().parent
    extra = [
        (hashlib.sha256(s.encode()).hexdigest()[:16], "campaign", s)
        for s in (root / "campaigns.txt").read_text().splitlines()
    ]
    expected = list(csv.DictReader(open(root / "manifest.csv")))
    assert [(i, b, len(s)) for i, b, s in rows + extra] == [
        (r["id"], r["source"], int(r["bytes"])) for r in expected
    ]
    assert len(set(i for i, b, s in rows + extra)) == len(rows + extra)
    with open("inputs.csv", "a") as f:
        csv.writer(f).writerows(extra)
