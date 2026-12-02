#!/usr/bin/env python3
"""Hand-placed box cutter for single key frames: the hand is left exactly as drawn, the cutter's
handle comes out of the bottom of the fist (pinky side) and the blade follows; drawn pixel by pixel
with the cutter's own colours. Positions are given per frame by hand (fist bottom x, y, lean).

  python tools/handcut.py strip.png --fw 80 --keys "0:20,93,-0.15 4:21,94,-0.1" --out keys.png
"""
import argparse

import numpy as np
from PIL import Image

OUT = (11, 13, 18); RED = (178, 34, 38); RED_D = (112, 20, 26); GREY = (120, 118, 122)
BLADE = (214, 204, 186); BLADE_D = (140, 132, 122)


def draw_cutter(f, bx, by, lean=-.15, handle=5, blade=4):
    """Handle 2 px wide (light/dark red, grey slider) from the fist's bottom edge down, then the
    blade 1-2 px narrowing to a tip; heavy dark outline on both sides; lean = px sideways per row."""
    H, W = f.shape[:2]

    def put(x, y, col):
        if 0 <= y < H and 0 <= x < W:
            f[y, x] = list(col) + [255]
    for t in range(handle + blade + 1):
        y = by + t; x0 = bx + int(round(lean * t))
        if t < handle:
            put(x0 - 1, y, OUT); put(x0, y, GREY if t == 2 else RED); put(x0 + 1, y, RED_D); put(x0 + 2, y, OUT)
        elif t < handle + blade:
            put(x0 - 1, y, OUT); put(x0, y, BLADE); put(x0 + 1, y, BLADE_D if t < handle + blade - 1 else OUT)
            put(x0 + 2, y, OUT)
        else:
            put(x0, y, OUT)


def draw_cutter_fwd(f, x0, y0, slope=-.35, handle=5, blade=5, sign=1):
    """Cutter held forward: from the thumb side of the fist (x0, y0) towards +x (sign=1) or -x,
    rising `slope` px per column; handle red (slider grey), blade light, dark outline above and below."""
    H, W = f.shape[:2]

    def put(x, y, col):
        if 0 <= y < H and 0 <= x < W:
            f[y, x] = list(col) + [255]
    n = handle + blade
    for t in range(n + 1):
        x = x0 + sign * t; y = y0 + int(round(slope * t))
        if t == n:
            put(x, y, OUT); put(x, y + 1, OUT); continue
        put(x, y - 1, OUT); put(x, y + 2, OUT)
        if t < handle:
            put(x, y, GREY if t == 2 else RED); put(x, y + 1, RED_D)
        else:
            put(x, y, BLADE); put(x, y + 1, BLADE_D if t < n - 1 else OUT)


