#!/usr/bin/env python3
"""Build the second half of a front or back walk cycle by mirroring only the legs.

Seen from the front, the second half of a step is the first half with the other leg forward.
Mirroring the whole sprite would move the weapon to the other hand, so only the trousers and
shoes below the shirt are mirrored around the waist centre; head, torso, arms, hands and the
weapon stay where they are.

  python tools/legmirror.py --frames art/sprites/player/frames/walk-front-{}.png
"""
import argparse
import numpy as np
from PIL import Image


def lum(rgb):
    return rgb[..., 0] * 0.3 + rgb[..., 1] * 0.59 + rgb[..., 2] * 0.11


def waist_row(img):
    """First row below the shirt: the last row where red shirt pixels dominate, plus one."""
    rgb = img[..., :3].astype(int)
    red = (rgb[..., 0] > 110) & (rgb[..., 1] < 80) & (img[..., 3] > 0)
    rows = np.nonzero(red.sum(1) >= 6)[0]
    if not len(rows):  # no red shirt (enemies in other clothes): use 60% of the height
        return int(img.shape[0] * .6)
    return int(rows.max()) + 1


def mirror_legs(img, pad=2):
    h, w = img.shape[:2]
    cut = waist_row(img)
    rgb = img[..., :3].astype(int)
    opaque = img[..., 3] > 0
    # trousers are navy, shoes and outline neutral: anything reddish (blade, handle) is not leg
    dark = (lum(rgb) <= 62) & ((rgb[..., 0] - rgb[..., 2]) <= 12)
    # dark maroon outline of the red blade/handle is not trouser, but only right next to the blade
    blade = opaque & ((rgb[..., 0] - rgb[..., 2]) > 45) & (rgb[..., 0] > 90)
    nb = blade.copy()
    for _ in range(3):
        g2 = nb.copy()
        g2[1:] |= nb[:-1]; g2[:-1] |= nb[1:]; g2[:, 1:] |= nb[:, :-1]; g2[:, :-1] |= nb[:, 1:]
        nb = g2
    maroon = ((rgb[..., 0] - rgb[..., 2]) > 4) & ((rgb[..., 0] - rgb[..., 1]) > 8)
    dark &= ~(maroon & nb)
    # leg span measured low on the legs, where no hands hang beside them
    probe = range(min(h - 1, cut + 22), min(h, cut + 26))
    spans = [np.nonzero(opaque[y])[0] for y in probe]
    spans = [s for s in spans if len(s)]
    lo = min(s.min() for s in spans) - pad
    hi = max(s.max() for s in spans) + pad
    xc_row = np.nonzero(opaque[cut + 1])[0]
    legs_x = xc_row[(xc_row >= lo) & (xc_row <= hi)]
    xc = (legs_x.min() + legs_x.max()) / 2.0
    cols = np.arange(w)
    in_span = (cols >= lo) & (cols <= hi)
    # outline pixels of hands and blade lying over the trousers stay with the hand/blade
    other = opaque & ~dark
    near = other.copy()
    for _ in range(2):
        g = near.copy()
        g[1:] |= near[:-1]; g[:-1] |= near[1:]; g[:, 1:] |= near[:, :-1]; g[:, :-1] |= near[:, 1:]
        near = g
    trousers = dark & opaque & ~(near & (lum(rgb) < 30))
    leg = np.zeros((h, w), bool)
    leg[cut:] = trousers[cut:] & in_span[None, :]
    # rebuild the trouser pixels hidden under the hand/blade before mirroring, otherwise the
    # hidden patch becomes a hole on the other leg
    leg0 = leg.copy()
    legimg = img.copy()
    legimg[~leg] = 0
    # the blade may also hide the outer edge of a leg: take the edge from nearby rows
    lmin = np.full(h, w); rmax = np.full(h, -1)
    for y in range(cut, h):
        lx = np.nonzero(leg0[y])[0]
        if len(lx):
            lmin[y], rmax[y] = lx.min(), lx.max()
    for y in range(cut, h):
        lx = np.nonzero(leg0[y])[0]
        if len(lx) < 2:
            continue
        win = slice(max(cut, y - 4), min(h, y + 5))
        x0, x1 = int(lmin[win].min()), int(rmax[win].max())
        for x in range(x0, x1 + 1):
            if leg[y, x] or not opaque[y, x]:
                continue
            nearest = lx[np.argmin(np.abs(lx - x))]
            edge = x <= lx.min() and x == x0 or x >= lx.max() and x == x1
            legimg[y, x] = (11, 13, 18, 255) if edge else img[y, nearest]
            leg[y, x] = True
    out = img.copy()
    out[cut:] = 0
    for y in range(cut, h):
        for x in np.nonzero(leg[y])[0]:
            mx = int(round(2 * xc - x))
            if 0 <= mx < w:
                out[y, mx] = legimg[y, x]
    rest = opaque & ~leg0
    rest[:cut] = False
    out[rest] = img[rest]
    # hand/blade outline pixels left behind where the old leg was become floating specks
    for _ in range(2):
        a = out[..., 3] > 0
        n = np.zeros((h, w), int)
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                if dy or dx:
                    n += np.roll(np.roll(a, dy, 0), dx, 1)
        speck = a & (n <= 2) & (lum(out[..., :3].astype(int)) < 40)
        speck[:cut] = False
        out[speck] = 0
    # close one- or two-pixel holes inside the trousers left where a hand used to cover them
    for y in range(cut, h):
        row = out[y, :, 3] > 0
        xs = np.nonzero(row)[0]
        for x in range(int(lo), int(hi) + 1):
            if 0 < x < w - 2 and not row[x] and row[x - 1] and (row[x + 1] or row[x + 2]):
                out[y, x] = out[y, x - 1]
                row[x] = True
    return out, cut, xc


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--frames", default="art/sprites/player/frames/walk-front-{}.png")
    ap.add_argument("--first", default="1,2,3,4", help="source frames, mirrored into the next ones")
    args = ap.parse_args()
    src = [int(v) for v in args.first.split(",")]
    for k, i in enumerate(src):
        img = np.array(Image.open(args.frames.format(i)).convert("RGBA"))
        out, cut, xc = mirror_legs(img)
        dst = args.frames.format(src[-1] + 1 + k)
        Image.fromarray(out, "RGBA").save(dst)
        print(f"{dst}: legs of frame {i} mirrored below row {cut} around x={xc:.1f}")


if __name__ == "__main__":
    main()
