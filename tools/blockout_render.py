#!/usr/bin/env python3
"""Render a room straight from floor-plan measurements, with your approved textures.

Image models are bad at proportions: ask for "a 12 m wall with a 6 m alcove" and you
get something that looks right but is not. This renderer ray-casts an exact box room
(optionally with a recessed alcove in the far wall) from a JSON plan, maps a texture
image onto every surface, and adds simple ambient occlusion and light falloff.
Use the result as a storyboard frame or as a geometry reference for an image model.

Coordinates: x across the room (0..width), y along it (0 = far wall, length = near wall),
z up. All sizes in metres. See examples/room.json.

Usage:
    python blockout_render.py room.json out.png
"""
import json, math, sys, os
import cv2, numpy as np
np.seterr(all="ignore")

def load_tex(base, path, fallback):
    if path:
        img = cv2.imread(os.path.join(base, path))
        if img is not None: return img
    t = np.zeros((64, 64, 3), np.uint8); t[:] = fallback; return t

def main(cfg_path, out_path):
    cfg = json.load(open(cfg_path)); base = os.path.dirname(os.path.abspath(cfg_path))
    R = cfg["room"]; C = cfg["camera"]; T = cfg.get("textures", {})
    W_, H_ = C.get("resolution", [2752, 1536])
    f = W_ * C.get("focal_mm", 18) / 36.0
    cam = np.array(C["position"], np.float32)
    yaw, tilt = math.radians(C.get("yaw_deg", 0)), math.radians(C.get("tilt_deg", 0))
    fwd = np.array([math.sin(yaw) * math.cos(tilt), -math.cos(yaw) * math.cos(tilt), math.sin(tilt)], np.float32)
    right = np.cross(fwd, [0, 0, 1]).astype(np.float32); right /= np.linalg.norm(right)
    up = np.cross(right, fwd)
    uu, vv = np.meshgrid(np.arange(W_, dtype=np.float32), np.arange(H_, dtype=np.float32))
    dx, dy = (uu - W_ / 2) / f, -(vv - H_ / 2) / f
    D = np.stack([dx * right[i] + dy * up[i] + fwd[i] for i in range(3)], -1)
    img = np.zeros((H_, W_, 3), np.float32); zb = np.full((H_, W_), 1e9, np.float32); ao = np.ones((H_, W_), np.float32)

    def rect(P0, U, V, tex, shade=1.0, occl=0.22, width=0.18):
        P0, U, V = (np.array(x, np.float32) for x in (P0, U, V))
        n = np.cross(U, V); den = D @ n
        with np.errstate(divide="ignore", invalid="ignore"):
            t = ((P0 - cam) @ n) / den
        P = cam + D * t[..., None] - P0
        lu, lv = np.linalg.norm(U), np.linalg.norm(V)
        a, b = (P @ U) / lu ** 2, (P @ V) / lv ** 2
        m = (t > 0.05) & (a >= 0) & (a <= 1) & (b >= 0) & (b <= 1) & (t < zb)
        if not m.any(): return
        th, tw = tex.shape[:2]
        s = cv2.remap(tex, (a * (tw - 1)).astype(np.float32), ((1 - b) * (th - 1)).astype(np.float32),
                      cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE).astype(np.float32)
        d = np.minimum(np.minimum(a, 1 - a) * lu, np.minimum(b, 1 - b) * lv)
        img[m] = s[m] * shade; zb[m] = t[m]; ao[m] = (1 - occl * np.clip(1 - d / width, 0, 1) ** 2)[m]

    Wd, L, Hc = R["width"], R["length"], R["height"]
    tx = lambda k, col: load_tex(base, T.get(k), col)
    rect((0, 0, 0), (Wd, 0, 0), (0, L, 0), tx("floor", (40, 25, 70)), occl=0.35, width=0.5)
    rect((0, 0, Hc), (Wd, 0, 0), (0, L, 0), tx("ceiling", (30, 34, 52)), occl=0)
    A = R.get("alcove")  # {"x0":3,"x1":9,"depth":0.6,"height":3.6}
    yfar = A["depth"] if A else 0
    rect((0, yfar, 0), (0, L - yfar, 0), (0, 0, Hc), tx("long_wall", (40, 30, 140)))
    rect((Wd, L, 0), (0, -(L - yfar), 0), (0, 0, Hc), tx("long_wall", (40, 30, 140)))
    rect((Wd, L, 0), (-Wd, 0, 0), (0, 0, Hc), tx("near_wall", (40, 30, 140)))
    if A:
        x0, x1, dp, oh = A["x0"], A["x1"], A["depth"], A["height"]
        rect((0, dp, 0), (x0, 0, 0), (0, 0, Hc), tx("pier", (40, 30, 140)), shade=1.1)
        rect((Wd, dp, 0), (-(Wd - x1), 0, 0), (0, 0, Hc), tx("pier", (40, 30, 140)), shade=1.1)
        rect((x0, dp, 0), (0, -dp, 0), (0, 0, oh), tx("return", (35, 25, 110)), shade=0.8)
        rect((x1, 0, 0), (0, dp, 0), (0, 0, oh), tx("return", (35, 25, 110)), shade=0.8)
        rect((x0, 0, 0), (x1 - x0, 0, 0), (0, 0, oh), tx("alcove", (25, 15, 120)), occl=0.3, width=0.25)
        rect((x0, dp, oh), (x1 - x0, 0, 0), (0, 0, Hc - oh), tx("header", (40, 30, 140)))
        rect((x0, 0, oh), (x1 - x0, 0, 0), (0, dp, 0), tx("soffit", (14, 14, 30)), occl=0)
        rect((x0, 0, 0), (x1 - x0, 0, 0), (0, dp, 0), tx("floor", (40, 25, 70)), occl=0.3, width=0.3)
    else:
        rect((0, 0, 0), (Wd, 0, 0), (0, 0, Hc), tx("far_wall", (40, 30, 140)))
    cz = Hc - R.get("cornice_height", 0.38); cd = R.get("cornice_depth", 0.32); ct = tx("cornice", (60, 120, 160))
    for P0, U, inw in (((0, yfar, 0), (0, L - yfar, 0), (1, 0, 0)), ((Wd, L, 0), (0, -(L - yfar), 0), (-1, 0, 0)),
                       ((0, yfar, 0), (Wd, 0, 0), (0, 1, 0)), ((Wd, L, 0), (-Wd, 0, 0), (0, -1, 0))):
        rect(np.array(P0) + [0, 0, cz], U, np.array(inw) * cd + [0, 0, Hc - cz], ct, shade=0.8, occl=0.15, width=0.05)
    img *= ao[..., None]
    hit = cam + D * np.where(zb < 1e8, zb, 0)[..., None]
    lc = np.array(cfg.get("light_centre", [Wd / 2, L / 2, Hc - 1]), np.float32)
    img *= np.clip(1.15 - 0.045 * np.linalg.norm(hit - lc, axis=-1), 0.55, 1.1)[..., None]
    vg = 1 - 0.26 * (((uu - W_ / 2) / (W_ / 2)) ** 2 * 0.7 + ((vv - H_ / 2) / (H_ / 2)) ** 2 * 0.5)
    img *= np.clip(vg, 0.45, 1)[..., None]
    img += np.random.default_rng(1).normal(0, 2.0, (H_, W_, 1)).astype(np.float32)
    cv2.imwrite(out_path, np.clip(img, 0, 255).astype(np.uint8)); print("wrote", out_path)

if __name__ == "__main__":
    if len(sys.argv) != 3: sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
