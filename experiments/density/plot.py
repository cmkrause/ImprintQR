"""Render the long-link response surface from archived counts."""

from pathlib import Path
from xml.etree import ElementTree as ET
import csv

root = Path(__file__).resolve().parent
values = {
    (r["sdk"], r["tag"]): int(r["exact"])
    for r in csv.DictReader((root / "rates.csv").open())
    if r["group"] == "long"
}
svg = ET.Element(
    "svg",
    xmlns="http://www.w3.org/2000/svg",
    width="900",
    height="688",
    viewBox="0 0 900 688",
)
ET.SubElement(svg, "title").text = (
    "Exact reads per 100 long URLs by blur and capture resolution"
)


def box(x, y, w, h, color, r=0):
    ET.SubElement(
        svg,
        "rect",
        x=str(x),
        y=str(y),
        width=str(w),
        height=str(h),
        fill=color,
        rx=str(r),
    )


def label(x, y, text, size=17, bold=False, center=False, ink="#192f40"):
    ET.SubElement(
        svg,
        "text",
        x=str(x),
        y=str(y),
        fill=ink,
        **{
            "font-family": "Arial, sans-serif",
            "font-size": str(size),
            "font-weight": "700" if bold else "400",
            "text-anchor": "middle" if center else "start",
        },
    ).text = text


box(0, 0, 900, 688, "#ffffff")
label(28, 39, "Exact reads out of 100 long links", 26, True)
label(
    28,
    69,
    "Each column sets the target pixels per QR module. Rows increase simulated blur.",
    17,
)
pitches = [200, 250, 275, 300, 350, 400, 500]
for j, (sdk, title) in enumerate(
    [("mlkit", "Google ML Kit"), ("vision", "Apple Vision")]
):
    y = 110 + j * 273
    label(28, y, title, 21, True)
    label(28, y + 33, "Blur radius", 16)
    for col, p in enumerate(pitches):
        label(203 + col * 103, y + 33, f"{p/100:g}", 17, True, True)
    for row, r in enumerate([0, 55, 83, 120]):
        top = y + 44 + row * 46
        label(28, top + 27, f"{r/100:g} px", 16)
        for col, p in enumerate(pitches):
            v = values[sdk, f"p{p}r{r}"]
            color = (
                "#f8d9b9"
                if v < 75
                else "#f9eecb" if v < 90 else "#d7ece8" if v < 99 else "#076b63"
            )
            box(154 + col * 103, top, 98, 42, color, 5)
            label(
                203 + col * 103,
                top + 28,
                str(v),
                19,
                True,
                True,
                "white" if v >= 99 else "#192f40",
            )
label(
    28,
    658,
    "Dark teal marks 99 or 100 exact reads. One pixel registration per cell. Static image tests only.",
    16,
)
ET.ElementTree(svg).write(root / "density.svg", encoding="utf-8", xml_declaration=True)
