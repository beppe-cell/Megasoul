#!/usr/bin/env python3
"""Turn a Nano Banana (Gemini image) output into game-ready MEGASOUL pixel art.

Generated "pixel art" is high-res, anti-aliased and has no real alpha. This script:
  1. removes the flat background (magenta #FF00FF by default) with a border flood fill,
  2. splits a sheet into poses by empty columns (generated grids drift, so no fixed cells),
  3. downsamples each pose to the true pixel grid with a majority (mode) filter,
  4. snaps every colour to the project palette (art/palette/mega32.hex),
  5. pastes each pose on a fixed canvas with a shared bottom-centre anchor.

Tile mode skips background removal and anchoring and makes a square texture instead.

Examples:
  python tools/pixelize.py art/raw/player-turnaround.png --grid auto \
      --palette art/palette/player.hex --names front,back,right --out art/sprites/player
  python tools/pixelize.py art/raw/floor-corsie.png --mode tile --size 64x64 \
      --out art/textures/floor-corsie.png
"""
from __future__ import annotations

import argparse
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_PALETTE = os.path.join(HERE, "..", "art", "palette", "mega32.hex")
SENTINEL = (1, 254, 3)


def load_palette(path: str) -> np.ndarray:
    cols = []
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip().lstrip("#")
            if len(line) == 6:
                cols.append([int(line[i:i + 2], 16) for i in (0, 2, 4)])
    if not cols:
        sys.exit(f"palette {path} is empty")
    return np.array(cols, dtype=np.int32)


def parse_hex(value: str) -> tuple[int, int, int]:
    v = value.lstrip("#")
    return tuple(int(v[i:i + 2], 16) for i in (0, 2, 4))  # type: ignore[return-value]


def remove_background(img: Image.Image, key: str, tol: int) -> np.ndarray:
    """Return an RGBA array with the background made transparent."""
    rgba = np.array(img.convert("RGBA"))
    if (rgba[..., 3] < 128).mean() > 0.05:  # real alpha already present
        rgba[..., 3] = np.where(rgba[..., 3] >= 128, 255, 0)
        return rgba
    rgb = img.convert("RGB")
    if key == "auto":
        border = np.concatenate([np.array(rgb)[0], np.array(rgb)[-1],
                                 np.array(rgb)[:, 0], np.array(rgb)[:, -1]])
        keyc = tuple(int(c) for c in np.median(border, axis=0))
    else:
        keyc = parse_hex(key)
    w, h = rgb.size
    padded = Image.new("RGB", (w + 2, h + 2), keyc)
    padded.paste(rgb, (1, 1))
    ImageDraw.floodfill(padded, (0, 0), SENTINEL, thresh=tol)
    filled = np.array(padded)[1:-1, 1:-1]
    bg = np.all(filled == SENTINEL, axis=-1)
    # Also drop isolated key-coloured pixels left inside (chroma spill), magenta only.
    if key != "auto" or keyc == (255, 0, 255):
        arr = np.array(rgb, dtype=np.int32)
        dist = np.abs(arr - np.array(keyc)).sum(-1)
        bg |= dist < tol
        # magenta spill on anti-aliased / JPEG edges: red and blue both well above green
        if keyc == (255, 0, 255):
            r, g_, b = arr[..., 0], arr[..., 1], arr[..., 2]
            bg |= (r - g_ > 60) & (b - g_ > 60) & (np.abs(r - b) < 90)
    rgba[..., 3] = np.where(bg, 0, 255)
    return rgba


def split_poses(rgba: np.ndarray, min_gap: int) -> list[tuple[int, int]]:
    cols = (rgba[..., 3] > 0).any(axis=0)
    spans, start, gap = [], None, 0
    for x, filled in enumerate(cols):
        if filled:
            if start is None:
                start = x
            gap = 0
        elif start is not None:
            gap += 1
            if gap >= min_gap:
                spans.append((start, x - gap + 1))
                start, gap = None, 0
    if start is not None:
        spans.append((start, len(cols) - gap))
    # drop specks narrower than 2% of the widest pose
    if spans:
        widest = max(b - a for a, b in spans)
        spans = [s for s in spans if s[1] - s[0] >= widest * 0.02]
    return spans


