#!/usr/bin/env python3
"""Cut an image into a grid of full-resolution tiles for checking.

Downscaled previews hide the faults that matter in generated plates: bent mouldings,
seams from compositing, smudges, ghost edges. Check every tile at 100% before approving.

Usage:
    python inspect_tiles.py image.png outdir [--rows 3 --cols 3]
"""
import argparse, os
import cv2

ap = argparse.ArgumentParser(); ap.add_argument("image"); ap.add_argument("outdir")
ap.add_argument("--rows", type=int, default=3); ap.add_argument("--cols", type=int, default=3)
a = ap.parse_args()
img = cv2.imread(a.image); h, w = img.shape[:2]; os.makedirs(a.outdir, exist_ok=True)
for r in range(a.rows):
    for c in range(a.cols):
        t = img[r * h // a.rows:(r + 1) * h // a.rows, c * w // a.cols:(c + 1) * w // a.cols]
        cv2.imwrite(os.path.join(a.outdir, f"tile_r{r}_c{c}.png"), t)
print(f"{a.rows * a.cols} tiles written to {a.outdir}")
