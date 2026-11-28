#!/usr/bin/env python3
"""Final clean-up pass for pixel-art sprite frames (run it after any build).

Gemini frames and composed frames leave small defects. Passes, in order:
  1. specks: detached bits smaller than MIN_BIT pixels are removed;
  2. pin-holes: a transparent pixel boxed in by the sprite within 3 px on all four sides is filled;
  3. slits: horizontal or vertical see-through gaps of 1-2 px inside the body are closed;
  4. spurs: single dark pixels sticking out of the outline (one neighbour) are removed;
  5. outline: every edge pixel that is not dark becomes outline colour, so cut edges (left by
     compositing or prop removal) get the same dark contour as Gemini's drawing.

  python tools/spriteclean.py               # every strip in animations.json + its frames
  python tools/spriteclean.py a.png b.png   # given frames
"""
import json
import os
import sys

import numpy as np
from PIL import Image

OUTLINE = (11, 13, 18, 255)
MIN_BIT = 12
ANIM_JSON = "art/sprites/player/animations.json"


def lum(a):
    r = a[..., :3].astype(int)
    return r[..., 0] * .3 + r[..., 1] * .59 + r[..., 2] * .11


def neighbours4(op):
    n = np.zeros(op.shape, int)
    n[1:] += op[:-1]; n[:-1] += op[1:]; n[:, 1:] += op[:, :-1]; n[:, :-1] += op[:, 1:]
    return n


def components(op):
    from collections import deque
    h, w = op.shape
    lab = np.zeros((h, w), int)
    sizes = [0]
    for y in range(h):
        for x in range(w):
            if op[y, x] and not lab[y, x]:
                k = len(sizes); lab[y, x] = k; q = deque([(y, x)]); n = 0
                while q:
                    cy, cx = q.popleft(); n += 1
                    for dy in (-1, 0, 1):
                        for dx in (-1, 0, 1):
                            ny, nx = cy + dy, cx + dx
                            if 0 <= ny < h and 0 <= nx < w and op[ny, nx] and not lab[ny, nx]:
                                lab[ny, nx] = k; q.append((ny, nx))
                sizes.append(n)
    return lab, sizes


def clean_frame(a):
    a = a.copy()
    a[a[..., 3] < 128] = 0
    a[a[..., 3] >= 128, 3] = 255
    h, w = a.shape[:2]
    # 1. specks
    op = a[..., 3] > 0
    lab, sizes = components(op)
    for k in range(1, len(sizes)):
        if sizes[k] < MIN_BIT:
            a[lab == k] = 0
    # 2. pin-holes and 3. slits (1-2 px) inside the body
    for _ in range(2):
        op = a[..., 3] > 0
        for y in range(3, h - 3):
            for x in range(3, w - 3):
                if op[y, x]:
                    continue
                left, right = op[y, x - 3:x], op[y, x + 1:x + 4]
                up, down = op[y - 3:y, x], op[y + 1:y + 4, x]
                boxed = left.any() and right.any() and up.any() and down.any()
                hslit = op[y, x - 1] and (op[y, x + 1] or op[y, x + 2]) and (op[y - 1, x] or op[y + 1, x])
                vslit = op[y - 1, x] and (op[y + 1, x] or op[y + 2, x]) and (op[y, x - 1] or op[y, x + 1])
                if boxed or hslit or vslit:
                    src = (y, x - 1) if op[y, x - 1] else (y - 1, x) if op[y - 1, x] else \
                        (y, x + 1) if op[y, x + 1] else (y + 1, x)
                    a[y, x] = a[src]
    # 3b. waist gaps: shirt above, trousers below, up to 7 rows of nothing in between
    r = a[..., :3].astype(int)
    op = a[..., 3] > 0
    shirt = op & (r[..., 0] > 70) & (r[..., 1] < 70) & (r[..., 0] - r[..., 2] > 30)
    trousers = op & (lum(a) < 60) & (r[..., 2] >= r[..., 0] - 10)
    for x in range(w):
        col = op[:, x]
        y = 0
        while y < h:
            if not col[y]:
                y0 = y
                while y < h and not col[y]:
                    y += 1
                gap = y - y0
                if 0 < gap <= 7 and y0 >= 3 and y < h:
                    above = shirt[max(y0 - 3, 0):y0, x].any() or (op[y0 - 1, x] and shirt[max(y0 - 6, 0):y0, x].any())
                    below = trousers[y:min(y + 3, h), x].any()
                    if above and below:
                        a[y0:y, x] = a[y0 - 1, x]
                        op[y0:y, x] = True
            else:
                y += 1
    # 3c. thin horizontal slits (any width, 1 px tall) and notches: a see-through pixel with body
    #     right above and below, or with at least 6 of its 8 neighbours opaque, is body
    for _ in range(4):
        op = a[..., 3] > 0
        n8 = np.zeros(op.shape, int)
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                if dy or dx:
                    n8 += np.roll(np.roll(op, dy, 0), dx, 1)
        ab = np.zeros(op.shape, bool)
        ab[1:-1] = op[:-2] & op[2:]
        fill = ~op & (ab | (n8 >= 6))
        fill[0, :] = fill[-1, :] = False; fill[:, 0] = fill[:, -1] = False
        if not fill.any():
            break
        for y, x in zip(*np.nonzero(fill)):
            src = (y - 1, x) if op[y - 1, x] else (y + 1, x) if op[y + 1, x] else \
                (y, x - 1) if op[y, x - 1] else (y, x + 1)
            a[y, x] = a[src]
    # 4. spurs
    for _ in range(2):
        op = a[..., 3] > 0
        spur = op & (neighbours4(op) <= 1) & (lum(a) < 60)
        a[spur] = 0
    # 5. outline on every edge pixel that is not already dark
    op = a[..., 3] > 0
    edge = op & (neighbours4(op) < 4)
    edge[0, :] = edge[-1, :] = False
    a[edge & (lum(a) > 50)] = OUTLINE
    return a


def clean_strip(path, fw):
    im = np.array(Image.open(path).convert("RGBA"))
    n = im.shape[1] // fw
    for i in range(n):
        im[:, i * fw:(i + 1) * fw] = clean_frame(im[:, i * fw:(i + 1) * fw])
    Image.fromarray(im, "RGBA").save(path)
    return n


def main():
    if len(sys.argv) > 1:
        for p in sys.argv[1:]:
            Image.fromarray(clean_frame(np.array(Image.open(p).convert("RGBA"))), "RGBA").save(p)
        return
    data = json.load(open(ANIM_JSON, encoding="utf-8"))
    for name, e in data["animations"].items():
        fw = e.get("frame_size", [64, 128])[0]
        n = clean_strip(e["strip"], fw)
        print(f"{name}: {n} frames cleaned")
        # refresh the preview GIF of the animation
        im = Image.open(e["strip"]).convert("RGBA")
        g = []
        for i in range(n):
            b = Image.new("RGBA", (fw, im.height), (46, 48, 56, 255))
            b.alpha_composite(im.crop((i * fw, 0, (i + 1) * fw, im.height)))
            g.append(b.convert("RGB").resize((fw * 3, im.height * 3), Image.NEAREST))
        g[0].save("art/preview-" + name.replace("_", "-") + ".gif", save_all=True, append_images=g[1:],
                  duration=e["duration_ms"], loop=0)
    frames = [f for f in __import__("glob").glob("art/sprites/player/frames/*.png") if "@" not in f]
    for p in frames:
        Image.fromarray(clean_frame(np.array(Image.open(p).convert("RGBA"))), "RGBA").save(p)
    print(len(frames), "single frames cleaned")


if __name__ == "__main__":
    main()
