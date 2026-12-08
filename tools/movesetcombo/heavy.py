#!/usr/bin/env python3
"""Heavy (two-handed transpallet) moveset + lid slung on the back.

Both hands are on the transpallet, so the lid cannot be used: it rides on the back for the whole move.
  side : 'edge' view along the spine, just behind the back line, behind the body
  front: 'back' view (inner face) behind the torso, tilted, top corner showing past the shoulder
  back : 'front' view (outer face) on the upper back, over the shirt; skin and the shaft (keep segments
         in heavy.json) stay on top
Placement comes from the shirt (largest red blob) of each frame; heavy.json holds per-frame overrides.

  python tools/movesetcombo/heavy.py [review_dir]
"""
import json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from eng import *
from holdcut import _comps
from PIL import Image

B = ROOT + 'art/sprites/player/frames/src/bare/'
OUT = ROOT + 'art/sprites/player/frames/src/armed/'
STRIPS = {'heavy': 12, 'heavy-front-a': 6, 'heavy-front-b': 6, 'heavy-back-a': 6, 'heavy-back-b': 6}
SIDEVIEW = os.environ.get('SIDEVIEW', 'tq-right')
OV = json.load(open(HERE + 'heavy.json')) if os.path.exists(HERE + 'heavy.json') else {}


def shirt(f):
    r, g, b = [f[..., i].astype(int) for i in range(3)]
    m = (f[..., 3] > 0) & (r > 70) & (r > 2.2 * g) & (r > 2 * b)
    # the shirt is the compact red blob; the transpallet shaft is red too but thin or sparse
    def score(c):
        c = np.array(c); h = np.ptp(c[:, 0]) + 1; w = np.ptp(c[:, 1]) + 1
        return len(c) if min(h, w) >= 12 and len(c) / (h * w) >= .4 else 0
    cs = _comps(m) if m.any() else []
    c = max(cs, key=lambda c: (score(c), len(c))) if cs else []
    out = np.zeros(m.shape, bool)
    for y, x in c: out[y, x] = True
    return out


def spec(k, f):
    sh = shirt(f); ys, xs = np.nonzero(sh); top, bot = ys.min(), ys.max()
    if 'front' in k:
        # left shoulder is image right: the lid's top corner shows past that shoulder
        r = int(np.percentile(xs, 97))
        return dict(w='shield', view='back', a=-20, x=r - 3, y=int(top) + 7, layer='behind', snap=False)
    if 'back' in k:
        cx = int(np.median(xs))
        return dict(w='shield', view='front', a=8, x=cx, y=int(top) + 15, layer='front', snap=False, masks=['skin'])
    rows = [y for y in range(top + 3, bot - 2) if sh[y].any()]
    lx = np.array([np.nonzero(sh[y])[0].min() for y in rows]); a, b = np.polyfit(rows, lx, 1)
    ym = int((top + bot) / 2) - 3; xe = int(a * ym + b)
    return dict(w='shield', view=SIDEVIEW, a=round(math.degrees(math.atan2(-a, 1))), x=xe - 3, y=ym, layer='behind', snap=False)


def gif(a, path, k=2, ms=130):
    fr = []
    for f in a:
        im = Image.fromarray(f); bg = Image.new('RGBA', im.size, (40, 40, 44, 255)); bg.alpha_composite(im)
        fr.append(bg.convert('RGB').resize((im.width * k, im.height * k), Image.NEAREST))
    fr[0].save(path, save_all=True, append_images=fr[1:], duration=ms, loop=0)


def build(k):
    a = np.array(Image.open(B + f'moveset-{k}.png').convert('RGBA')); n = STRIPS[k]; fw = a.shape[1] // n
    frs = [a[:, i * fw:(i + 1) * fw] for i in range(n)]
    sp = [spec(k, f) for f in frs]
    for i, o in OV.get(k, {}).items(): sp[int(i)] = dict(sp[int(i)], **o)
    out, pad = strip(frs, sp); return out, pad, sp


if __name__ == '__main__':
    rev = sys.argv[1] if len(sys.argv) > 1 else None
    meta = {}
    for k in STRIPS:
        a, pad, sp = build(k); name = f'moveset-{k}-transpallet-shield'
        if rev: review2(a, rev.rstrip('/') + f'/v-{k}.png', cols=6); print(k, a.shape, pad); continue
        Image.fromarray(np.concatenate(list(a), 1)).save(OUT + name + '.png')
        gif(a, OUT + name + '.gif'); meta[name] = dict(size=list(a.shape[1:3]), pad=list(pad), frames=len(a), specs=sp)
        print(name, a.shape[1:3], pad)
    if meta:
        p = OUT + 'moveset-combo.json'; d = json.load(open(p)); d.update(meta); json.dump(d, open(p, 'w'), indent=1, default=int)
