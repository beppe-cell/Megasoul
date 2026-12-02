#!/usr/bin/env python3
"""Closed fists gripping an object, as small pixel-art stamps, recoloured per frame.

A relaxed open hand cannot hold anything convincingly: the stamp REPLACES the hand. Each stamp is
an ASCII map drawn with the wrist at the top centre and the forearm coming from above:
  o outline   s skin   h skin light   d skin shadow
  r handle red   R handle dark   g slider grey   b blade light   k blade dark   . empty
Colours come from the frame itself (outline and three skin tones sampled around the hand) and
from the cutter sprite (red, grey, blade). Stamps turn in 90-degree steps to follow the forearm.

  from gripkit import stamp_grip;  stamp_grip(canvas, frame, wrist_xy, direction, arm_colours)
"""
import numpy as np

# fist holding a box cutter: knuckles at the front, thumb wrapped over, blade out of the bottom
CUTTER_FIST = [
    "..osso..",
    ".oshhso.",
    "oshhssdo",
    "oshsssdo",
    "osdssddo",
    ".oddddo.",
    "..orRo..",
    "..orRo..",
    "..ogRo..",
    "..orRo..",
    "..obko..",
    "..obko..",
    "...bo...",
    "...o....",
]
BLADE = {"r": (178, 34, 38), "R": (112, 20, 26), "g": (120, 118, 122), "b": (214, 204, 186),
         "k": (140, 132, 122)}


def skin_tones(frame, arm_cols):
    """outline, shadow, mid, light from the arm's own pixels and the frame's darkest outline."""
    cols = np.asarray(arm_cols)[:, :3].astype(float)
    lum = cols @ np.array([.3, .59, .11])
    o = np.argsort(lum)
    pick = lambda q: tuple(int(v) for v in cols[o[min(len(o) - 1, int(q * (len(o) - 1)))]])  # noqa: E731
    a = frame[..., :3].astype(float); al = frame[..., 3] > 0
    lumf = a @ np.array([.3, .59, .11]); lumf[~al] = 999
    oy, ox = np.unravel_index(np.argmin(lumf), lumf.shape)
    return {"o": tuple(int(v) for v in frame[oy, ox, :3]), "d": pick(.15), "s": pick(.5), "h": pick(.88)}


def stamp_grip(canvas, frame, wrist, direction, arm_cols, stamp=CUTTER_FIST, flip=False):
    """Draw the fist stamp with its wrist (top centre) at `wrist`, turned towards `direction`
    (the forearm, elbow -> hand). It covers the old open hand."""
    dx, dy = direction
    k = {(0, 1): 0, (1, 0): 1, (0, -1): 2, (-1, 0): 3}[
        max(((0, 1), (1, 0), (0, -1), (-1, 0)), key=lambda v: v[0] * dx + v[1] * dy)]
    g = np.array([list(r) for r in stamp])
    mark = np.zeros(g.shape, bool); mark[0, len(stamp[0]) // 2] = True     # wrist cell
    # np.rot90 turns counter-clockwise: the stamp's 'down' goes to +x, -y, -x for k = 1, 2, 3
    g = np.rot90(g, k); mark = np.rot90(mark, k)
    if flip:
        g = g[:, ::-1]; mark = mark[:, ::-1]
    ay, ax = [int(v[0]) for v in np.nonzero(mark)]
    pal = dict(skin_tones(frame, arm_cols)); pal.update(BLADE)
    wx, wy = wrist
    H, W = canvas.shape[:2]
    for yy in range(g.shape[0]):
        for xx in range(g.shape[1]):
            ch = g[yy, xx]
            if ch == ".":
                continue
            ty, tx = int(round(wy + yy - ay)), int(round(wx + xx - ax))
            if 0 <= ty < H and 0 <= tx < W:
                canvas[ty, tx] = list(pal[ch]) + [255]
