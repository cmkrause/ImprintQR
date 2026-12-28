"""Independent 4I.5 cohort. Reuse the 4H generator, panel and perturbations."""
import csv
import sys
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from PIL import Image

root = Path(__file__).resolve().parent
sys.path.insert(0, str(root.parent / "paired"))
import run

# 4H uses Random(492710 * 10000 + i). Offset only the payload stream.
original = run.case


def reserved(i):
    return original(10000 + i)


run.case = reserved


def image_set(i):
    row, data, sources = run.pictures(i)
    files = []
    offset = shift(i,sources[1].width)
    for arm, src in zip("INM", sources):
        if src is None:
            continue
        clean = src.resize((src.width//2,)*2, Image.Resampling.NEAREST)
        for tag, im in zip(("up", "half", "144", "192"),
                           (clean, clean.rotate(180), blur(src,144,offset),
                            blur(src,192,offset))):
            name = f"{i}-{arm}-{tag}.png"
            im.save(Path("inputs") / name)
            files.append(f"{name}\t{data}\n")
    return "".join(files)


if __name__ == "__main__":
    mode, shard = sys.argv[1], int(sys.argv[2])
    assert len({reserved(i)[1] for i in range(1000)}) == 1000
    ids = range(shard,1000,4)
    if mode == "images":
        sys.path.insert(0,str(root.parent/"mask-blur"))
        from study import blur, shift
        Path("inputs").mkdir(exist_ok=True)
        with ProcessPoolExecutor(3) as pool:
            Path("inputs/cases.tsv").write_text("".join(pool.map(image_set,ids)),encoding="utf8")
    else:
        with ProcessPoolExecutor(3) as pool, open("panel.csv","w") as f:
            w = csv.writer(f,lineterminator="\n")
            w.writerow(run.fields + ["bytes"])
            for row in pool.map(run.run,ids):
                row.append(len(reserved(row[0])[1].encode()))
                w.writerow(row)
                print("PANELROW",",".join(map(str,row)),flush=True)
