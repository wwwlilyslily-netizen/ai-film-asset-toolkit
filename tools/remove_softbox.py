#!/usr/bin/env python3
"""Remove a studio softbox / light spill from the seamless background of a product shot.

Image models often paint a softbox into the corner of "studio" product shots. When it
does not touch the object, the cleanest fix is to throw away the background pixels in
a region and rebuild them from a smooth polynomial fitted to the clean background
around it, then add matching grain so the patch does not look plastic.

Usage:
    python remove_softbox.py in.png out.png --box x0 y0 x1 y1 [--protect mask.png] [--degree 3]
--box      region that contains the softbox
--protect  optional white-on-black mask of the object; those pixels are never changed
"""
import argparse
import cv2, numpy as np

def poly_fit(img, keep, degree):
    h, w = keep.shape
    ys, xs = np.nonzero(keep)
    sel = np.random.default_rng(0).choice(len(xs), min(len(xs), 60000), replace=False)
    xs, ys = xs[sel] / w, ys[sel] / h
    terms = [(i, j) for i in range(degree + 1) for j in range(degree + 1 - i)]
    A = np.stack([xs ** i * ys ** j for i, j in terms], 1)
    yy, xx = np.mgrid[0:h, 0:w]; xx = xx / w; yy = yy / h
    G = np.stack([xx ** i * yy ** j for i, j in terms], -1)
    out = np.zeros(img.shape, np.float32)
    for c in range(3):
        coef, *_ = np.linalg.lstsq(A, img[..., c][keep][sel], rcond=None)
        out[..., c] = G @ coef
    return out

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("inp"); ap.add_argument("out")
    ap.add_argument("--box", nargs=4, type=int, required=True)
    ap.add_argument("--protect"); ap.add_argument("--degree", type=int, default=3)
    a = ap.parse_args()
    img = cv2.imread(a.inp).astype(np.float32); h, w = img.shape[:2]
    x0, y0, x1, y1 = a.box
    hole = np.zeros((h, w), bool); hole[y0:y1, x0:x1] = True
    prot = cv2.imread(a.protect, 0) > 127 if a.protect else np.zeros((h, w), bool)
    prot = cv2.dilate(prot.astype(np.uint8), np.ones((15, 15), np.uint8)).astype(bool)
    keep = ~hole & ~prot
    bg = poly_fit(img, keep, a.degree)
    resid = img[keep] - bg[keep]
    grain = np.random.default_rng(1).normal(0, resid.std(0).mean() * 0.9, img.shape).astype(np.float32)
    patch = bg + cv2.GaussianBlur(grain, (0, 0), 0.6)
    m = cv2.GaussianBlur((hole & ~prot).astype(np.float32), (0, 0), 6)[..., None]
    cv2.imwrite(a.out, np.clip(img * (1 - m) + patch * m, 0, 255).astype(np.uint8))

if __name__ == "__main__":
    main()
