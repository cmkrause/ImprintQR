"""Generate a quarter of the 4H stress panel and clean diagnostic probes."""
from pathlib import Path
import csv, sys
from concurrent.futures import ProcessPoolExecutor
from PIL import Image

root = Path(__file__).resolve().parent
sys.path[:0] = [str(root.parent / k) for k in ("paired", "resilience")]
from run import pictures, case, core
from sweep import samples

rows = list(csv.DictReader((root.parent / "paired/reads.csv").open()))
folder = Path(sys.argv[1])


def write(i):
    row, data, sources = pictures(i)
    assert list(map(str,row)) == list(rows[i].values())[:10], i
    records = []
    def save(key, im):
        name = f"{i}-{key}.png"
        im.save(folder / name)
        records.append(f"{name}\t{data}\n")
    for arm, src in zip("INM", sources):
        for j, im in enumerate(samples(src, 930000+i)):
            if j in (8,9,10,15):
                save(f"{arm}-{j}", im)
    if i in (142,811,877,910,245):
        _, _, label, style, colors = case(i)
        v,e,m = row[5:8]
        for s in (2,3,4,5,6,8,12):
            for arm, src in zip("INM",sources):
                save(f"clean-{arm}-{s}",src.resize((src.width//8*s,)*2, Image.Resampling.NEAREST))
        glyphs = tuple(core._text_bitmap(t) for t in label.split("|"))
        for bg in ("block","lines","outline"):
            for palette, ink in [("color",colors),("black",["#000000"]*len(colors))]:
                overlay = core._make_text_overlay(glyphs,core._normalize_colors(ink,len(ink)),bg)
                for mask in range(8):
                    raw = core._encode(data,v,e,mask,"byte")
                    grid = core._candidate_matrix(raw,overlay)
                    save(f"{bg}-{palette}-{mask}",core._render(grid,4))
        for rotation in (90,180,270):
            save(f"rotate-{rotation}",sources[0].resize((sources[0].width//2,)*2,Image.Resampling.NEAREST).rotate(rotation))
        if i == 245:
            raw = core._encode(data,3,"H",3,"byte")
            overlay = core._make_text_overlay(glyphs,core._normalize_colors(colors,1),style)
            save("js",core._render(core._candidate_matrix(raw,overlay),4))
    return "".join(records)


if __name__ == "__main__":
    folder.mkdir(parents=True,exist_ok=True)
    shard = int(sys.argv[2])
    with ProcessPoolExecutor(4) as pool:
        (folder/"cases.tsv").write_text("".join(pool.map(write,range(shard,1000,4))),encoding="utf8")
