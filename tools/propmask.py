#!/usr/bin/env python3
"""Remove a hand-held prop from side-view frames using hand-placed capsules.

Automatic detection cannot always tell the box cutter from the shirt and trousers (same colours),
so each frame gets one or more capsules (segment + radius, in right-facing frame coordinates)
that cover the prop. Inside a capsule, the prop is: red handle pixels, light blade pixels that are
not part of the hand, and the dark outline touching them. Removed pixels that sat over the body
are rebuilt from the nearest body pixel along the row (trousers or shirt behind); outside the body
they become transparent. Then spriteclean restores the contour.

Masks live in art/anims/propmasks.json:  {"walk": {"1": [[x0, y0, x1, y1, r], ...], ...}, ...}
"""
import numpy as np


def capsule(shape, x0, y0, x1, y1, r):
    yy, xx = np.mgrid[0:shape[0], 0:shape[1]]
    dx, dy = x1 - x0, y1 - y0
    L = dx * dx + dy * dy or 1
    t = np.clip(((xx - x0) * dx + (yy - y0) * dy) / L, 0, 1)
    px, py = x0 + t * dx, y0 + t * dy
    return (xx - px) ** 2 + (yy - py) ** 2 <= r * r


def remove(a, caps):
    if not caps:
        return a
    r = a[..., :3].astype(int)
    op = a[..., 3] > 0
    lum = r[..., 0] * .3 + r[..., 1] * .59 + r[..., 2] * .11
    region = np.zeros(op.shape, bool)
    outside = np.zeros(op.shape, bool)  # capsules marked "out": the cutter sticks out of the body
    for c in caps:
        m = capsule(op.shape, *c[:5])
        region |= m
        if len(c) > 5 and c[5] == "out":
            outside |= m
    red = op & (r[..., 0] > 60) & (r[..., 1] * 2 < r[..., 0]) & (r[..., 0] - r[..., 2] > 15)  # maroon, not skin shade
    light = op & (lum > 95)
    # the hand: light pixels in a solid patch (all 8 neighbours light) and what touches them
    solid = light.copy()
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            solid &= np.roll(np.roll(light, dy, 0), dx, 1)
    hand = solid.copy()
    for _ in range(2):
        g = hand.copy(); g[1:] |= hand[:-1]; g[:-1] |= hand[1:]; g[:, 1:] |= hand[:, :-1]; g[:, :-1] |= hand[:, 1:]
        hand = g & light
    # the cutter's dark body is maroon/black with red >= blue; trousers and the outline are bluish
    knife_dark = op & (lum < 60) & (r[..., 0] >= r[..., 2] - 2) & (r[..., 1] <= r[..., 0])
    prop = region & (red | knife_dark | (light & ~hand))
    near = prop.copy()
    for _ in range(1):
        g = near.copy(); g[1:] |= near[:-1]; g[:-1] |= near[1:]; g[:, 1:] |= near[:, :-1]; g[:, :-1] |= near[:, 1:]
        near = g
    prop |= region & near & op & (lum < 45)
    # outside the rest of the body (row by row), nothing in the capsule but the hand survives
    hand_g = hand.copy()
    g = hand_g.copy(); g[1:] |= hand_g[:-1]; g[:-1] |= hand_g[1:]; g[:, 1:] |= hand_g[:, :-1]; g[:, :-1] |= hand_g[:, 1:]
    hand_g = g
    rest = op & ~region
    for y in np.nonzero(outside.any(1))[0]:
        xs = np.nonzero(rest[y])[0]
        lo, hi = (xs.min(), xs.max()) if len(xs) else (a.shape[1], -1)
        for x in np.nonzero(outside[y] & op[y])[0]:
            if (x < lo or x > hi) and not hand_g[y, x]:
                prop[y, x] = True
    out = a.copy()
    out[prop] = 0
    # the cutter's black contour lying over the trousers: repaint it with the cloth next to it
    pg = prop.copy()
    g = pg.copy(); g[1:] |= pg[:-1]; g[:-1] |= pg[1:]; g[:, 1:] |= pg[:, :-1]; g[:, :-1] |= pg[:, 1:]
    contour = region & ~outside & g & op & ~prop & (lum < 25)
    prop |= contour
    out = a.copy()
    out[prop] = 0
    # thin lines of the cutter's outline left standing in the capsule: prune loose ends repeatedly
    for _ in range(20):
        o = out[..., 3] > 0
        n4 = np.zeros(o.shape, int)
        n4[1:] += o[:-1]; n4[:-1] += o[1:]; n4[:, 1:] += o[:, :-1]; n4[:, :-1] += o[:, 1:]
        loose = o & region & (n4 <= 1)
        if not loose.any():
            break
        out[loose] = 0
        prop |= loose
    body = op & ~prop
    for _ in range(3):  # rebuild what the cutter covered: body on both sides within 6 px
        for y, x in zip(*np.nonzero(prop & ~outside)):
            if out[y, x, 3]:
                continue
            row, col = body[y], body[:, x]
            l = next((i for i in range(x - 1, max(x - 7, -1), -1) if row[i]), None)
            rr = next((i for i in range(x + 1, min(x + 7, a.shape[1])) if row[i]), None)
            u = next((i for i in range(y - 1, max(y - 7, -1), -1) if col[i]), None)
            d = next((i for i in range(y + 1, min(y + 7, a.shape[0])) if col[i]), None)
            enclosed = (l is not None and rr is not None) or (u is not None and d is not None)
            if not enclosed:
                continue
            # what lay under the cutter is cloth, not the hand: copy the nearest non-skin pixel
            cands = [(abs(x - c), (y, c)) for c in (l, rr) if c is not None] + \
                    [(abs(y - c), (c, x)) for c in (u, d) if c is not None]
            cands = [s for s in sorted(cands) if lum[s[1]] <= 95]
            if not cands:
                continue
            out[y, x] = out[cands[0][1]]
            body[y, x] = True
    # the cutter may have covered the back of the hips (nothing drawn under it): where the back
    # contour (left side in a right-facing frame) is dented compared with the rows around it,
    # rebuild the body out to the contour of the neighbouring rows
    o = out[..., 3] > 0
    rows = [y for y in np.nonzero(region.any(1))[0]]
    if rows:
        y0, y1 = max(min(rows) - 4, 0), min(max(rows) + 5, a.shape[0])
        edge = {y: (np.nonzero(o[y])[0].min() if o[y].any() else None) for y in range(max(y0 - 8, 0), min(y1 + 8, a.shape[0]))}
        for y in range(y0, y1):
            if edge.get(y) is None:
                continue
            around = [edge[yy] for yy in range(y - 6, y + 7) if yy != y and edge.get(yy) is not None]
            if len(around) < 4:
                continue
            target = int(np.percentile(around, 25))
            if edge[y] > target + 1:
                src = out[y, edge[y] + 1] if out[y, edge[y] + 1, 3] else out[y, edge[y]]
                out[y, target:edge[y]] = src
                out[y, target] = (11, 13, 18, 255)
    # close the hand where the handle used to come out: dark contour under/next to its skin
    skin_now = (out[..., 3] > 0) & (lum > 95)
    for y, x in zip(*np.nonzero(prop & (out[..., 3] > 0))):
        if any(0 <= y + dy < a.shape[0] and 0 <= x + dx < a.shape[1] and skin_now[y + dy, x + dx]
               for dy, dx in ((-1, 0), (0, -1), (0, 1))):
            out[y, x] = (11, 13, 18, 255)
    # capsules marked "erase": clear what is left in them, last (dark leftovers the refill rebuilt)
    for c in caps:
        if len(c) > 5 and c[5] == "erase":
            out[capsule(a.shape, *c[:5])] = 0
    return out
