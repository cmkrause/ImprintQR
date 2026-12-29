"""Sidecars use stored pixel coordinates. Retest EXIF-6 images in that coordinate system."""

from PIL import Image
import photos as p
import csv, sys
from pathlib import Path
from multiprocessing import Pool


def stored(x):
    return p.photo(x, p.cv2.IMREAD_COLOR | p.cv2.IMREAD_IGNORE_ORIENTATION)


def rotation(x):
    with Image.open(x.image_path) as im:
        return im.getexif().get(274)


if __name__ == "__main__":
    images = [x for x in p.iter_dataset(Path(sys.argv[1])) if rotation(x) == 6]
    assert len(images) == 24
    images.sort(key=lambda x: x.category != "lots")
    with Pool(4, initializer=p.init) as pool, open("stored.csv", "w") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(
            "category image reader symbols matched extra with_text error".split()
        )
        for rows in pool.imap_unordered(stored, images):
            w.writerows(rows)
            f.flush()
