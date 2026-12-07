#!/usr/bin/env python3
"""Write the moveset weapon+shield strips to art/sprites/player/frames/src/armed/.

Light attacks (cutter in the bare sheets): adds the lid in the free left hand.
Shield moves (lid in the bare sheets): adds the cutter or the transpallet in the free right hand.
Per frame `gen.spec` picks view, angle, layer (front of / behind the body) and which body pixels
(fist, lid) stay on top so the weapon reads as gripped. Hand points: hands.json; manual fixes:
over.json; Gemini hand swaps: gen.MIRROR.

  python tools/movesetcombo/export.py
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gen import *
from PIL import Image

OUT = ROOT + 'art/sprites/player/frames/src/armed/'
WN = {'shield': 'cutter', 'cutter': 'cutter', 'tp': 'transpallet'}


def gif(a, path, k=2, ms=130):
    fr = []
    for f in a:
        im = Image.fromarray(f); bg = Image.new('RGBA', im.size, (40, 40, 44, 255)); bg.alpha_composite(im)
        fr.append(bg.convert('RGB').resize((im.width * k, im.height * k), Image.NEAREST))
    fr[0].save(path, save_all=True, append_images=fr[1:], duration=ms, loop=0)


meta = {}
for k in STR:
    for w in (['shield'] if k.startswith('light') else ['cutter', 'tp']):
        a, pad, sp = build(k, w)
        name = f'moveset-{k}-{WN[w]}-shield'
        Image.fromarray(np.concatenate(list(a), 1)).save(OUT + name + '.png')
        gif(a, OUT + name + '.gif')
        meta[name] = dict(size=list(a.shape[1:3]), pad=list(pad), frames=len(a),
                          mirrored=[i for (kk, i) in MIRROR if kk == k], specs=sp)
        print(name, a.shape[1:3], pad)
json.dump(meta, open(OUT + 'moveset-combo.json', 'w'), indent=1, default=int)
