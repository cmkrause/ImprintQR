"""Compare an in-memory decoder variant with the archived reader, plus known bit errors."""

from probes import root, old, rows, core, layout
import frames, base64, json, subprocess, csv, tempfile
from PIL import Image
from pathlib import Path


def mark(s, d):
    return "0" if not s else "1" if s == d else "X"


def scan(im, replay):
    b = base64.b64encode(im.convert("RGBA").tobytes()).decode()
    print(json.dumps([im.width, b, replay]), file=p.stdin, flush=True)
    return json.loads(p.stdout.readline())


if __name__ == "__main__":
    with subprocess.Popen(
        ["node", str(root / "legacy.mjs")],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        text=True,
    ) as p:
        with (root / "single-bit.csv").open("w") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(["bit", "original", "variant"])
            raw = core._encode("TEST", 1, "H", 0, "byte")
            positions = layout(1, "H")[0]
            assert len(positions) == 208
            for k in range(-1, len(positions)):
                matrix = core._candidate_matrix(raw, None)
                if k >= 0:
                    y, x = positions[k]
                    matrix[y][x] = (255 - matrix[y][x][0],) * 3
                before, after = scan(core._render(matrix, 8), True)
                w.writerow([k, mark(before, "TEST"), mark(after, "TEST")])
        prior = {
            r["file"]: r["reads"][10]
            for r in csv.DictReader((old / "panel.csv").open())
        }
        flags = {
            r["file"]: json.loads(r["returned_json"])
            for r in csv.DictReader((old / "flags.csv").open())
            if r["reader"] == "qrcode-reader"
        }
        with (root / "legacy.csv").open("w") as f, tempfile.TemporaryDirectory() as tmp:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(["file", "original", "variant", "variant_nonmatch_json"])
            for item in frames.specs():
                row, d = frames.write((item, Path(tmp)))
                key = row[0]
                assert str(row[9]) == rows[key]["mask"]
                for t in frames.tags:
                    name = f"{key}-{t}.png"
                    path = Path(tmp) / name
                    with Image.open(path) as im:
                        before, after = scan(im, name in flags)
                    if name in flags:
                        assert before == flags[name]
                    w.writerow(
                        [
                            name,
                            prior[name],
                            mark(after, d),
                            json.dumps(after) if mark(after, d) == "X" else "",
                        ]
                    )
                    path.unlink()
        p.stdin.close()
        assert p.wait() == 0