def far_hand_strip(strip, fw, slope=-.35, shift=2, darken=.78, min_visible=0.0, blade_only=False, tip=False):
    """Side view (facing right): the right hand is the FAR hand and is never drawn. Its fist is the
    near fist half a cycle later, darker, `shift` px ahead; the cutter leaves its thumb side forward
    and slightly up. Fist and cutter go on a layer BEHIND the character."""
    import sys, os
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from fistbottom import fist_bottom
    im = np.array(Image.open(strip).convert("RGBA")); n = im.shape[1] // fw
    frames = [im[:, i * fw:(i + 1) * fw] for i in range(n)]
    out = []
    for i in range(n):
        src = frames[(i + n // 2) % n]
        f = frames[i]; back = np.zeros_like(f)
        if tip:                     # the arm's END (bent arms when running), not its lowest pixel
            from fistbottom import fist_axis
            ax_ = fist_axis(src, 0, fw)
            fb = (ax_[0], ax_[1] + 1) if ax_ else None
        else:
            fb = fist_bottom(src, 0, fw, y0=62, outer="left")
        if fb is not None:
            bx, by = fb
            r, g, b, a = [src[..., k].astype(int) for k in range(4)]
            box = np.zeros(a.shape, bool)
            if tip:
                yy, xx = np.mgrid[0:a.shape[0], 0:a.shape[1]]; box = (yy - by) ** 2 + (xx - bx) ** 2 <= 30
            else:
                box[by - 8:by + 1, max(0, bx - 4):bx + 9] = True
            fist = box & (a > 0) & ~((r > 110) & (g < 70))          # the fist with its outline
            ys, xs = np.nonzero(fist)
            for y, x in zip(ys, xs):
                if 0 <= x + shift < fw:
                    back[y, x + shift] = list((src[y, x, :3] * darken).astype(np.uint8)) + [255]
            front_x = xs.max() + shift if len(xs) else bx + 6
            if blade_only:              # the hidden right fist is not drawn: only the cutter pokes out
                back[:] = 0
            body = f[..., 3] > 0
            vis = np.mean([not body[y, x + shift] for y, x in zip(ys, xs) if 0 <= x + shift < fw]) if len(xs) else 0
            if vis >= min_visible:          # a hidden fist would leave the blade poking out of his belly
                draw_cutter_fwd(back, front_x, by - 5, slope)
            else:
                back[:] = 0
        c = back.copy()
        m = f[..., 3] > 0; c[m] = f[m]                                # the character over it
        out.append(c)
    return np.concatenate(out, 1)


def draw_cutter_dir(f, x0, y0, dx, dy, handle=5, blade=5):
    """Cutter along any direction (dx, dy) from (x0, y0): 2 px wide, outlined, handle then blade."""
    H, W = f.shape[:2]
    n = np.array([-dy, dx]); L = handle + blade

    def put(x, y, col, force=True):
        x, y = int(round(x)), int(round(y))
        if 0 <= y < H and 0 <= x < W:
            f[y, x] = list(col) + [255]
    for t in np.arange(0, L + .01, .5):
        cx, cy = x0 + dx * t, y0 + dy * t
        if t > L - .6:
            put(cx, cy, OUT); continue
        body, dark = ((GREY if 2 <= t < 2.5 else RED), RED_D) if t < handle else (BLADE, BLADE_D)
        put(cx - n[0], cy - n[1], OUT); put(cx + n[0] * 2, cy + n[1] * 2, OUT)
    for t in np.arange(0, L - .5, .5):
        cx, cy = x0 + dx * t, y0 + dy * t
        body, dark = ((GREY if 2 <= t < 2.5 else RED), RED_D) if t < handle else (BLADE, BLADE_D)
        put(cx, cy, body); put(cx + n[0], cy + n[1], dark)


def arm_strip_dir(strip, fw, arm):
    """Front/back with bent arms (running): the cutter leaves the END of the fist along the forearm."""
    import sys, os
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from fistbottom import fist_axis
    im = np.array(Image.open(strip).convert("RGBA")); n = im.shape[1] // fw; out = []
    for i in range(n):
        f = im[:, i * fw:(i + 1) * fw].copy()
        r, g, b, a = [f[..., k].astype(int) for k in range(4)]
        cx = int(np.median(np.nonzero((a > 0) & (r > 110) & (g < 70) & (b < 80))[1]))
        x0, x1 = (0, cx - 8) if arm == "left" else (cx + 8, fw)
        ax = fist_axis(f, x0, x1)
        if ax:
            tx, ty, dx, dy = ax
            draw_cutter_dir(f, tx + dx * 1.0, ty + dy * 1.0, dx, dy)
            # the fist back over the handle's start
        out.append(f)
    return np.concatenate(out, 1)


def arm_strip_fwd(strip, fw, arm, view):
    """Blade forward and slightly up, front/back views. Front: forward = at the viewer, so a short,
    foreshortened cutter out of the bottom of the fist. Back: forward = up the screen, so the cutter
    rises from the fist along the OUTER side of the forearm."""
    import sys, os
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from fistbottom import fist_tip, fist_axis
    im = np.array(Image.open(strip).convert("RGBA")); n = im.shape[1] // fw; out = []
    for i in range(n):
        f = im[:, i * fw:(i + 1) * fw].copy()
        r, g, b, a = [f[..., k].astype(int) for k in range(4)]
        cx = int(np.median(np.nonzero((a > 0) & (r > 110) & (g < 70) & (b < 80))[1]))
        x0, x1 = (0, cx - 8) if arm == "left" else (cx + 8, fw)
        if view == "front":
            fb = fist_tip(f, x0, x1, outer=arm)
            if fb:
                draw_cutter(f, fb[0], fb[1], -.2 if arm == "left" else .2, handle=2, blade=3)
        else:
            ax = fist_axis(f, x0, x1)
            if ax:
                tx, ty, dx, dy = ax
                skin = (a > 0) & (r > b + 12)
                ys, xs = np.nonzero(skin[ty - 6:ty + 1, x0:x1])
                if len(xs):
                    ox = (xs.max() + x0 + 1) if arm == "right" else (xs.min() + x0 - 2)
                    lean = .18 if arm == "right" else -.18
                    v = np.array([lean, -1.0]); v /= np.linalg.norm(v)
                    draw_cutter_dir(f, ox, ty - 3, v[0], v[1], handle=3, blade=4)
        out.append(f)
    return np.concatenate(out, 1)


def arm_strip(strip, fw, arm, lean, y0=62):
    """Front/back views: cutter out of the bottom of the fist on one arm (image 'left' or 'right'),
    the arm found per frame beside the polo's centre; the hand itself is left untouched."""
    import sys, os
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from fistbottom import fist_tip
    im = np.array(Image.open(strip).convert("RGBA")); n = im.shape[1] // fw; out = []
    for i in range(n):
        f = im[:, i * fw:(i + 1) * fw].copy()
        r, g, b, a = [f[..., k].astype(int) for k in range(4)]
        cx = int(np.median(np.nonzero((a > 0) & (r > 110) & (g < 70) & (b < 80))[1]))
        x0, x1 = (0, cx - 8) if arm == "left" else (cx + 8, fw)
        fb = fist_tip(f, x0, x1, outer=arm)
        if fb:
            draw_cutter(f, fb[0], fb[1], lean)
        out.append(f)
    return np.concatenate(out, 1)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("strip"); ap.add_argument("--fw", type=int, required=True)
    ap.add_argument("--keys"); ap.add_argument("--out", required=True)
    ap.add_argument("--side-far", action="store_true", help="side view: far right hand behind the body, blade forward")
    ap.add_argument("--arm", choices=["left", "right"], help="front/back: the image side of the right hand")
    ap.add_argument("--forward", choices=["front", "back"], help="front/back: blade forward and slightly up")
    ap.add_argument("--follow", action="store_true", help="front/back: cutter along the forearm (bent arms)")
    ap.add_argument("--tip", action="store_true", help="side: far fist at the arm's end (running)")
    ap.add_argument("--blade-only", action="store_true", help="side: draw only the cutter poking out, not the far fist")
    ap.add_argument("--min-visible", type=float, default=0.0,
                    help="side: draw the cutter only when this share of the far fist is outside the body")
    a = ap.parse_args()
    if a.arm and a.forward:
        Image.fromarray(arm_strip_fwd(a.strip, a.fw, a.arm, a.forward)).save(a.out); print(a.out); return
    if a.arm and a.follow:
        Image.fromarray(arm_strip_dir(a.strip, a.fw, a.arm)).save(a.out); print(a.out); return
    if a.arm:
        Image.fromarray(arm_strip(a.strip, a.fw, a.arm, -.15 if a.arm == "left" else .15)).save(a.out); print(a.out); return
    if a.side_far:
        Image.fromarray(far_hand_strip(a.strip, a.fw, min_visible=a.min_visible, blade_only=a.blade_only, tip=a.tip)).save(a.out); print(a.out); return
    im = np.array(Image.open(a.strip).convert("RGBA")); out = []
    for k in a.keys.split():
        i, v = k.split(":"); bx, by, lean = v.split(",")
        f = im[:, int(i) * a.fw:(int(i) + 1) * a.fw].copy()
        draw_cutter(f, int(bx), int(by), float(lean)); out.append(f)
    Image.fromarray(np.concatenate(out, 1)).save(a.out); print(a.out)


if __name__ == "__main__":
    main()
