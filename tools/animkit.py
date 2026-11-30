#!/usr/bin/env python3
"""animkit: turn Gemini (Nano Banana) pose sheets into game-ready sprite animations.

One tool for every character, boss and animation. The steps that used to live in one-off scripts
(runside.py, runfb.py) are generic operations driven by a JSON recipe in art/anims/.

Commands
  import   SHEET --out DIR --prefix P --names 1,2,3,4 [--flip] [--size WxH] [--align head|feet]
           Gemini sheet -> clean frames on the sheet's own pixel grid, palette-snapped, shared
           ground line, touching poses separated along a seam.
  inspect  FRAME.png ...   Report head height, waist, feet and prop per frame, and flag the
           problems we met before: head jumps, height drift, a different foot kicking in every
           frame (incoherent leg order), the prop missing from the right hand.
  build    RECIPE.json     Build an animation: derived frames (mirror legs, swap arms, add the prop,
           clear a box), keys, in-betweens (arms lead, legs follow), timing, strips (+ mirrored
           copy), preview GIF, animations.json entry and the asset QA.
  sheet    FRAME.png ... --out PNG    Contact sheet on green, to check cut-outs by eye.

Recipe (art/anims/<name>.json)
  {
    "anim": "run_back",                 animations.json key
    "frame_size": [96, 128],
    "prop_hand": "image_right",         where the RIGHT hand is: image_left (front view),
                                        image_right (back view), near (side view)
    "sources": {"s1": "path.png", ...}, cleaned frames (from `import`)
    "derived": [                        evaluated in order; each adds a named frame
      {"name": "fwd", "from": "s3", "ops": [
          {"op": "clear", "box": [x0, y0, x1, y1]},      erase (e.g. a prop) and close the edge
          {"op": "swap_arms"},                           back/front view: mirror what is beside
                                                         the torso, keep the torso as drawn
          {"op": "add_prop", "style": "down"},           box cutter down out of the right fist
          {"op": "add_prop", "style": "fist", "fist": [x0, y0, x1, y1]},  side view, forward-up
          {"op": "mirror_legs"},                         other leg forward, arms untouched
          {"op": "soften_dip", "ref": "s1",              head drops at most 4 px below ref;
           "row_offset": 5}]},                           stretched row below the waist (front
                                                         and back: ~22, under the hands)
      {"name": "k5", "upper": "s3", "lower": "s1"}       upper body of one frame on the legs of
    ],                                                   another (head halfway, waist fitted)
    "keys": ["s1", "s2", "fwd", ...],   key poses in the order of the movement (one cycle)
    "inbetweens": "arms_lead",          or "none"
    "cut_below_waist": 0,               join composed frames this many px below the waist
                                        (side view: ~10 keeps the hips and seat whole)
    "waist_slack": 3,                   px the head may follow its own height instead of the
                                        legs' waist in composed frames (more = smoother head,
                                        risk of a gap at the waist)
    "cycle_ms": 840,
    "root_motion_px": 5.0,              per frame
    "out": {"frames": "art/.../run-back-{}.png", "strip": "art/.../run-back.png",
            "preview": "art/preview-run-back.gif"},
    "remove_prop_from_sources": {"s1": [[x0, y0, x1, y1, r], ...]},   capsules (propmask.py)
    "flip_output": true,                mirror every output frame (left-facing from right sources)
    "mirror": {"anim": "run_left", "strip": "art/.../run-left.png",       optional mirrored copy
               "remove_prop": true,                                   side views: facing left the
               "manual_boxes": {"8": [[x0, y0, x1, y1]]}}             near hand is empty (unarm.py)
  }
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import subprocess
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import runside  # noqa: E402
import runfb  # noqa: E402
from legmirror import mirror_legs, waist_row  # noqa: E402
from runbuild import clean  # noqa: E402

ANIM_JSON = "art/sprites/player/animations.json"  # a recipe can name another with "anim_json"
QA = os.path.join(HERE, "..", ".claude", "skills", "create-game-assets", "scripts", "asset_report.py")
OUTLINE = (11, 13, 18, 255)


# ------------------------------------------------------------------ analysis helpers
def rgba(path):
    return np.array(Image.open(path).convert("RGBA"))


def head_top(a):
    return int(np.nonzero(a[..., 3].any(1))[0].min())


def feet(a):
    """Lowest row of the left and right half of the legs (split at the head centre)."""
    op = a[..., 3] > 0
    t = head_top(a)
    cols = np.nonzero(op[t:t + 12].any(0))[0]
    cx = int(cols.mean()) if len(cols) else a.shape[1] // 2
    out = []
    for lo, hi in ((0, cx), (cx, a.shape[1])):
        ys = np.nonzero(op[a.shape[0] - 32:, lo:hi].any(1))[0]
        out.append(a.shape[0] - 32 + int(ys.max()) if len(ys) else None)
    return out


def prop_pixels(a, hand):
    r = a[..., :3].astype(int)
    op = a[..., 3] > 0
    red = op & (r[..., 0] > 70) & (r[..., 1] < 60) & (r[..., 0] - r[..., 2] > 40)
    ys = np.arange(a.shape[0])[:, None]
    xs = np.arange(a.shape[1])[None, :]
    w = a.shape[1]
    zone = {"image_left": xs < w * 0.38, "image_right": xs > w * 0.62}.get(hand, xs >= 0)
    return int((red & zone & (ys > waist_row(a) - 25) & (ys < a.shape[0] - 10)).sum())


def inspect(paths, hand="near", expect=None):
    rows, problems = [], []
    for p in paths:
        a = rgba(p)
        f = feet(a)
        rows.append({"file": os.path.basename(p), "top": head_top(a), "waist": waist_row(a),
                     "foot_left": f[0], "foot_right": f[1],
                     "height": int(a.shape[0] - head_top(a)), "prop_px": prop_pixels(a, hand)})
    for i, r in enumerate(rows):
        nxt = rows[(i + 1) % len(rows)]
        if abs(nxt["top"] - r["top"]) > 4:
            problems.append(f"head jumps {abs(nxt['top'] - r['top'])} px: {r['file']} -> {nxt['file']}")
        if expect and abs(r["height"] - expect) > expect * 0.04:
            problems.append(f"{r['file']}: {r['height']} px tall, expected about {expect} (pixel size drift)")
        if hand != "near" and r["prop_px"] < 4:
            problems.append(f"{r['file']}: no box cutter in the right hand ({hand})")
    # which foot is off the ground (the higher of the two) in each frame
    up = []
    for r in rows:
        l, rr = r["foot_left"] or 0, r["foot_right"] or 0
        up.append("L" if l < rr - 1 else "R" if rr < l - 1 else "-")
    flips = sum(1 for i in range(1, len(up)) if up[i] != "-" and up[i - 1] != "-" and up[i] != up[i - 1])
    if len(up) >= 4 and flips >= len(up) - 2:
        problems.append("the raised foot changes side in almost every frame: frames are not one "
                        "coherent step; regroup them by leg (" + "".join(up) + ")")
    return rows, up, problems


# ------------------------------------------------------------------ frame operations
def op_clear(a, box):
    x0, y0, x1, y1 = box
    out = a.copy()
    out[y0:y1, x0:x1] = 0
    for x in range(x0, x1):  # close the cut with an outline on the pixel just above it
        col = np.nonzero(out[max(y0 - 22, 0):y0, x, 3])[0]
        if len(col):
            out[max(y0 - 22, 0) + col.max(), x] = OUTLINE
    return out


def op_add_prop(a, hand, style, fist=None):
    if style == "fist":
        return runside.add_knife_to_fist(a, tuple(fist))
    return runfb.add_knife(a, "front" if hand == "image_left" else "back")


F_REF = {}


def rotate_part(a, angle, pivot, region=None, keep_legs=None, k=4):
    """Rotate the pixels inside `region` [x0, y0, x1, y1] (all if None) by `angle` degrees
    clockwise on screen about `pivot` [x, y]. Done at k x scale with nearest neighbour and brought
    back with a per-block majority, so the pixels stay on the grid and keep the palette.
    `keep_legs` [x0, y0, x1, y1]: trousers, shoes and outline in that box stay where they are
    (planted legs), so a hanging arm or the hips turn whole instead of being cut by the box.
    Holes left behind (where the arm covered the leg) are closed from the neighbouring cloth."""
    h, w = a.shape[:2]
    m = np.ones((h, w), bool) if not region else np.zeros((h, w), bool)
    if region:
        x0, y0, x1, y1 = region
        m[y0:y1, x0:x1] = True
    m &= a[..., 3] > 0
    if keep_legs:
        r = a[..., :3].astype(int)
        lum = r[..., 0] * .3 + r[..., 1] * .59 + r[..., 2] * .11
        legs = (a[..., 3] > 0) & (lum < 60) & (r[..., 2] >= r[..., 0] - 10)
        box = np.zeros((h, w), bool)
        x0, y0, x1, y1 = keep_legs
        box[y0:y1, x0:x1] = True
        m &= ~(legs & box)
    part = a.copy(); part[~m] = 0
    rest = a.copy(); rest[m] = 0
    big = Image.fromarray(part, "RGBA").resize((w * k, h * k), Image.NEAREST)
    big = np.array(big.rotate(-angle, resample=Image.NEAREST, center=(pivot[0] * k + k / 2, pivot[1] * k + k / 2)))
    blocks = big.reshape(h, k, w, k, 4).transpose(0, 2, 1, 3, 4).reshape(h, w, k * k, 4)
    out = rest.copy()
    for y, x in zip(*np.nonzero((blocks[..., 3] > 0).sum(2) * 2 >= k * k)):
        px = blocks[y, x][blocks[y, x, :, 3] > 0]
        cols, cnt = np.unique(px.view(np.uint32).ravel(), return_counts=True)
        out[y, x] = np.frombuffer(np.uint32(cols[cnt.argmax()]).tobytes(), np.uint8)
    if keep_legs:  # close holes inside the body: body within 6 px left, right, above and below
        for _ in range(6):
            op = out[..., 3] > 0
            fill = []
            for y, x in zip(*np.nonzero(~op)):
                if 0 < y < h - 1 and 0 < x < w - 1:
                    L = op[y, max(x - 6, 0):x].any(); R = op[y, x + 1:x + 7].any()
                    U = op[max(y - 6, 0):y, x].any(); D = op[y + 1:y + 7, x].any()
                    if L and R and U and D:
                        fill.append((y, x))
            if not fill:
                break
            for y, x in fill:
                for dx in (-1, 1, -2, 2, -3, 3):
                    if 0 <= x + dx < w and op[y, x + dx]:
                        out[y, x] = out[y, x + dx]; break
                else:
                    out[y, x] = out[y - 1, x] if op[y - 1, x] else out[y + 1, x]
    if region and not keep_legs:  # close the seam the turn opened along the bottom of the region
        y1 = region[3]
        op = out[..., 3] > 0
        for y in range(max(y1 - 4, 1), min(y1 + 4, h - 1)):
            for x in np.nonzero(~op[y])[0]:
                up = [yy for yy in range(y - 1, max(y - 5, -1), -1) if op[yy, x]]
                dn = [yy for yy in range(y + 1, min(y + 5, h)) if op[yy, x]]
                if up and dn:
                    out[y, x] = out[up[0], x]
                    op[y, x] = True
    return out


def body_pose(a):
    """Torso axis (degrees from vertical, + leans right), hip point and head top of a figure.
    The torso is the largest cloth mass: red shirt or, failing that, the brown cardigan."""
    op = a[..., 3] > 0
    r, g, b = (a[..., i].astype(int) for i in range(3))
    m = op & (r > 70) & (r < 140) & (g > 45) & (g < 105) & (b < 80) & (r - b > 25)   # cardigan
    if m.sum() < 80:
        m = op & (r > 110) & (g < 80)                                                 # red shirt
    ys, xs = np.nonzero(m)
    cy, cx = ys.mean(), xs.mean()
    cov = np.cov(np.vstack([xs - cx, ys - cy]))
    w, v = np.linalg.eigh(cov)
    ax = v[:, np.argmax(w)]
    if ax[1] > 0:
        ax = -ax                                   # point up
    ang = np.degrees(np.arctan2(ax[0], -ax[1]))
    hy = int(np.percentile(ys, 92))
    hx = int(xs[ys >= hy - 3].mean())
    return ang, (hx, hy), int(np.nonzero(op.any(1))[0].min())


def tween_pair(a, b, max_turn=12):
    """In-between of two aligned frames: start from the one with the higher hip, turn everything
    above the hip line halfway toward the other's torso angle (at most max_turn degrees) about
    the hip, and lower it halfway toward the other's hip. Below the hip line nothing moves."""
    pa, pb = body_pose(a), body_pose(b)
    base, pbase, poth = (a, pa, pb) if pa[1][1] <= pb[1][1] else (b, pb, pa)
    d_ang = max(-max_turn, min(max_turn, (poth[0] - pbase[0]) / 2))
    dy = min(6 if max_turn else 10, int(round((poth[1][1] - pbase[1][1]) / 2)))  # more squashes the body
    hx, hy = pbase[1]
    h, w = base.shape[:2]
    out = rotate_part(base, d_ang, [hx, hy], [0, 0, w, hy])
    if dy > 0:  # lower the upper body; it overlaps the top of the legs, so no gap opens
        upper = out[:hy].copy()
        out[:hy] = 0
        seg = upper[:hy - dy] if hy - dy > 0 else upper[:0]
        tgt = out[dy:hy]
        m = seg[..., 3] > 0
        tgt[m] = seg[m]
        m2 = upper[hy - dy:hy][..., 3] > 0          # rows pushed below the hip line, over the legs
        below = out[hy:hy + dy]
        below[m2[:below.shape[0]]] = upper[hy - dy:hy][:below.shape[0]][m2[:below.shape[0]]]
    from spriteclean import components  # bits the turn split off (thin chair legs): drop them
    lab, sizes = components(out[..., 3] > 0)
    for k in range(1, len(sizes)):
        if sizes[k] < 40:
            out[lab == k] = 0
    return out


