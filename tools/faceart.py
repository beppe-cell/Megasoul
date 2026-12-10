"""Painted face of the Meshy player (tools/meshy3d.py paint): a front decal drawn on the sculpt's own features.

The face is mirror-symmetric after meshy3d.symmetrize, so every shape is drawn on one half (|x|, z) in the front
projection (Blender: x right of the viewer = character's left, z up), with curves measured on a 0.2 mm front map
of the sculpt (lash grooves, lid rims, iris domes, brow bars, mouth groove). Colours follow the reference sprite
(art/raw/player-seed.jpg): pale greyish skin, purple-grey tired sockets and dark bags, half-closed nearly black
eyes with a little sclera at the corners, flat dark brows, a small dark mouth.

    /opt/bpyenv/bin/python tools/faceart.py OUT.png [--map FACEMAP.npz]   # decal sheet (+ overlay on the sculpt)

decal(x, z) -> (rgb 0..255, alpha 0..1) for any points; texpaint blends it over the skin of the front-facing face.
"""
import numpy as np

# ---- features measured on the symmetric sculpt (front map, 0.2 mm), half face: (|x|, z)
IRIS = (0.0585, 0.2680, 0.0185)               # iris dome: centre, radius
PUPIL_R = 0.0072
LASH = ((0.0290, 0.2715), (0.0400, 0.2735), (0.0500, 0.2742), (0.0600, 0.2738), (0.0700, 0.2722),
        (0.0800, 0.2700), (0.0890, 0.2668))   # upper lid: the lash groove
LOWER = ((0.0290, 0.2700), (0.0330, 0.2655), (0.0370, 0.2605), (0.0410, 0.2570), (0.0450, 0.2545),
         (0.0500, 0.2515), (0.0585, 0.2493), (0.0650, 0.2503), (0.0700, 0.2515), (0.0750, 0.2530),
         (0.0800, 0.2560), (0.0850, 0.2605), (0.0890, 0.2662))   # lower lid: its edge (hugs the iris dome)
LOWER_RIM = 0.0055                            # rim width below the edge
BAG = ((0.026, 0.266), (0.035, 0.246), (0.050, 0.236), (0.065, 0.234), (0.080, 0.238), (0.092, 0.250),
       (0.098, 0.262))                        # outer ring of the eye bag
UPLID = 0.0100                                # height of the upper lid above the lash groove
BROW_BOT = ((0.0270, 0.2938), (0.0280, 0.2926), (0.0300, 0.2908), (0.0340, 0.2902), (0.0400, 0.2908), (0.0460, 0.2920),
            (0.0520, 0.2936), (0.0580, 0.2954), (0.0640, 0.2972), (0.0700, 0.2988), (0.0760, 0.2994), (0.0820, 0.2992),
            (0.0860, 0.2988), (0.0890, 0.3002))   # sculpted brow bar: lower edge (steep)
BROW_TOP = ((0.0270, 0.2950), (0.0280, 0.2985), (0.0300, 0.3015), (0.0340, 0.3035), (0.0400, 0.3046), (0.0460, 0.3050),
            (0.0520, 0.3062), (0.0580, 0.3070), (0.0640, 0.3078), (0.0700, 0.3083), (0.0760, 0.3090), (0.0820, 0.3088),
            (0.0860, 0.3066), (0.0890, 0.3016))   # upper edge (soft slope into the forehead)
NOSE = (0.0, 0.2220, 0.0130)
MOUTH = ((0.000, 0.1875), (0.015, 0.1872), (0.028, 0.1862), (0.036, 0.1850), (0.040, 0.1840))
LIP_LOW = (0.176, 0.186)

COL = dict(
    skin=(200, 178, 158), tired=(122, 92, 108), bag=(72, 48, 64), socket=(132, 100, 114), rim=(150, 104, 112),
    lash=(22, 16, 22), sclera=(214, 204, 200), sclera_sh=(150, 136, 142), iris=(34, 24, 28), iris_lo=(74, 52, 50),
    pupil=(10, 8, 12), shine=(246, 244, 240), brow=(40, 30, 32), mouth=(64, 42, 46), lip=(170, 128, 126),
    flush=(196, 140, 132), forehead=(150, 120, 132),
)


def _sm(e0, e1, v):
    t = np.clip((v - e0) / (e1 - e0), 0, 1); return t * t * (3 - 2 * t)


def _curve(pts, ax):
    p = np.array(pts); return np.interp(ax, p[:, 0], p[:, 1], left=np.nan, right=np.nan)


