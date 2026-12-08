"""Repaint a 3D model's texture by projecting the approved 2D sprites onto it.

Each texel gets its 3D position and normal (rasterised in UV space). It is projected orthographically into
the front, back and side sprites (side used for both flanks, mirrored), occlusion-tested with a per-view
depth buffer, and the visible samples are blended with weight max(0, n . view)^8. Texels no view sees keep
the model's own texture. Sprite silhouettes are fitted to the model's bounds per view.

    python tools/projpaint.py IN.glb OUT.glb --front F.png --back B.png --side S.png [--linear-in] [--keep-front] [--tex 1024]

Model axes: y up, front faces +z. The side sprite faces screen right (seen from -x).
--linear-in: the input texture stores linear colour (TRELLIS); convert it to sRGB before mixing.
"""
import argparse, json, numpy as np, trimesh
from PIL import Image


def texels(mesh, T):
    """Rasterise all triangles in UV space: returns texel (row, col), 3D position, normal."""
    uv = mesh.visual.uv.copy(); V = mesh.vertices; F = mesh.faces; N = mesh.vertex_normals
    P = np.stack([uv[:, 0] * T - .5, (1 - uv[:, 1]) * T - .5], 1)        # trimesh uv origin is bottom-left
    rows, cols, pos, nor = [], [], [], []
    for f in F:
        a, b, c = P[f]
        x0, y0 = np.floor(np.minimum(np.minimum(a, b), c)).astype(int); x1, y1 = np.ceil(np.maximum(np.maximum(a, b), c)).astype(int)
        xs, ys = np.meshgrid(np.arange(max(x0, 0), min(x1, T - 1) + 1), np.arange(max(y0, 0), min(y1, T - 1) + 1))
        q = np.stack([xs.ravel(), ys.ravel()], 1).astype(float)
        m = np.array([[b[0] - a[0], c[0] - a[0]], [b[1] - a[1], c[1] - a[1]]])
        if abs(np.linalg.det(m)) < 1e-9: continue
        l = np.linalg.solve(m, (q - a).T).T; w = np.c_[1 - l.sum(1), l]
        ok = (w > -0.02).all(1)                                           # small margin closes seams
        if not ok.any(): continue
        w = w[ok]; rows.append(q[ok, 1].astype(int)); cols.append(q[ok, 0].astype(int))
        pos.append(w @ V[f]); nor.append(w @ N[f])
    nor = np.concatenate(nor); nor /= np.linalg.norm(nor, axis=1, keepdims=True) + 1e-9
    return np.concatenate(rows), np.concatenate(cols), np.concatenate(pos), nor


def sprite(path):
    im = np.array(Image.open(path).convert('RGBA')).astype(float)
    ys, xs = np.nonzero(im[..., 3] > 0)
    return im, (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)


POW = 8


def project(pos, nor, view, img, box, bounds):
    """view: (screen-x axis, view dir towards camera). Returns colour, weight per texel."""
    sx, d = view
    u = pos @ sx; v = pos[:, 1]; depth = -(pos @ d)                      # smaller depth = closer to camera
    lo, hi = bounds[0] @ sx, bounds[1] @ sx
    umin, umax = min(lo, hi), max(lo, hi)
    x0, y0, x1, y1 = box
    px = x0 + (u - umin) / (umax - umin) * (x1 - x0)
    py = y1 - (v - bounds[0][1]) / (bounds[1][1] - bounds[0][1]) * (y1 - y0)
    ix = np.clip(px.astype(int), 0, img.shape[1] - 1); iy = np.clip(py.astype(int), 0, img.shape[0] - 1)
    zb = np.full(img.shape[:2], np.inf); np.minimum.at(zb, (iy, ix), depth)
    eps = 0.02 * (bounds[1][1] - bounds[0][1])
    vis = depth <= zb[iy, ix] + eps
    c = img[iy, ix]
    cos = np.clip(nor @ d, 0, None) * vis * (c[:, 3] > 128)
    return c[:, :3], cos ** POW, cos


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('inp'); ap.add_argument('out')
    ap.add_argument('--front', required=True); ap.add_argument('--back', required=True); ap.add_argument('--side', required=True)
    ap.add_argument('--linear-in', action='store_true'); ap.add_argument('--tex', type=int, default=1024)
    ap.add_argument('--keep-front', action='store_true', help='front view contributes the model texture, not the sprite')
    a = ap.parse_args()
    scene = trimesh.load(a.inp); mesh = list(scene.geometry.values())[0]
    T = a.tex
    base = np.array(mesh.visual.material.baseColorTexture.convert('RGB').resize((T, T), Image.LANCZOS)).astype(float)
    if a.linear_in: base = 255 * (base / 255) ** (1 / 2.2)
    r, c, pos, nor = texels(mesh, T)
    b = mesh.bounds
    X, Z = np.array([1., 0, 0]), np.array([0, 0, 1.])
    views = [(a.front, (X, Z), False), (a.back, (-X, -Z), False), (a.side, (Z, -X), False), (a.side, (Z, X), True)]
    acc = np.zeros((len(r), 3)); wsum = np.zeros(len(r)); cmax = np.zeros(len(r))
    for path, view, mirror in views:
        img, box = sprite(path)
        if mirror:                                                         # +x flank: mirrored side sprite, screen x = -z
            img = img[:, ::-1]; W = img.shape[1]; box = (W - box[2], box[1], W - box[0], box[3]); view = (-view[0], view[1])
        col, w, cos = project(pos, nor, view, img, box, b); cmax = np.maximum(cmax, cos)
        if a.keep_front and path == a.front: col = base[r, c]
        acc += col * w[:, None]; wsum += w
    out = base.copy()
    seen = wsum > 1e-4
    mix = np.clip((cmax - 0.05) / 0.25, 0, 1)[:, None]                     # fade to base only where every view grazes
    painted = acc / np.maximum(wsum, 1e-9)[:, None]
    out[r[seen], c[seen]] = (painted * mix + base[r, c] * (1 - mix))[seen]
    tex = Image.fromarray(out.clip(0, 255).astype(np.uint8))
    mesh.visual.material.baseColorTexture = tex
    mesh.export(a.out)
    tex.save(a.out.rsplit('.', 1)[0] + '-tex.png')
    meta = dict(source=a.inp, front=a.front, back=a.back, side=a.side, linear_in=a.linear_in, keep_front=a.keep_front, tex=T,
                texels=int(len(r)), painted=float(seen.mean()), tool='tools/projpaint.py')
    json.dump(meta, open(a.out.rsplit('.', 1)[0] + '.json', 'w'), indent=1)
    print(json.dumps(meta))


if __name__ == '__main__':
    main()
