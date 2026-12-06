#!/usr/bin/env python3
"""Match the colour of each material in a shot to a reference shot of the same set.

Generated shots of one location drift: the wallpaper gets pinker, the paint bluer,
the carpet lighter. This tool measures the median Lab colour of each material in
both images (gold trim is excluded automatically) and moves the target's materials
onto the reference values, keeping texture and lighting gradients intact.

Materials are found by simple colour rules you can tune in a JSON file:
    {"red":   {"a_min": 8},
     "teal":  {"a_max": -1, "b_max": 12},
     "gold":  {"b_min": 14, "a_max": 22, "exclude": true}}

Usage:
    python match_materials.py target.png reference.png out.png [--rules rules.json] [--strength 1.0]
"""
import argparse, json
import cv2, numpy as np

DEFAULT_RULES = {
    "gold":  {"b_min": 14, "a_max": 22, "L_min": 20, "exclude": True},
    "red":   {"a_min": 8},
    "teal":  {"a_max": -1, "b_max": 12},
}

def to_lab(img):
    lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB).astype(np.float32)
    lab[..., 0] *= 100 / 255.0
    lab[..., 1:] -= 128
    return lab

def from_lab(lab):
    out = lab.copy()
    out[..., 0] *= 255 / 100.0
    out[..., 1:] += 128
    return cv2.cvtColor(np.clip(out, 0, 255).astype(np.uint8), cv2.COLOR_LAB2BGR)

def rule_mask(lab, r):
    L, A, B = lab[..., 0], lab[..., 1], lab[..., 2]
    m = np.ones(L.shape, bool)
    for key, arr in (("L", L), ("a", A), ("b", B)):
        if f"{key}_min" in r: m &= arr >= r[f"{key}_min"]
        if f"{key}_max" in r: m &= arr <= r[f"{key}_max"]
    return m

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("target"); ap.add_argument("reference"); ap.add_argument("out")
    ap.add_argument("--rules"); ap.add_argument("--strength", type=float, default=1.0)
    args = ap.parse_args()
    rules = json.load(open(args.rules)) if args.rules else DEFAULT_RULES
    tgt, ref = cv2.imread(args.target), cv2.imread(args.reference)
    lt, lr = to_lab(tgt), to_lab(ref)
    excl_t = np.zeros(lt.shape[:2], bool); excl_r = np.zeros(lr.shape[:2], bool)
    for name, r in rules.items():
        if r.get("exclude"):
            excl_t |= rule_mask(lt, r); excl_r |= rule_mask(lr, r)
    out = lt.copy()
    for name, r in rules.items():
        if r.get("exclude"): continue
        mt = rule_mask(lt, r) & ~excl_t; mr = rule_mask(lr, r) & ~excl_r
        if mt.sum() < 500 or mr.sum() < 500:
            print(f"{name}: too few pixels, skipped"); continue
        mt_med = np.median(lt[mt], 0); mr_med = np.median(lr[mr], 0)
        w = cv2.GaussianBlur(mt.astype(np.float32), (0, 0), 2.5)[..., None] * args.strength
        # lightness as a ratio (keeps shading), chroma as an offset
        out[..., 0] = out[..., 0] * (1 + (mr_med[0] / max(mt_med[0], 1) - 1) * w[..., 0])
        out[..., 1:] += (mr_med[1:] - mt_med[1:]) * w
        print(f"{name}: L {mt_med[0]:.1f}->{mr_med[0]:.1f}  a {mt_med[1]:.1f}->{mr_med[1]:.1f}  b {mt_med[2]:.1f}->{mr_med[2]:.1f}")
    cv2.imwrite(args.out, from_lab(out))

if __name__ == "__main__":
    main()