def _curvec(pts, ax):
    """Same, held flat past the ends (for soft fields that fade out with a window instead)."""
    p = np.array(pts); return np.interp(ax, p[:, 0], p[:, 1])


def _poly_dist(pts, x, z):
    """Distance from (x, z) to a polyline."""
    p = np.array(pts, float); d = np.full(np.shape(x), np.inf); t_best = np.zeros(np.shape(x))
    L = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    for i in range(len(p) - 1):
        a, b = p[i], p[i + 1]; ab = b - a
        t = np.clip(((x - a[0]) * ab[0] + (z - a[1]) * ab[1]) / (ab @ ab), 0, 1)
        di = np.hypot(x - a[0] - t * ab[0], z - a[1] - t * ab[1])
        better = di < d; d = np.where(better, di, d); t_best = np.where(better, (L[i] + t * (L[i + 1] - L[i])) / L[-1], t_best)
    return d, t_best


class _Canvas:
    def __init__(self, n):
        self.rgb = np.zeros((n, 3)); self.a = np.zeros(n)

    def put(self, m, name, k=1.0):
        """Paint colour `name` with coverage m * k over what is there (premultiplied 'over')."""
        w = np.clip(np.asarray(m, float) * k, 0, 1)
        self.rgb = self.rgb * (1 - w[:, None]) + np.array(COL[name], float) * w[:, None]
        self.a = self.a + (1 - self.a) * w


