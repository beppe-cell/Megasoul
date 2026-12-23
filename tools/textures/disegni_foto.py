"""Da immagini quadrate (generate o fotografate) ai disegni delle skin: riquadro che si ripete, luce, parti che brillano.

uso: python disegni_foto.py <uscita> nome=immagine [nome=immagine ...]
Se l'immagine si ripete gia' da sola si tiene intera, o solo un quarto quando il motivo ricomincia a meta', cosi' resta alla risoluzione piena.
Altrimenti si toglie il bordo e si uniscono i lati lungo il taglio meno visibile, non con una dissolvenza, e i motivi restano nitidi.
Nel canale alfa: 0,4 = non brilla, 1 = brilla del tutto (sotto 0,4 il browser perderebbe il colore).
"""
import sys, os
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, uniform_filter

LATO, QUARTO = 768, 512      # lato in uscita: immagine intera, immagine che ricomincia a meta'
# brilla: soglie di luminosita' (sotto niente, sopra tutto); luce: guadagno sul colore; contrasto: attorno alla media
VOCI = {
    'lava': dict(brilla=(.34, .66)), 'fulmine': dict(brilla=(.30, .72)), 'circuito': dict(brilla=(.30, .56), luce=1.3), 'galassia': dict(brilla=(.26, .80), luce=1.2),
    'drago': dict(luce=1.35), 'laguna': dict(luce=1.12), 'noce': dict(luce=.62), 'oro': dict(luce=1.08), 'damasco': dict(contrasto=1.3),
}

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

def ritaglia(I):                     # immagine che non si ripete: via il bordo, ombre larghe portate verso la media, lati uniti
    h, w, _ = I.shape; q = min(w, h); l, x0, y0 = int(q * .925), (w - q) // 2 + int(q * .01), (h - q) // 2 + int(q * .01)
    I = np.asarray(Image.fromarray((I[y0:y0 + l, x0:x0 + l] * 255).astype('uint8')).resize((1200, 1200), Image.LANCZOS)) / 255.; m = 200
    L = I.mean(2); B = gaussian_filter(L, 160, mode='reflect'); I = np.clip(I * (1 + .8 * (L.mean() / np.maximum(B, .05) - 1))[..., None], 0, 1)
    I = unisci(I, m); return unisci(I.transpose(1, 0, 2), m).transpose(1, 0, 2)

def giunta(I):                       # salto fra primo e ultimo bordo rispetto a quello fra colonne vicine
    return max(np.abs(J[:, 0] - J[:, -1]).mean() / max(1e-4, np.abs(np.diff(J, axis=1)).mean()) for J in (I, I.transpose(1, 0, 2)))

def meta(I):                         # somiglianza fra l'immagine e se stessa spostata di mezzo lato, nelle due direzioni
    G = I.mean(2); G = G - G.mean(); return min((G * np.roll(G, G.shape[k] // 2, k)).mean() for k in (0, 1)) / max(1e-9, (G * G).mean())

def quarto(I, b=24):                 # un quarto dell'immagine; i primi punti sfumano nella copia seguente, che e' quasi uguale
    for _ in range(2): n = I.shape[1] // 2; O = I[:, :n].copy(); k = np.linspace(1, 0, b)[None, :, None]; O[:, :b] = I[:, n:n + b] * k + O[:, :b] * (1 - k); I = O.transpose(1, 0, 2)
    return I

def chiudi(I, b=8):                  # toglie il salto residuo fra i lati opposti, spalmandolo su pochi punti
    for _ in range(2): d = (I[:, 0] - I[:, -1])[:, None] * .5; k = np.linspace(1, 0, b)[None, :, None]; I = I.copy(); I[:, :b] -= d * k; I[:, -b:] += d * k[:, ::-1]; I = I.transpose(1, 0, 2)
    return I

def fai(src, nome):
    I = np.asarray(Image.open(src).convert('RGB')) / 255.; q = VOCI.get(nome, {}); lato = LATO
    if giunta(I) > 2.6: I = ritaglia(I); come = 'ritagliata'
    elif meta(I) > .7: I = quarto(I); lato = QUARTO; come = 'un quarto'
    else: I = chiudi(I); come = 'intera'
    I = np.clip(I, 0, 1); a = np.full(I.shape[:2], .4)
    if 'brilla' in q: v = I.max(2) * .6 + I.mean(2) * .4; t = np.clip((v - q['brilla'][0]) / (q['brilla'][1] - q['brilla'][0]), 0, 1); a = .4 + .6 * t * t * (3 - 2 * t)
    if 'contrasto' in q: I = np.clip((I - I.mean()) * q['contrasto'] + I.mean(), 0, 1)
    if 'luce' in q: I = np.clip(I * q['luce'] / (1 + max(0, q['luce'] - 1) * I.max(2, keepdims=True)), 0, 1)   # schiarisce senza bruciare i chiari
    R = np.dstack([I, a]); lato = min(lato, R.shape[0])
    if lato < R.shape[0]: m = R.shape[0] // 8; P = np.pad(R, ((m, m), (m, m), (0, 0)), mode='wrap'); n = round(P.shape[0] * lato / R.shape[0]); o = (n - lato) // 2; R = np.dstack([np.asarray(Image.fromarray((P[..., k] * 255).round().astype('uint8')).resize((n, n), Image.LANCZOS))[o:o + lato, o:o + lato] for k in range(4)])
    else: R = (R * 255).round().astype('uint8')
    return Image.fromarray(R, 'RGBA'), come

if __name__ == '__main__':
    out = sys.argv[1]
    for v in sys.argv[2:]: n, f = v.split('=', 1); im, come = fai(f, n); p = os.path.join(out, n + '.webp'); im.save(p, quality=76, alpha_quality=60, method=6, exact=True); print(n, im.size[0], come, os.path.getsize(p))