def bbox(rgba: np.ndarray) -> tuple[int, int, int, int]:
    ys, xs = np.nonzero(rgba[..., 3] > 0)
    return xs.min(), ys.min(), xs.max() + 1, ys.max() + 1


def detect_grid(rgba: np.ndarray, lo: float = 3.0, hi: float = 40.0) -> tuple[float, float, float]:
    """Find the drawn pixel size of a generated image and the grid offset on each axis.

    Edges between drawn pixels repeat every `p` source pixels. Score each candidate period by
    how well edge positions line up (a Fourier coefficient), then keep the largest period whose
    score is near the best one, so the half-period harmonic is not chosen.
    """
    rgb = rgba[..., :3].astype(np.int32)
    ex = (np.abs(np.diff(rgb, axis=1)).sum(-1) > 60).sum(0).astype(float)
    ey = (np.abs(np.diff(rgb, axis=0)).sum(-1) > 60).sum(1).astype(float)
    both = ex.sum() + ey.sum()
    cands = np.arange(lo, hi, 0.01)
    scores = []
    for p in cands:
        sx = (ex * np.exp(2j * np.pi * (np.arange(len(ex)) + 1) / p)).sum()
        sy = (ey * np.exp(2j * np.pi * (np.arange(len(ey)) + 1) / p)).sum()
        scores.append((abs(sx) + abs(sy)) / both)
    scores = np.array(scores)
    good = cands[scores >= scores.max() * 0.85]
    p = float(good.max())
    def offset(e):
        s = (e * np.exp(2j * np.pi * (np.arange(len(e)) + 1) / p)).sum()
        return (-np.angle(s) / (2 * np.pi) * p) % p
    return p, offset(ex), offset(ey)


def grid_edges(length: int, p: float, off: float) -> np.ndarray:
    edges = np.arange(off - p if off > 0 else off, length + p, p)
    edges = np.clip(np.round(edges).astype(int), 0, length)
    return np.unique(edges)


def mode_downsample(rgba: np.ndarray, out_w: int, out_h: int, alpha_cut: float,
                    xs: np.ndarray | None = None, ys: np.ndarray | None = None) -> np.ndarray:
    """Majority colour per output cell; transparent when under alpha_cut coverage."""
    h, w = rgba.shape[:2]
    if ys is None:
        ys = np.linspace(0, h, out_h + 1).astype(int)
    if xs is None:
        xs = np.linspace(0, w, out_w + 1).astype(int)
    out_h, out_w = len(ys) - 1, len(xs) - 1
    out = np.zeros((out_h, out_w, 4), dtype=np.uint8)
    for j in range(out_h):
        for i in range(out_w):
            cell = rgba[ys[j]:max(ys[j + 1], ys[j] + 1), xs[i]:max(xs[i + 1], xs[i] + 1)]
            opaque = cell[..., 3] > 0
            if opaque.mean() < alpha_cut:
                continue
            px = cell[opaque][:, :3] // 8  # bucket near-duplicate colours
            keys = px[:, 0].astype(np.int32) << 10 | px[:, 1].astype(np.int32) << 5 | px[:, 2]
            vals, counts = np.unique(keys, return_counts=True)
            win = vals[counts.argmax()]
            sel = cell[opaque][keys == win][:, :3].mean(axis=0)
            out[j, i, :3] = sel.astype(np.uint8)
            out[j, i, 3] = 255
    return out


def snap_palette(rgba: np.ndarray, pal: np.ndarray) -> np.ndarray:
    rgb = rgba[..., :3].astype(np.int32)
    # weighted RGB distance (rough perceptual weighting)
    wts = np.array([3, 4, 2])
    d = (((rgb[..., None, :] - pal[None, None, :, :]) ** 2) * wts).sum(-1)
    idx = d.argmin(-1)
    out = rgba.copy()
    out[..., :3] = pal[idx].astype(np.uint8)
    out[out[..., 3] == 0] = 0  # transparent pixels carry no colour
    return out


