#!/usr/bin/env python3
"""Make one product/prop shot feel like another: tone, chroma, sharpness and grain.

Typical use: you approved one generated prop shot, a later edit looks flatter,
crisper or too clean ("AI-looking"). This maps the object's tonal distribution
(25 quantiles), chroma mean/spread, high-pass detail energy and film grain onto the
reference, without touching shapes.

The object is found by an HSV range (default: brass/gold). Change --hue for other materials.

Usage:
    python match_feel.py current.png reference.png out.png [--hue 8 34] [--min-sat 50]
"""
import argparse
import cv2, numpy as np

def obj_mask(img, h0, h1, smin):
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    m = ((hsv[..., 0] >= h0) & (hsv[..., 0] <= h1) & (hsv[..., 1] > smin) & (hsv[..., 2] > 30)).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(m)
    return np.isin(lab, [i for i in range(1, n) if st[i, 4] > 2500])

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("current"); ap.add_argument("reference"); ap.add_argument("out")
    ap.add_argument("--hue", nargs=2, type=int, default=[8, 34]); ap.add_argument("--min-sat", type=int, default=50)
    a = ap.parse_args()
    C = cv2.imread(a.current); R = cv2.imread(a.reference)
    if R.shape != C.shape: R = cv2.resize(R, (C.shape[1], C.shape[0]))
    lc = cv2.cvtColor(C, cv2.COLOR_BGR2LAB).astype(np.float32); lr = cv2.cvtColor(R, cv2.COLOR_BGR2LAB).astype(np.float32)
    mc, mr = obj_mask(C, *a.hue, a.min_sat), obj_mask(R, *a.hue, a.min_sat)
    mf = cv2.GaussianBlur(cv2.erode(mc.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(np.float32), (0, 0), 1.2)
    L, Lr = lc[..., 0].copy(), lr[..., 0]
    q = np.linspace(1, 99, 25)
    L1 = np.interp(L, np.r_[0, np.percentile(L[mc], q), 255], np.r_[0, np.percentile(Lr[mr], q), 255])
    for c in (1, 2):
        x = lc[..., c]; mu, sd = x[mc].mean(), x[mc].std(); mu2, sd2 = lr[..., c][mr].mean(), lr[..., c][mr].std()
        lc[..., c] = x + ((x - mu) * (sd2 / max(sd, 1e-3)) + mu2 - x) * mf
    lc[..., 0] = L + (L1 - L) * mf
    hp = lambda x: x - cv2.GaussianBlur(x, (0, 0), 1.5)
    k = hp(Lr)[mr].std() / max(hp(lc[..., 0])[mc].std(), 1e-3)
    lc[..., 0] += (k - 1) * hp(lc[..., 0])
    nz = lambda x: x - cv2.GaussianBlur(x, (0, 0), 1.0)
    bg_c = ~cv2.dilate(mc.astype(np.uint8), np.ones((41, 41), np.uint8)).astype(bool)
    bg_r = ~cv2.dilate(mr.astype(np.uint8), np.ones((41, 41), np.uint8)).astype(bool)
    add = max(nz(Lr)[bg_r].std() ** 2 - nz(lc[..., 0])[bg_c].std() ** 2, 0) ** 0.5
    g = cv2.GaussianBlur(np.random.default_rng(5).normal(0, 1, L.shape).astype(np.float32), (0, 0), 0.7); g /= g.std()
    lc[..., 0] += g * add * 1.3
    print(f"detail x{k:.2f}, grain +{add:.2f}")
    cv2.imwrite(a.out, cv2.cvtColor(lc.clip(0, 255).astype(np.uint8), cv2.COLOR_LAB2BGR))

if __name__ == "__main__":
    main()
