"""Material-ID texture for the 3D player, read from the approved 2D sprites.

The sprites are not orthographic views (front and back are 3/4, the face turns), so projecting their colours
straight onto the mesh smears. Instead each texel gets a MATERIAL (hair, skin, shirt, trousers, shoes) voted by
the sprite views that see it, limited by body-zone priors and smoothed on a 3D voxel grid; then sharp DECALS
(collar, stripe, logo) are taken from the front and side sprites. The head is mapped with its own
alignment (sprite head box to model head box, per view): hair gets the hair ramp, the face keeps the sprite's
own colours in a detail texture (exported as the glTF emissive texture). The texture stores the id;
the renderer shades each id with a 3-tone ramp picked from the sprite palette (RAMPS below), so every pixel of
the bake is a sprite colour.

Used by tools/rig3d.py (Blender coordinates: z up, front -y, character's right x < 0). Model 1 unit tall,
z in [-0.5, 0.5].
"""
import json
import numpy as np
from PIL import Image
from scipy import ndimage

# id: (name, [light, mid, dark]) - colours from the player sprites / art/palette/player.hex
RAMPS = {
    1: ('hair', [(84, 65, 66), (63, 48, 48), (50, 37, 39)]),
    2: ('skin', [(153, 126, 118), (129, 89, 93), (95, 71, 82)]),
    3: ('shirt', [(166, 37, 38), (123, 31, 35), (80, 23, 31)]),
    4: ('trousers', [(37, 38, 45), (31, 35, 44), (21, 19, 26)]),
    5: ('shoes', [(32, 26, 31), (24, 20, 26), (15, 13, 18)]),
    8: ('stripe', [(221, 191, 93), (221, 191, 93), (176, 150, 72)]),
    9: ('logo', [(195, 170, 143), (188, 164, 141), (153, 126, 118)]),
    10: ('face-dark', [(27, 10, 21)] * 3),
    11: ('eye-bag', [(95, 71, 82), (88, 64, 72), (80, 57, 66)]),
    12: ('collar', [(80, 23, 31), (80, 23, 31), (60, 18, 26)]),
    13: ('stain', [(110, 76, 84), (88, 64, 72), (70, 50, 58)]),
    14: ('face', [(255, 255, 255), (230, 230, 230), (200, 200, 200)]),   # multiplies the sprite colour in the detail texture
}
FACE, HEAD_Z, SLEEVE = 14, 0.19, -0.01
HAIR, SKIN, SHIRT, TROUSERS, SHOES = 1, 2, 3, 4, 5
CENTROIDS = {
    HAIR: [(63, 47, 47), (50, 37, 39), (84, 65, 66), (75, 58, 56)],
    SKIN: [(153, 126, 118), (129, 89, 93), (188, 164, 141), (110, 80, 84), (88, 64, 72), (95, 71, 82)],
    SHIRT: [(158, 42, 43), (123, 31, 35), (80, 23, 31), (100, 40, 45)],
}


def texels(cpos, cnor, cuv, T):
    """cpos/cnor: (F,3,3) corner positions/normals, cuv: (F,3,2) corner uvs (origin bottom-left).
    Returns texel rows, cols, positions, normals, face index."""
    P = np.stack([cuv[..., 0] * T - .5, (1 - cuv[..., 1]) * T - .5], -1)
    out = [[], [], [], [], []]
    for i in range(len(P)):
        a, b, c = P[i]
        lo = np.floor(np.minimum(np.minimum(a, b), c)).astype(int); hi = np.ceil(np.maximum(np.maximum(a, b), c)).astype(int)
        xs, ys = np.meshgrid(np.arange(max(lo[0], 0), min(hi[0], T - 1) + 1), np.arange(max(lo[1], 0), min(hi[1], T - 1) + 1))
        q = np.stack([xs.ravel(), ys.ravel()], 1).astype(float)
        m = np.array([[b[0] - a[0], c[0] - a[0]], [b[1] - a[1], c[1] - a[1]]])
        if abs(np.linalg.det(m)) < 1e-12: continue
        l = np.linalg.solve(m, (q - a).T).T; w = np.c_[1 - l.sum(1), l]
        ok = (w > -0.05).all(1)                     # a little bleed past the edge, so nearest sampling never hits empty texels
        if not ok.any(): continue
        w = np.clip(w[ok], 0, None); w /= w.sum(1, keepdims=True)
        out[0].append(q[ok, 1].astype(int)); out[1].append(q[ok, 0].astype(int))
        out[2].append(w @ cpos[i]); out[3].append(w @ cnor[i]); out[4].append(np.full(ok.sum(), i))
    r, c, pos, nor, fi = (np.concatenate(o) for o in out)
    nor /= np.linalg.norm(nor, axis=1, keepdims=True) + 1e-9
    return r, c, pos, nor, fi