def build_palette(rgba: np.ndarray, n: int, out: str) -> np.ndarray:
    """Median-cut palette from the opaque pixels of an approved seed, saved as .hex."""
    px = rgba[rgba[..., 3] > 0][:, :3]
    strip = Image.fromarray(px.reshape(1, -1, 3).astype(np.uint8), "RGB")
    q = strip.quantize(colors=n, method=Image.Quantize.MEDIANCUT)
    pal = np.array(q.getpalette()[:3 * n], dtype=np.int32).reshape(-1, 3)
    used = sorted(set(np.array(q).ravel().tolist()))
    pal = pal[used]
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    with open(out, "w", encoding="utf-8") as fh:
        fh.write("\n".join("%02x%02x%02x" % tuple(c) for c in pal) + "\n")
    print(f"palette: {len(pal)} colours saved to {out}", file=sys.stderr)
    return pal


def run_sprite(args, img, pal):
    cw, ch = args.size
    rgba = remove_background(img, args.key, args.tol)
    if not (rgba[..., 3] > 0).any():
        sys.exit("nothing left after background removal: check --key/--tol")
    if args.grid:
        if args.grid == "auto":
            p, ox, oy = detect_grid(np.array(img.convert("RGBA")))
        else:
            p, ox, oy = float(args.grid), 0.0, 0.0
        xs = grid_edges(rgba.shape[1], p, ox)
        ys = grid_edges(rgba.shape[0], p, oy)
        rgba = mode_downsample(rgba, 0, 0, args.alpha_cut, xs, ys)
        args.px = 1.0
        if args.gap == 12:  # default is for source pixels; native grid gaps are much smaller
            args.gap = 2
        print(f"grid: drawn pixel = {p:.2f} source px, native image {rgba.shape[1]}x{rgba.shape[0]}",
              file=sys.stderr)
    spans = split_poses(rgba, args.gap) if args.split else [(0, rgba.shape[1])]
    want = len(args.names.split(",")) if args.names else 0
    seams = {}
    while args.split and want and len(spans) < want:
        # poses that touch: cut the widest span along the top-to-bottom path that crosses the
        # fewest opaque pixels (a seam, allowed to drift one column per row)
        k = max(range(len(spans)), key=lambda i: spans[i][1] - spans[i][0])
        a, b = spans[k]
        cost = (rgba[:, a:b, 3] > 0).astype(float) * 1000
        lo, hi = (b - a) // 4, 3 * (b - a) // 4
        cost[:, :lo] += 1e6; cost[:, hi:] += 1e6
        acc = cost.copy()
        for y in range(1, acc.shape[0]):
            prev = acc[y - 1]
            best = np.minimum(prev, np.minimum(np.r_[np.inf, prev[:-1]], np.r_[prev[1:], np.inf]))
            acc[y] += best
        seam = [int(np.argmin(acc[-1]))]
        for y in range(acc.shape[0] - 1, 0, -1):
            x = seam[-1]
            cand = [(acc[y - 1, xx], xx) for xx in (x - 1, x, x + 1) if 0 <= xx < acc.shape[1]]
            seam.append(min(cand)[1])
        seam = np.array(seam[::-1]) + a
        c = int(np.median(seam))
        seams[(a, c)] = ("left", seam)
        seams[(c, b)] = ("right", seam)
        spans[k:k + 1] = [(a, c), (c, b)]
        print(f"note: split touching poses along a seam near column {c}", file=sys.stderr)
    poses, bottoms = [], []
    for a, b in spans:
        if (a, b) in seams:
            side, seam = seams[(a, b)]
            lo_s, hi_s = int(seam.min()), int(seam.max()) + 1
            a2, b2 = (a, hi_s) if side == "left" else (lo_s, b)
            part = rgba[:, a2:b2].copy()
            cols = np.arange(a2, b2)[None, :]
            keep = cols < seam[:, None] if side == "left" else cols >= seam[:, None]
            part[~keep] = 0
        else:
            part = rgba[:, a:b]
        x0, y0, x1, y1 = bbox(part)
        poses.append(part[y0:y1, x0:x1])
        bottoms.append(y1)
    ground = max(bottoms)
    # one shared scale for every pose: tallest pose fills the canvas height minus margin
    tallest = max(p.shape[0] for p in poses)
    widest = max(p.shape[1] for p in poses)
    usable_h = ch - args.margin_top
    if args.px:
        src_per_px = args.px
    elif args.content_height:
        src_per_px = tallest / args.content_height
    else:
        src_per_px = max(tallest / usable_h, widest / cw)
    print(f"scale: {src_per_px:.3f} source px per game px (reuse with --px to keep frames consistent)",
          file=sys.stderr)
    names = args.names.split(",") if args.names else [str(i) for i in range(len(poses))]
    if len(names) != len(poses):
        print(f"warning: found {len(poses)} poses but {len(names)} names; using indexes",
              file=sys.stderr)
        names = [str(i) for i in range(len(poses))]
    os.makedirs(args.out, exist_ok=True)
    report, frames = [], []
    for name, pose in zip(names, poses):
        ow = max(1, round(pose.shape[1] / src_per_px))
        oh = max(1, round(pose.shape[0] / src_per_px))
        small = pose if args.px == 1.0 else mode_downsample(pose, ow, oh, args.alpha_cut)
        if args.make_palette:
            pal = build_palette(small, args.make_palette, args.palette_out)
            args.make_palette = 0
        if pal is not None:
            small = snap_palette(small, pal)
        canvas = np.zeros((ch, cw, 4), dtype=np.uint8)
        if args.align == "feet":
            low = small[oh - max(1, oh // 5):, :, 3] > 0  # feet = bottom fifth of the pose
            fx = np.nonzero(low)[1].mean() if low.any() else ow / 2
            x = int(round(cw / 2 - fx))
        elif args.align == "head":
            top = small[: max(1, oh // 4), :, 3] > 0  # head = top quarter of the pose
            hx = np.nonzero(top)[1].mean() if top.any() else ow / 2
            x = int(round(cw / 2 - hx))
        else:
            x = (cw - ow) // 2
        y = ch - oh
        if args.baseline == "common":  # keep jumps: feet above the shared ground stay above it
            y -= int(round((ground - bottoms[names.index(name)]) / src_per_px))
        if x < 0 or x + ow > cw:
            sys.exit(f"pose {name} does not fit {cw} px wide when aligned on the head: raise --size")
        if ow > cw or oh > ch:
            sys.exit(f"pose {name} is {ow}x{oh}, bigger than the {cw}x{ch} canvas: lower --px or raise --size")
        canvas[y:y + oh, x:x + ow] = small
        frames.append(canvas)
        path = os.path.join(args.out, f"{args.prefix}{name}.png")
        Image.fromarray(canvas, "RGBA").save(path)
        if args.mirror and name == args.mirror.split(":")[0]:
            mpath = os.path.join(args.out, f"{args.prefix}{args.mirror.split(':')[1]}.png")
            Image.fromarray(canvas[:, ::-1].copy(), "RGBA").save(mpath)
            report.append({"file": mpath, "mirror_of": path})
        if args.expect_height and abs(oh - args.expect_height) > args.expect_height * 0.04:
            print(f"warning: pose {name} is {oh} px tall, expected about {args.expect_height}: "
                  "Gemini drew it at a different pixel size; regenerate or pass --px", file=sys.stderr)
        colours = len({tuple(p) for p in canvas[canvas[..., 3] > 0][:, :3]})
        report.append({"file": path, "content": f"{ow}x{oh}", "canvas": f"{cw}x{ch}",
                       "colours": colours})
    if args.strip:
        strip = np.concatenate(frames, axis=1)
        Image.fromarray(strip, "RGBA").save(args.strip)
        report.append({"strip": args.strip, "frames": len(frames), "frame_size": f"{cw}x{ch}"})
    return report


def run_tile(args, img, pal):
    cw, ch = args.size
    rgba = np.array(img.convert("RGBA"))
    rgba[..., 3] = 255
    small = snap_palette(mode_downsample(rgba, cw, ch, 0.0), pal)
    out = args.out if args.out.endswith(".png") else args.out + ".png"
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    Image.fromarray(small, "RGBA").save(out)
    rgb = small[..., :3].astype(int)
    seam = int(np.abs(rgb[0] - rgb[-1]).mean() + np.abs(rgb[:, 0] - rgb[:, -1]).mean())
    return [{"file": out, "canvas": f"{cw}x{ch}", "edge_mismatch": seam,
             "seamless_hint": "ok" if seam < 40 else "check the 3x3 repeat"}]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("input")
    ap.add_argument("--out", required=True, help="folder (sprite) or .png path (tile)")
    ap.add_argument("--mode", choices=["sprite", "tile"], default="sprite")
    ap.add_argument("--size", default="64x128", help="canvas WxH: 64x128 player (128x128 for wide moves), 64x64 tile")
    ap.add_argument("--palette", default=DEFAULT_PALETTE, help="hex palette file, or 'none'")
    ap.add_argument("--key", default="#FF00FF", help="background colour, or 'auto' from the border")
    ap.add_argument("--tol", type=int, default=90, help="background colour tolerance")
    ap.add_argument("--no-split", dest="split", action="store_false", help="treat the image as one pose")
    ap.add_argument("--gap", type=int, default=12, help="empty columns that separate two poses")
    ap.add_argument("--names", default="", help="comma list of pose names, left to right")
    ap.add_argument("--prefix", default="", help="filename prefix, e.g. player-walk-")
    ap.add_argument("--mirror", default="right:left", help="'src:dst' pose to mirror, '' to skip")
    ap.add_argument("--grid", default="", help="'auto' keeps the image's own drawn pixel grid (no rescale), or a pixel size")
    ap.add_argument("--make-palette", type=int, default=0, help="build an N-colour palette from this image (approved seed)")
    ap.add_argument("--palette-out", default="art/palette/player.hex")
    ap.add_argument("--align", choices=["head", "feet", "bbox"], default="head",
                    help="horizontal anchor: head for walks, feet for idles (feet must not slide)")
    ap.add_argument("--baseline", choices=["pose", "common"], default="pose",
                    help="common keeps each pose's height above the sheet's ground line (runs, jumps)")
    ap.add_argument("--expect-height", type=int, default=0, help="warn when a pose is not this tall (seed: 115)")
    ap.add_argument("--px", type=float, default=0, help="fixed source px per game px, shared by all strips of a character")
    ap.add_argument("--content-height", type=int, default=0, help="game height in px of the tallest pose")
    ap.add_argument("--strip", default="", help="also save all frames left to right in one PNG strip")
    ap.add_argument("--margin-top", type=int, default=0, help="empty rows kept above the tallest pose")
    ap.add_argument("--alpha-cut", type=float, default=0.5, help="cell coverage needed to be opaque")
    ap.add_argument("--preview", type=int, default=0, help="also save an xN nearest preview")
    args = ap.parse_args()
    args.size = tuple(int(v) for v in args.size.lower().split("x"))
    pal = None if args.palette == "none" or args.make_palette else load_palette(args.palette)
    img = Image.open(args.input)
    report = run_sprite(args, img, pal) if args.mode == "sprite" else run_tile(args, img, pal)
    if args.preview:
        for r in report:
            if "file" not in r:
                continue
            im = Image.open(r["file"])
            im.resize((im.width * args.preview, im.height * args.preview), Image.NEAREST).save(
                r["file"].replace(".png", f"@{args.preview}x.png"))
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
