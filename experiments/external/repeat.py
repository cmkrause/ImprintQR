"""Isolated replay for the sole discordance in the full run."""

import cv2, run

cv2.setNumThreads(1)
cell = next(c for c in run.gen_cells() if c["cid"] == "719a78e678b7")
for _ in range(3):
    run._init()
    rows = run.work((cell, 16))
    print("".join(str(row[15]) for row in rows if row[14] == "opencv"), flush=True)