class View:
    """A sprite seen as an orthographic camera: sx = world axis to screen right, d = horizontal direction towards
    the camera. The sprites are drawn from ~20 deg above (as the bake renders them), so the camera is tilted by
    PITCH: depth along d*cos + z*sin, screen up along -d*sin + z*cos. Mapping fits the sprite box to the model
    box (all vertices) and, for the head, the sprite head box (top to chin) to the model head (z > HEAD_Z)."""

    def __init__(self, path, sx, d, mirror, verts, headpts, pitch=20):
        im = np.array(Image.open(path).convert('RGBA')).astype(float)
        if mirror: im = im[:, ::-1]
        p = np.radians(pitch); dh = np.array(d, float); Z = np.array([0, 0, 1.])
        self.im, self.sx = im, np.array(sx, float)
        self.d, self.up = dh * np.cos(p) + Z * np.sin(p), -dh * np.sin(p) + Z * np.cos(p)
        a = im[..., 3] > 128
        self.inner = ndimage.binary_erosion(a, iterations=2)          # away from the sprite outline
        ys, xs = np.nonzero(a); self.box = (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)
        u, v = verts @ self.sx, verts @ self.up
        self.mod = (u.min(), u.max(), v.min(), v.max())
        # head: sprite rows from the top to the chin (last row before the red collar)
        red = a & (im[..., 0] > 90) & (im[..., 0] > 2 * im[..., 1])
        chin = np.nonzero(red.any(1))[0].min() - 1; top = ys.min()
        hx = np.nonzero(a[top:chin + 1].any(0))[0]
        hu, hv = headpts @ self.sx, headpts @ self.up
        self.hbox = (hx.min(), top, hx.max() + 1, chin + 1)
        self.hmod = (hu.min(), hu.max(), hv.min(), hv.max())

    def sample(self, pos, nor, head=False):
        x0, y0, x1, y1 = self.hbox if head else self.box
        u0, u1, v0, v1 = self.hmod if head else self.mod
        px = x0 + (pos @ self.sx - u0) / (u1 - u0) * (x1 - x0)
        py = y1 - (pos @ self.up - v0) / (v1 - v0) * (y1 - y0)
        ix = np.clip(px.astype(int), 0, self.im.shape[1] - 1); iy = np.clip(py.astype(int), 0, self.im.shape[0] - 1)
        depth = -(pos @ self.d)
        zb = np.full(self.im.shape[:2], np.inf); np.minimum.at(zb, (iy, ix), depth)
        vis = depth <= zb[iy, ix] + 0.02
        cos = np.clip(nor @ self.d, 0, None) * vis * (self.im[iy, ix, 3] > 128)
        return self.im[iy, ix, :3], cos, self.inner[iy, ix]


def is_hair(col):
    """Hair is grey-brown (B close to G); the skin shadows and eye bags are purple (B above G) or pink."""
    R, G, B = col.T
    return (R < 96) & (B - G < 5) & (R - G < 22) & (lum(col) >= 24)


def lum(c): return c @ np.array([.3, .59, .11])


def classify(col, allowed):
    """Nearest material centroid among the allowed ones; outline pixels (very dark) vote for nothing."""
    best = np.full(len(col), -1); bd = np.full(len(col), np.inf)
    for m, cs in CENTROIDS.items():
        d = np.min(np.stack([((col - np.array(c)) ** 2).sum(1) for c in cs]), 0)
        d[~allowed[m]] = np.inf
        upd = d < bd; best[upd] = m; bd[upd] = d[upd]
    best[lum(col) < 24] = -1
    return best


