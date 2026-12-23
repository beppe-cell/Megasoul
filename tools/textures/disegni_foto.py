"""Da immagini quadrate (generate o fotografate) ai disegni delle skin: ritaglio, bordi uniti senza cucitura, luminosita', parti che brillano.

uso: python disegni_foto.py <uscita> nome=immagine [nome=immagine ...]
I bordi si uniscono lungo il taglio meno visibile nella fascia di sovrapposizione, non con una dissolvenza, cosi' i motivi restano nitidi.
Nel canale alfa: 0,4 = non brilla, 1 = brilla del tutto (sotto 0,4 il browser perderebbe il colore).
"""
import sys, os
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, uniform_filter

LATO = 512
# quanto brilla: soglie di luminosita' (sotto niente, sopra tutto); luce: luminosita' media voluta, None = com'e'
VOCI = {'lava': dict(brilla=(.34, .62)), 'fulmine': dict(brilla=(.42, .74)), 'circuito': dict(brilla=(.36, .62)), 'galassia': dict(brilla=(.55, .85))}

def taglio(C):                       # percorso verticale di costo minimo
    h, w = C.shape; D = C.copy(); P = np.zeros((h, w), int)
    for y in range(1, h):
        q = np.pad(D[y - 1], 1, constant_values=1e9); s = np.stack([q[:-2], q[1:-1], q[2:]]); k = s.argmin(0); P[y] = k - 1; D[y] += s.min(0)
    x = np.zeros(h, int); x[-1] = D[-1].argmin()
    for y in range(h - 1, 0, -1): x[y - 1] = np.clip(x[y] + P[y, x[y]], 0, w - 1)
    return x

def unisci(I, m, sf=2.0):            # fa combaciare destra e sinistra
    h, w, _ = I.shape; A, B = I[:, w - m:], I[:, :m]; d = uniform_filter(((A - B) ** 2).sum(2), 5); lim = int(m * .08); d[:, :lim] += 9; d[:, -lim:] += 9
    # chiude anche in verticale: il taglio parte e finisce alla stessa colonna
    x = taglio(np.concatenate([d, d])); x = x[h // 2: h // 2 + h]; x = np.roll(x, h // 2); M = (np.arange(m)[None] >= x[:, None]).astype(float); M = gaussian_filter(M, sf, mode='nearest')[..., None]
    O = I[:, :w - m].copy(); O[:, :m] = A * (1 - M) + B * M; return O

def fai(src, nome):
    im = Image.open(src).convert('RGB'); w, h = im.size; l = int(min(w, h) * .925); x0 = (w - min(w, h)) // 2 + int(min(w, h) * .01); y0 = (h - min(w, h)) // 2 + int(min(w, h) * .01)   # via il bordo e l'angolo della filigrana
    im = im.crop((x0, y0, x0 + l, y0 + l)); im = im.resize((1200, 1200), Image.LANCZOS); I = np.asarray(im).astype(float) / 255; m = 200
    # toglie le ombre larghe: porta la luminosita' locale verso la media
    L = I.mean(2); B = gaussian_filter(L, 160, mode='reflect'); I = np.clip(I * (1 + .8 * (L.mean() / np.maximum(B, .05) - 1))[..., None], 0, 1)
    I = unisci(I, m); I = unisci(I.transpose(1, 0, 2), m).transpose(1, 0, 2); q = VOCI.get(nome, {}); a = np.full(I.shape[:2], .4)
    if 'brilla' in q: v = I.max(2) * .6 + I.mean(2) * .4; s = np.clip((v - q['brilla'][0]) / (q['brilla'][1] - q['brilla'][0]), 0, 1); a = .4 + .6 * s * s * (3 - 2 * s)
    R = np.dstack([I, a]); R = np.dstack([np.asarray(Image.fromarray((np.tile(R[..., k], (3, 3)) * 255).astype('uint8')).resize((LATO * 3, LATO * 3), Image.LANCZOS))[LATO:LATO * 2, LATO:LATO * 2] for k in range(4)])
    return Image.fromarray(R, 'RGBA')

if __name__ == '__main__':
    out = sys.argv[1]
    for v in sys.argv[2:]: n, f = v.split('=', 1); im = fai(f, n); p = os.path.join(out, n + '.webp'); im.save(p, quality=80, method=6, exact=True); print(n, os.path.getsize(p))
