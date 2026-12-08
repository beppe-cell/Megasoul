#!/usr/bin/env python3
"""Walk / run / idle with the transpallet: the lid rides on the back (both hands are needed for the
transpallet, so the lid cannot be used). Same placement as heavy.py, from each frame's shirt blob.
Reads {anim}16-{view}-transpallet.png, writes {anim}16-{view}-transpallet-shield.png/.gif and
preview-transpallet-shield.gif (rows walk/run/idle, columns front/back/right/left, 80 ms).
Left = right mirrored: the frame is flipped, the lid placed as for the right view, then flipped back.

  python tools/movesetcombo/backlid.py
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from heavy import *

A = ROOT + 'art/sprites/player/frames/src/armed/'
OVL = json.load(open(HERE + 'backlid.json')) if os.path.exists(HERE + 'backlid.json') else {}
VIEWS = ['front', 'back', 'right', 'left']


def head(f, near=None):
    """top of the head and the x middle of its top 10 rows; `near` (x of the head in the previous frame)
    limits the search to 16 px around it so a raised weapon is not taken for the head"""
    al = f[..., 3] > 0
    if near is not None:
        m = np.zeros_like(al); m[:, max(0, near - 16):near + 16] = True; al &= m
    ys, xs = np.nonzero(al); t = ys.min(); return int(np.median(xs[ys < t + 10])), int(t)


_REF = {}


def frame_spec(view, f, near=None):
    if view in ('front', 'back'): return spec('heavy-' + view, f)
    # side: walk and run hold the transpallet across the shirt, so the lid keeps the offset from the
    # head that it has in idle-right frame 0 (where the shirt is clear)
    if 'side' not in _REF:
        g = np.array(Image.open(A + 'idle16-right-transpallet.png').convert('RGBA')); g = g[:, :g.shape[1] // 16]
        s = spec('heavy', g); hx, hy = head(g); _REF['side'] = (s, s['x'] - hx, s['y'] - hy)
    s, dx, dy = _REF['side']; hx, hy = head(f, near)
    return dict(s, x=hx + dx, y=hy + dy, head=hx)


def build_loco(an, view):
    a = np.array(Image.open(A + f'{an}16-{view}-transpallet.png').convert('RGBA')); fw = a.shape[1] // 16
    out, sp, near = [], [], None
    for i in range(16):
        f = a[:, i * fw:(i + 1) * fw]
        g = f[:, ::-1].copy() if view == 'left' else f
        s = dict(frame_spec(view, g, near), **OVL.get(f'{an}-{view}', {}).get(str(i), {}))
        near = s.get('head', near)
        r = render(g, s)[P:P + g.shape[0], P:P + g.shape[1]]
        out.append(r[:, ::-1] if view == 'left' else r); sp.append(s)
    return np.stack(out), sp


def gif80(frames, path):
    fr = []
    for f in frames:
        im = Image.fromarray(f); bg = Image.new('RGBA', im.size, (40, 40, 44, 255)); bg.alpha_composite(im)
        fr.append(bg.convert('RGB').resize((im.width * 2, im.height * 2), Image.NEAREST))
    fr[0].save(path, save_all=True, append_images=fr[1:], duration=80, loop=0)


if __name__ == '__main__':
    grid = {}
    for an in ['walk', 'run', 'idle']:
        for v in VIEWS:
            st, sp = build_loco(an, v); grid[an, v] = st
            Image.fromarray(np.concatenate(list(st), 1)).save(A + f'{an}16-{v}-transpallet-shield.png')
            gif80(st, A + f'{an}16-{v}-transpallet-shield.gif'); print(an, v, st.shape)
    h, w = grid['walk', 'front'].shape[1:3]; fr = []
    for i in range(16):
        c = Image.new('RGBA', (w * 4, h * 3), (40, 40, 44, 255))
        for r, an in enumerate(['walk', 'run', 'idle']):
            for k, v in enumerate(VIEWS): c.alpha_composite(Image.fromarray(grid[an, v][i]), (k * w, r * h))
        fr.append(c.convert('RGB'))
    fr[0].save(A + 'preview-transpallet-shield.gif', save_all=True, append_images=fr[1:], duration=80, loop=0)