def paint(cpos, cnor, cuv, face_arm, views, T=512, voxel=0.008):
    """face_arm: (F,) bool, faces of the split-off arms. views: list of View.
    Returns ids (TxT uint8), detail (TxTx3 sprite colours on the face) and a count per material."""
    r, c, pos, nor, fi = texels(cpos, cnor, cuv, T)
    x, z = pos[:, 0], pos[:, 2]
    arm = face_arm[fi]
    # zone priors
    head, neck = z > 0.215, (z > 0.17) & (z <= 0.215)
    legs = (z <= -0.2) & ~arm
    allowed = {HAIR: head | neck, SKIN: head | neck | arm, SHIRT: ~head & ~legs}     # torso stains are not skin
    # votes from every view, weight cos^2
    votes = np.zeros((len(pos), 4))
    samples = []
    for v in views:
        col, cos, inner = v.sample(pos, nor); samples.append((v, col, cos, inner))
        lab = classify(col, allowed); w = cos ** 2
        for m in (HAIR, SKIN, SHIRT): votes[:, m] += w * (lab == m)
    # smooth votes on a voxel grid so labels follow the body, not the sprite noise
    lo = pos.min(0); g = ((pos - lo) / voxel).astype(int); shape = g.max(0) + 1
    lab = np.zeros(len(pos), int)
    grid = np.zeros((4,) + tuple(shape))
    for m in (HAIR, SKIN, SHIRT):
        np.add.at(grid[m], tuple(g.T), votes[:, m])
        grid[m] = ndimage.uniform_filter(grid[m], 3)
    sm = grid[:, g[:, 0], g[:, 1], g[:, 2]].T
    for m in (HAIR, SKIN, SHIRT): sm[~allowed[m], m] = -1
    lab = np.argmax(sm, 1)
    unseen = sm.max(1) <= 1e-6                                          # no view saw it: zone default
    lab[unseen & (head | neck)] = HAIR; lab[unseen & ~head & ~neck] = SHIRT; lab[unseen & arm & (z < 0.0)] = SKIN
    lab[legs] = np.where(z[legs] < -0.445, SHOES, TROUSERS)
    sl = arm & (z <= HEAD_Z); lab[sl] = np.where(z[sl] < SLEEVE, SKIN, SHIRT)          # short sleeves (sprite: end at the elbow)
    lab[~arm & (z > 0.165) & (z <= HEAD_Z) & (np.abs(x) < 0.06) & (pos[:, 1] < -0.02)] = SKIN   # throat (front only; the nape is collar)
    # head: hair or face from a vote of the head-aligned views (smoothed); the face keeps the sprite colours
    hd = z > HEAD_Z
    hv = np.zeros((hd.sum(), 2)); best = np.zeros(hd.sum()); detail = np.zeros((hd.sum(), 3))
    for v in views:
        col, cos, inner = v.sample(pos[hd], nor[hd], head=True)
        dark = lum(col) < 24
        w = cos ** 6 * ~(dark & ~inner)                     # the most head-on view decides; the outline votes for nothing
        hair = is_hair(col)
        hv[:, 0] += w * hair; hv[:, 1] += w * ~hair
        take = cos > best; best[take] = cos[take]; detail[take] = col[take]
    hg = g[hd]; hgrid = np.zeros((2,) + tuple(shape))
    for k in range(2):
        np.add.at(hgrid[k], tuple(hg.T), hv[:, k]); hgrid[k] = ndimage.uniform_filter(hgrid[k], 3)
    face = hgrid[1][tuple(hg.T)] > hgrid[0][tuple(hg.T)]
    hl = np.where(face, FACE, HAIR); hl[best <= 0] = HAIR
    lab[hd] = hl
    det = np.zeros((len(pos), 3)); det[np.nonzero(hd)[0]] = detail
    # body decals, sharp, from views that face the texel
    for v, col, cos, inner in samples:
        R, G, B = col.T
        ok = (cos > 0.45) & inner & ~hd
        lab[ok & (R > 170) & (G > 140) & (B < 130) & ~legs] = 8                       # stripe
        st = ok & ~legs & (lab == SHIRT) & (lum(col) > 45) & (lum(col) < 95) & (B > G + 2) & (R - G < 45)   # desaturated, not the red
        lab[st] = 13                                                                   # grime on the uniform
        if v.d[1] < -0.8:                                                              # front only
            lab[ok & ~legs & (z > 0.1) & (lum(col) < 40) & (lab == SHIRT)] = 12        # collar lines
            lab[ok & ~legs & (R > 170) & (G > 140) & (B >= 130) & (x < 0)] = 9         # logo, character's right chest
    # stripe: one clean band at the height and width the front sprite gives it (sprite pixels are dashed)
    sp = lab == 8
    if sp.sum() > 20:
        zc, (xa, xb) = np.median(z[sp]), np.percentile(x[sp], [2, 98])
        lab[sp] = SHIRT
        band = ~hd & ~legs & ~arm & (nor[:, 1] < -0.15) & (np.abs(z - zc) < 0.0095) & (x > xa - 0.01) & (x < xb + 0.01) & np.isin(lab, (SHIRT, 13))
        lab[band] = 8
    ids = np.zeros((T, T), np.uint8); ids[r, c] = lab
    dimg = np.zeros((T, T, 3)); dimg[r, c] = np.where((lab == FACE)[:, None], det, 0)
    # fill every empty texel from its nearest painted one, so nearest sampling at island borders never misses
    idx = ndimage.distance_transform_edt(ids == 0, return_distances=False, return_indices=True)
    ids = ids[idx[0], idx[1]]; dimg = dimg[idx[0], idx[1]]
    info = {RAMPS[k][0]: int((lab == k).sum()) for k in RAMPS}
    return ids, dimg.astype(np.uint8), info


def id_png(ids):
    """Store id * 16 + 8 so the value survives sRGB/8-bit handling; the shader reads floor(v * 255 / 16)."""
    return Image.fromarray((ids.astype(int) * 16 + 8).clip(0, 255).astype(np.uint8)).convert('RGB')


def albedo_png(ids, detail):
    """Preview: mid tone of each material, sprite colours on the face."""
    lut = np.zeros((256, 3), np.uint8)
    for k, (_, ramp) in RAMPS.items(): lut[k] = ramp[1]
    out = lut[ids]; f = ids == FACE; out[f] = detail[f]
    return Image.fromarray(out)


def ramps_json(path):
    json.dump({str(k): {'name': n, 'ramp': r} for k, (n, r) in RAMPS.items()}, open(path, 'w'), indent=1)