def decal(x, z):
    """rgb (N,3) and alpha (N,) of the painted face at front-projection points (x, z) (any shape, flattened)."""
    shape = np.shape(x); x = np.ravel(x).astype(float); z = np.ravel(z).astype(float)
    ax = np.abs(x); cv = _Canvas(len(x))
    px = 0.0004                                                              # soft edge (~2 texels)
    # -- forehead under the fringe and the tired sockets (the sprite's purple upper face, softened)
    cv.put(_sm(0.285, 0.335, z) * (1 - _sm(0.10, 0.13, ax)), 'forehead', 0.45)
    ex, ez, er = IRIS
    sock = np.exp(-(((ax - ex) / 0.040) ** 2 + ((z - ez + 0.004) / 0.026) ** 2))
    cv.put(sock, 'socket', 0.65)
    # -- cheeks and nose: a faint cold flush
    cv.put(np.exp(-(((ax - 0.072) / 0.028) ** 2 + ((z - 0.214) / 0.016) ** 2)), 'flush', 0.16)
    nx, nz, nr = NOSE
    cv.put(np.exp(-((x / 0.012) ** 2 + ((z - nz - 0.002) / 0.011) ** 2)), 'flush', 0.30)
    cv.put(np.exp(-((x / 0.010) ** 2 + ((z - (nz - nr) + 0.0005) / 0.0025) ** 2)), 'tired', 0.35)   # under the tip
    # -- eye bags: dark under the lower rim, fading out at the outer ring
    lo = _curvec(LOWER, ax); bg = _curvec(BAG, ax)
    win = _sm(0.018, 0.030, ax) * (1 - _sm(0.088, 0.099, ax))                 # soft inner and outer ends
    inbag = (lo - z) / np.maximum(lo - bg, 1e-4)                               # 0 at the lid edge, 1 at the ring
    bagm = _sm(-0.12, 0.05, inbag) * (1 - _sm(0.55, 1.05, inbag)) * win
    cv.put(bagm, 'tired', 0.85)
    cv.put(_sm(-0.12, 0.05, inbag) * (1 - _sm(0.05, 0.6, inbag)) * win, 'bag', 0.85)
    rim = _sm(-0.12, 0.05, inbag) * (1 - _sm(0.0, 1.0, (lo - z) / LOWER_RIM)) * win
    cv.put(rim, 'rim', 0.55)
    # -- upper lid: tired skin above the lash groove
    lid = (z - _curvec(LASH, ax)) / UPLID
    cv.put(_sm(-0.25, 0.0, lid) * (1 - _sm(0.4, 1.3, lid)) * _sm(0.020, 0.030, ax) * (1 - _sm(0.088, 0.100, ax)), 'tired', 0.55)
    up = _curve(LASH, ax)
    # -- the opening: sclera, iris, pupil, catch lights
    inside = np.nan_to_num(np.minimum(up - z, z - lo), nan=-1)
    op = _sm(-px / 2, px, inside)
    cv.put(op, 'sclera')
    cv.put(op * (1 - _sm(0.0, 0.004, np.nan_to_num(up - z, nan=1))), "sclera_sh", 0.8)              # lid shadow on the white
    ri = np.hypot(ax - ex, z - ez)
    iris = op * (1 - _sm(er - px * 1.5, er, ri))
    t = np.clip((ez - z) / er, -1, 1)                                         # lighter at the bottom of the iris
    cv.put(iris, 'iris')
    cv.put(iris * _sm(0.15, 0.85, t) * (1 - _sm(er * 0.7, er * 0.95, ri)), 'iris_lo', 0.55)
    cv.put(iris * _sm(er * 0.85, er, ri), 'pupil', 0.5)                        # dark limbal ring
    cv.put(op * (1 - _sm(PUPIL_R - px, PUPIL_R + px * 0.5, ri)), 'pupil')
    cv.put(op * (1 - _sm(0.0, 0.0035, np.nan_to_num(up - z, nan=1))), "pupil", 0.45)                 # top of the eye in the lid's shadow
    for sx, sz, sr in ((0.0055, 0.0040, 0.0030), (-0.0060, -0.0070, 0.0013)):   # same light side on both eyes
        cv.put(op * (1 - _sm(sr - px * 0.5, sr + px * 0.5, np.hypot(x - np.sign(x) * ex - sx, z - ez - sz))), 'shine')
    # -- lash line: thick on the groove, tapering to the inner corner, a short flick out at the outer corner
    d, s = _poly_dist(LASH, ax, z)
    w = 0.0006 + 0.0011 * _sm(0.0, 0.55, s)                                   # half width
    above = z > _curve(LASH, np.clip(ax, LASH[0][0], LASH[-1][0])) - 0.0002
    w = np.where(above, w, w * 0.55)                                         # mostly on the lid side of the groove
    cv.put(1 - _sm(w - px * 0.5, w + px * 0.5, d), 'lash')
    fx, fz = LASH[-1]
    fl = _poly_dist(((fx - 0.004, fz + 0.0008), (fx + 0.0035, fz - 0.0012)), ax, z)[0]
    cv.put(1 - _sm(0.0008 - px * 0.5, 0.0008 + px * 0.5, fl), 'lash')
    # lower lash line: thin and broken, darker toward the outer corner
    d, s = _poly_dist(LOWER, ax, z)
    cv.put((1 - _sm(0.00035, 0.0008, d)) * (z <= lo + 0.0004) * _sm(0.25, 0.8, s), 'lash', 0.55)
    # -- brows: the whole sculpted bar, dark, the inner end a little lighter (hair thins out there)
    bb = _curve(BROW_BOT, ax); bt = _curve(BROW_TOP, ax)
    ins = np.nan_to_num(np.minimum(z - bb, bt - z), nan=-1)
    endx = np.minimum(ax - BROW_BOT[0][0], BROW_BOT[-1][0] - ax)
    brow = _sm(-px / 2, px, ins) * _sm(-px / 2, px, endx)
    cv.put(brow * (0.8 + 0.2 * _sm(0.03, 0.045, ax)), 'brow')
    # -- mouth: dark groove line, lower lip a touch of colour
    d, _ = _poly_dist(MOUTH, ax, z)
    mz = _curve(MOUTH, np.clip(ax, 0, MOUTH[-1][0]))
    cv.put(1 - _sm(0.0006, 0.0014, d), 'mouth', 0.9)
    lip = np.exp(-((ax / 0.022) ** 2)) * _sm(LIP_LOW[0], LIP_LOW[0] + 0.004, z) * (1 - _sm(mz - 0.002, mz - 0.0006, z))
    cv.put(lip, 'lip', 0.35)
    return cv.rgb.reshape(shape + (3,)), cv.a.reshape(shape)


def sheet(out, fmap=None):
    from PIL import Image
    R = 0.0002; X = np.arange(-0.15, 0.15, R); Z = np.arange(0.36, 0.13, -R)
    xx, zz = np.meshgrid(X, Z)
    rgb, a = decal(xx, zz)
    base = np.array(COL['skin'], float)
    img = base * (1 - a[..., None]) + rgb * a[..., None]
    if fmap is not None:                                                     # shaded with the sculpt's normals
        N = np.load(fmap)['N']; L = np.array([0.3, -0.8, 0.5]); L /= np.linalg.norm(L)
        sh = np.nan_to_num(np.clip((N * L).sum(2), 0, 1), nan=0.0)
        img = np.concatenate([img, img * (0.35 + 0.75 * sh[..., None])], 1)
    Image.fromarray(img.clip(0, 255).astype(np.uint8)).save(out)


if __name__ == '__main__':
    import sys
    a = sys.argv[1:]
    sheet(a[0], a[a.index('--map') + 1] if '--map' in a else None)
