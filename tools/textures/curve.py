# curve.py <quote.json> <uscita.webp>: curve di livello del terreno del gioco, linee chiare su trasparente (sfondo di pannelli e negozio)
import json, sys, numpy as np
from PIL import Image
d = json.load(open(sys.argv[1])); N = d['N']; h = np.array(d['a'], np.float32).reshape(N, N); print(h.min(), h.max())
def sfuma(a, s):
    k = np.exp(-np.arange(-3 * s, 3 * s + 1) ** 2 / (2 * s * s)); k /= k.sum()
    for ax in (0, 1): a = np.apply_along_axis(lambda r: np.convolve(np.pad(r, 3 * s, 'edge'), k, 'valid'), ax, a)
    return a
h = sfuma(h, 5); M = 2048; h = np.array(Image.fromarray(h).resize((M, M), 3)); h = sfuma(h, 4)
gy, gx = np.gradient(h); g = np.hypot(gx, gy) + 1e-6; out = np.zeros((M, M), np.float32)
for passo, w, a in ((.9, 1.5, .62), (4.5, 2.7, 1.0)):
    q = np.abs((h / passo + .5) % 1 - .5) * passo / g; out = np.maximum(out, np.clip(w / 1.0 + .5 - q, 0, 1) * a * np.clip(g / 2.2e-4, 0, 1))
A = Image.fromarray((out * 255).astype(np.uint8)).resize((1024, 1024), 1); im = Image.new('RGBA', (1024, 1024), (239, 230, 210, 0)); im.putalpha(A); im.save(sys.argv[2], quality=60, alpha_quality=55, method=6)
import os; print(os.path.getsize(sys.argv[2]))
