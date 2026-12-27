"""Center crops for visual review only, not scan specimens."""

from pathlib import Path
from PIL import Image, ImageDraw
from repeat import cases, matrix, winners, core

out = Path("build/3e")
out.mkdir(parents=True, exist_ok=True)


def sheet(ids, name):
    im = Image.new("RGB", (1200, 140 * ((len(ids) + 2) // 3)), "#dde1e6")
    draw = ImageDraw.Draw(im)
    for j, i in enumerate(ids):
        x = 400 * (j % 3)
        y = 140 * (j // 3)
        draw.text(
            (x + 6, y),
            str(i) + "  fast / B   " + " | ".join(cases[i]["imprint"]),
            fill="black",
        )
        for col, k in enumerate(["fast", "B"]):
            mat = matrix(i, winners[0][i][k])
            pic = core._render(mat, 5, 4)
            a = pic.width // 2
            im.paste(
                pic.crop((a - 95, a - 60, a + 95, a + 60)), (x + 5 + col * 195, y + 16)
            )
    im.save(out / (name + ".png"))


if __name__ == "__main__":
    ids = [c["id"] for c in cases if c["background"] == "outline"]
    for j in range(0, len(ids), 24):
        sheet(ids[j : j + 24], "outline" + str(j))
