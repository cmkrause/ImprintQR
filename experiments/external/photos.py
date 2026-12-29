"""Use pyqrbench's own adapters and scorer. Never store decoded contents."""

import csv, sys, cv2
from pathlib import Path
from multiprocessing import Pool
from qrbench.dataset import iter_dataset
from qrbench.scoring import match_image
from qrbench.readers.opencv_reader import OpenCVReader
from qrbench.readers.pyzbar_reader import PyzbarReader
from qrbench.readers.wechat_reader import WeChatQRReader
from qrbench.readers.zxingcpp_reader import ZxingCppReader


def init():
    global readers
    cv2.setNumThreads(1)
    readers = [PyzbarReader(), OpenCVReader(), WeChatQRReader(), ZxingCppReader()]


def photo(x, flags=cv2.IMREAD_COLOR):
    a = cv2.imread(str(x.image_path), flags)
    assert a is not None
    for_reader = []
    for reader in readers:
        err = ""
        try:
            det = reader.detect(a)
        except (cv2.error, UnicodeError) as exc:
            err = type(exc).__name__
            det = []
        hits = match_image(x.ground_truth, [b.quad for b in det])
        decoded = match_image(x.ground_truth, [b.quad for b in det if b.text])
        for_reader.append(
            [
                x.category,
                x.image_id,
                reader.id,
                len(x.ground_truth),
                hits.tp,
                hits.fp,
                decoded.tp,
                err,
            ]
        )
    return for_reader


if __name__ == "__main__":
    images = list(iter_dataset(Path(sys.argv[1])))
    assert len(images) == 536
    with Pool(4, initializer=init) as pool, open("photos.csv", "w") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(
            "category image reader symbols matched extra with_text error".split()
        )
        for rows in pool.imap(photo, images):
            w.writerows(rows)
            f.flush()
