#!/usr/bin/env python3
"""Build the second half of a side walk cycle by swapping upper bodies between frames.

Seen from the side the two halves of a walk differ mostly in the arm swing. Gemini kept copying
its reference instead of moving the arms, so frames 5 and 8 are composed here:
  frame 5 = upper body of frame 4 (weapon arm forward) + legs of frame 1
  frame 8 = upper body of frame 1 (weapon arm back)    + legs of frame 4
Frames must be head-aligned on the same canvas (pixelize.py --align head).

Arm/blade pixels that hang below the cut are moved with their upper body: removed from the leg
frame (filled from the neighbouring trouser pixels) and drawn over the new legs.
"""
import argparse
import numpy as np
from PIL import Image


def lum(rgb):
    return rgb[..., 0] * 0.3 + rgb[..., 1] * 0.59 + rgb[..., 2] * 0.11


def arm_mask(img, cut, box):
    """Pixels below the cut, inside box, that belong to hand/blade (not trousers or outline)."""
    x0, y0, x1, y1 = box
    m = np.zeros(img.shape[:2], bool)
    sub = img[y0:y1, x0:x1]
    rgb = sub[..., :3].astype(int)
    bright = (lum(rgb) > 62) | ((rgb[..., 0] - rgb[..., 2]) > 45)
    m[y0:y1, x0:x1] = bright & (sub[..., 3] > 0)
    m[:cut] = False
    # grow by one pixel to take the blade's own dark outline with it
    g = m.copy()
    g[1:] |= m[:-1]; g[:-1] |= m[1:]; g[:, 1:] |= m[:, :-1]; g[:, :-1] |= m[:, 1:]
    return g & (img[..., 3] > 0) & (np.arange(img.shape[0])[:, None] >= cut)


def fill_from_neighbours(img, mask):
    """Replace masked pixels with the nearest unmasked opaque pixel on the same row
    when the pixel is enclosed on both sides by body; otherwise make it transparent."""
    out = img.copy()
    h, w = mask.shape
    for y in range(h):
        xs = np.nonzero(mask[y])[0]
        for x in xs:
            left = next((i for i in range(x - 1, -1, -1) if not mask[y, i]), None)
            right = next((i for i in range(x + 1, w) if not mask[y, i]), None)
            lo = left is not None and img[y, left, 3] > 0
            ro = right is not None and img[y, right, 3] > 0
            if lo and ro:
                src = left if x - left <= right - x else right
                out[y, x] = img[y, src]
            elif lo or ro:
                src = left if lo else right
                # inside the leg only if more body continues past the source pixel
                nxt = src - 1 if lo else src + 1
                out[y, x] = img[y, src] if 0 <= nxt < w and img[y, nxt, 3] > 0 else 0
            else:
                out[y, x] = 0
    return out


def trim_hip(legs, cut, rows=6, outline=(11, 13, 18, 255)):
    """Remove leftovers of the old hand/blade sticking out behind the hip just below the cut.

    The back edge of the hip is taken from the trousers a few rows lower, where no hand was;
    pixels behind it are cleared and the new edge gets the dark outline.
    """
    ref = [np.nonzero(legs[y, :, 3] > 0)[0] for y in range(cut + rows, cut + rows + 3)]
    ref = [r.min() for r in ref if len(r)]
    if not ref:
        return legs
    edge = min(ref)
    out = legs.copy()
    for y in range(cut, cut + rows):
        out[y, :edge] = 0
        xs = np.nonzero(out[y, :, 3] > 0)[0]
        if len(xs):
            out[y, xs.min()] = outline
    return out


def compose(upper, lower, cut, box_upper, box_lower):
    up_arm = arm_mask(upper, cut, box_upper)
    low_arm = arm_mask(lower, cut, box_lower)
    legs = trim_hip(fill_from_neighbours(lower, low_arm), cut)
    out = legs.copy()
    out[:cut] = upper[:cut]
    out[up_arm] = upper[up_arm]
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--frames", default="art/sprites/player/frames/walk-right-{}.png")
    ap.add_argument("--cut", type=int, default=88, help="first row that belongs to the legs")
    ap.add_argument("--box1", default="4,84,36,106", help="x0,y0,x1,y1 of frame 1 hand+blade below the cut")
    ap.add_argument("--box4", default="30,84,62,94", help="x0,y0,x1,y1 of frame 4 hand+blade below the cut")
    args = ap.parse_args()
    f = {i: np.array(Image.open(args.frames.format(i)).convert("RGBA")) for i in (1, 2, 3, 4)}
    b1 = tuple(int(v) for v in args.box1.split(","))
    b4 = tuple(int(v) for v in args.box4.split(","))
    frames = {
        5: compose(f[4], f[1], args.cut, b4, b1),
        6: f[2], 7: f[3],
        8: compose(f[1], f[4], args.cut, b1, b4),
    }
    for i, a in frames.items():
        Image.fromarray(a, "RGBA").save(args.frames.format(i))
        print(args.frames.format(i))


if __name__ == "__main__":
    main()