def auto_tweens(frames, durs, tween_ms, loop, min_jump=8, min_angle=8, max_turn=12):
    """Insert one in-between where the head jumps more than min_jump px or the torso turns more
    than min_angle degrees between two keys (not across the loop seam of one-shots)."""
    out, d = [], []
    n = len(frames)
    for i, f in enumerate(frames):
        out.append(f); d.append(durs[i])
        j = i + 1
        if j == n:
            if not loop:
                break
            j = 0
        pa, pb = body_pose(f), body_pose(frames[j])
        if abs(pa[2] - pb[2]) > min_jump or abs(pa[0] - pb[0]) > min_angle:
            # the in-between takes its time from the key before it: the total stays the sum of the
            # key durations, so every view keeps the same timing whatever in-betweens it gets
            t = min(tween_ms, d[-1] // 2)
            d[-1] -= t
            out.append(tween_pair(f, frames[j], max_turn)); d.append(t)
    return out, d


def remove_badge(a):
    """Small light blobs (name badge, its clip) sitting inside the red shirt become shirt."""
    from spriteclean import components, lum as lumf
    r = a[..., :3].astype(int)
    op = a[..., 3] > 0
    shirt = op & (r[..., 0] > 70) & (r[..., 1] < 70) & (r[..., 0] - r[..., 2] > 30)
    light = op & (lumf(a) > 100) & ~shirt
    lab, sizes = components(light)
    out = a.copy()
    h, w = op.shape
    for k in range(1, len(sizes)):
        if sizes[k] > 20:
            continue
        m = lab == k
        g = m.copy(); g[1:] |= m[:-1]; g[:-1] |= m[1:]; g[:, 1:] |= m[:, :-1]; g[:, :-1] |= m[:, 1:]
        g2 = g.copy(); g2[1:] |= g[:-1]; g2[:-1] |= g[1:]; g2[:, 1:] |= g[:, :-1]; g2[:, :-1] |= g[:, 1:]
        ring = g2 & ~m
        if shirt[ring].mean() < 0.5:
            continue
        sy, sx = np.nonzero(ring & shirt)
        for y, x in zip(*np.nonzero(g & ~shirt)):  # blob and its dark outline
            kk = np.argmin((sy - y) ** 2 + (sx - x) ** 2)
            out[y, x] = a[sy[kk], sx[kk]]
    return out


def apply_ops(a, ops, hand):
    for o in ops:
        kind = o["op"]
        if kind == "clear":
            a = op_clear(a, o["box"])
        elif kind == "swap_arms":
            a = runfb.swap(a, **{k: v for k, v in o.items() if k in ("cx", "half", "y0", "y1")})
        elif kind == "add_prop":
            a = op_add_prop(a, hand, o.get("style", "down"), o.get("fist"))
        elif kind == "soften_dip":  # down frame: lengthen the thighs so the head drops ~4 px only
            from runbuild import soften_dip
            a = soften_dip(a, F_REF[o["ref"]], o.get("row_offset", 5))
        elif kind == "mirror_legs":
            a = mirror_legs(a)[0]
        elif kind == "shift":  # move the pose on the canvas (anchor feet/toes between frames)
            dx, dy = o.get("dx", 0), o.get("dy", 0)
            out = np.zeros_like(a)
            h, w = a.shape[:2]
            ys, xs = slice(max(dy, 0), h + min(dy, 0)), slice(max(dx, 0), w + min(dx, 0))
            yo, xo = slice(max(-dy, 0), h + min(-dy, 0)), slice(max(-dx, 0), w + min(-dx, 0))
            out[ys, xs] = a[yo, xo]
            a = out
        elif kind == "rotate":  # in-between: turn the pose (or a box of it) about a pivot
            a = rotate_part(a, o["angle"], o["pivot"], o.get("region"), o.get("keep_legs"))
        elif kind == "bend":  # turn the upper body about the detected hip (+ = forward when facing right)
            _, (hx, hy), _ = body_pose(a)
            a = rotate_part(a, o["angle"], [hx, hy], [0, 0, a.shape[1], hy])
        elif kind == "remove_badge":  # side views: white name badge on the red shirt -> shirt
            a = remove_badge(a)
        else:
            raise SystemExit(f"unknown op {kind}")
    return a


def compose(upper, lower, hand):
    """Upper body of `upper` over the legs of `lower` (head halfway, waist fitted, hand whole)."""
    if hand in ("image_left", "image_right"):
        runfb.DIR["d"] = "front" if hand == "image_left" else "back"
        return runfb.tween(upper, lower)
    return runside.tween(upper, lower)


# ------------------------------------------------------------------ build
def build(recipe_path):
    R = json.load(open(recipe_path, encoding="utf-8"))
    W, H = R["frame_size"]
    runside.W = W
    runfb.W = W
    runside.SLACK = R.get("waist_slack", 3)
    runside.CUT_BELOW_WAIST = R.get("cut_below_waist", 0)
    hand = R.get("prop_hand", "near")
    F = {k: rgba(v) for k, v in R["sources"].items()}
    if R.get("remove_prop_from_sources"):  # hand-placed capsules (see tools/propmask.py)
        from propmask import remove as remove_prop_caps
        for k, caps in R["remove_prop_from_sources"].items():
            F[k] = remove_prop_caps(F[k], caps)
    F_REF.clear(); F_REF.update(F)
    for d in R.get("derived", []):
        if "upper" in d:
            F[d["name"]] = compose(F[d["upper"]], F[d["lower"]], hand)
        else:
            F[d["name"]] = apply_ops(F[d["from"]].copy(), d.get("ops", []), hand)
    keys = []
    for k in R["keys"]:
        keys.append(F[k] if isinstance(k, str) else compose(F[k["upper"]], F[k["lower"]], hand))
    frames = []
    for i, k in enumerate(keys):
        frames.append(k)
        if R.get("inbetweens", "arms_lead") == "arms_lead":
            frames.append(compose(keys[(i + 1) % len(keys)], k, hand))  # arms lead, legs follow
    dur_keys = R.get("durations_ms")
    if R.get("auto_tweens") and dur_keys:
        frames, R["durations_ms"] = auto_tweens(frames, dur_keys, R.get("tween_ms", 70), R.get("loop", True),
                                                max_turn=R.get("tween_turn", 12))  # 0 = front/back: no side tilt
    from spriteclean import clean_frame
    frames = [clean_frame(clean(np.ascontiguousarray(f))) for f in frames]
    if R.get("flip_output"):  # e.g. build the left-facing side view from right-facing sources
        frames = [np.ascontiguousarray(f[:, ::-1]) for f in frames]
    n = len(frames)
    out = R["out"]
    for f in glob.glob(out["frames"].format("*")):
        os.remove(f)
    strip = Image.new("RGBA", (W * n, H), (0, 0, 0, 0))
    gif = []
    for i, f in enumerate(frames, 1):
        im = Image.fromarray(f, "RGBA")
        im.save(out["frames"].format(i))
        strip.paste(im, (W * (i - 1), 0))
        b = Image.new("RGBA", (W, H), (46, 48, 56, 255)); b.alpha_composite(im)
        gif.append(b.convert("RGB").resize((W * 3, H * 3), Image.NEAREST))
    strip.save(out["strip"])
    dur = R.get("durations_ms") or [round(R.get("cycle_ms", 840) / n)] * n  # one-shots: per frame
    gif[0].save(out["preview"], save_all=True, append_images=gif[1:], duration=dur, loop=0)
    anim_json = R.get("anim_json", ANIM_JSON)
    if not os.path.exists(anim_json):
        json.dump({"animations": {}}, open(anim_json, "w", encoding="utf-8"))
    data = json.load(open(anim_json, encoding="utf-8"))
    entry = {"frame_size": [W, H], "frames": n, "loop": R.get("loop", True), "duration_ms": dur,
             "root_motion_px": [R.get("root_motion_px", 0.0)] * n,
             "godot": {"speed_fps": 10, "frame_duration": [t / 100 for t in dur]},
             "recipe": recipe_path}
    data["animations"][R["anim"]] = dict(entry, strip=out["strip"])
    if R.get("mirror"):
        m = Image.new("RGBA", strip.size, (0, 0, 0, 0))
        if R["mirror"].get("remove_prop"):  # facing left the near hand is the empty left hand
            from unarm import left_frame
            boxes = R["mirror"].get("manual_boxes", {})
            mf = [clean_frame(left_frame(f, [tuple(b) for b in boxes.get(str(i + 1), [])]))
                  for i, f in enumerate(frames)]
        else:
            mf = [f[:, ::-1] for f in frames]
        for i, f in enumerate(mf):
            m.paste(Image.fromarray(np.ascontiguousarray(f), "RGBA"), (W * i, 0))
        m.save(R["mirror"]["strip"])
        data["animations"][R["mirror"]["anim"]] = dict(entry, strip=R["mirror"]["strip"])
    json.dump(data, open(anim_json, "w", encoding="utf-8"), indent=2)
    files = [out["frames"].format(i) for i in range(1, n + 1)]
    qa = subprocess.run([sys.executable, QA, *files, "--expect-size", f"{W}x{H}", "--require-alpha",
                         "--max-colors", str(R.get("max_colors", 64)), "--json"], capture_output=True, text=True)
    ok = '"ok": true' in qa.stdout
    rows, up, problems = inspect(files, hand)
    print(f"{R['anim']}: {n} frames x {dur[0]} ms, QA {'ok' if ok else 'FAILED'}")
    print("  head heights", [r["top"] for r in rows], " raised foot", "".join(up))
    for p in problems:
        print("  warning:", p)
    return 0 if ok else 1


# ------------------------------------------------------------------ cli
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    pi = sub.add_parser("import")
    pi.add_argument("sheet"); pi.add_argument("--out", required=True); pi.add_argument("--prefix", required=True)
    pi.add_argument("--names", default="1,2,3,4"); pi.add_argument("--flip", action="store_true")
    pi.add_argument("--size", default="96x128"); pi.add_argument("--align", default="head")
    pi.add_argument("--palette", default="art/palette/player.hex"); pi.add_argument("--expect-height", default="115")
    ps = sub.add_parser("inspect"); ps.add_argument("frames", nargs="+")
    ps.add_argument("--hand", default="near"); ps.add_argument("--expect-height", type=int)
    pb = sub.add_parser("build"); pb.add_argument("recipe")
    pc = sub.add_parser("sheet"); pc.add_argument("frames", nargs="+"); pc.add_argument("--out", required=True)
    pc.add_argument("--columns", type=int, default=8); pc.add_argument("--scale", type=int, default=2)
    a = ap.parse_args()

    if a.cmd == "import":
        sheet, names = a.sheet, a.names
        if a.flip:  # e.g. a back view drawn with the prop in the wrong hand: mirror the sheet;
            os.makedirs(a.out, exist_ok=True)  # the left-to-right order of the poses reverses too
            sheet = os.path.join(a.out, "_flipped.png")
            Image.open(a.sheet).transpose(Image.FLIP_LEFT_RIGHT).save(sheet)
            names = ",".join(reversed(a.names.split(",")))
        cmd = [sys.executable, os.path.join(HERE, "pixelize.py"), sheet, "--grid", "auto", "--size", a.size,
               "--baseline", "common", "--align", a.align, "--palette", a.palette, "--expect-height",
               a.expect_height, "--tol", "110", "--mirror", "", "--gap", "1", "--names", names,
               "--prefix", a.prefix, "--out", a.out]
        r = subprocess.run(cmd, capture_output=True, text=True)
        sys.stderr.write("".join(l + "\n" for l in r.stderr.splitlines() if "warning" in l or "note" in l))
        if a.flip:
            os.remove(sheet)
        if r.returncode:
            sys.exit(r.stderr)
        files = [os.path.join(a.out, f"{a.prefix}{n}.png") for n in a.names.split(",")]
        rows, up, problems = inspect(files, expect=int(a.expect_height))
        for row in rows:
            print(row)
        print("raised foot per frame:", "".join(up))
        for p in problems:
            print("warning:", p)
    elif a.cmd == "inspect":
        rows, up, problems = inspect(a.frames, a.hand, a.expect_height)
        for row in rows:
            print(row)
        print("raised foot per frame:", "".join(up))
        for p in problems:
            print("warning:", p)
    elif a.cmd == "build":
        sys.exit(build(a.recipe))
    elif a.cmd == "sheet":
        ims = [Image.open(f).convert("RGBA") for f in a.frames]
        w, h = ims[0].size
        cols = min(a.columns, len(ims)); rows = (len(ims) + cols - 1) // cols
        c = Image.new("RGBA", (w * cols, h * rows), (40, 200, 90, 255))
        for i, im in enumerate(ims):
            c.alpha_composite(im, ((i % cols) * w, (i // cols) * h))
        c.resize((c.width * a.scale, c.height * a.scale), Image.NEAREST).save(a.out)
        print(a.out)


if __name__ == "__main__":
    main()
