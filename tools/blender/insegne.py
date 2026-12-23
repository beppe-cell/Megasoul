"""Insegne e manifesti della mappa: un solo foglio 1024x1024 a 256 px per metro (strato 'signs').

CELLE: nome -> (x, y, larghezza, altezza) in metri, y dal basso. Scritte e disegni originali.
"""
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

PX = 256                      # pixel per metro
LATO = 4.0                    # metri coperti dal foglio
F = '/usr/share/fonts'
NERO, STRETTO, GRAZIE = f'{F}/opentype/inter/InterDisplay-Black.otf', f'{F}/truetype/crosextra/Carlito-Bold.ttf', f'{F}/truetype/crosextra/Caladea-Bold.ttf'
CORSIVO = f'{F}/truetype/crosextra/Caladea-BoldItalic.ttf'

# insegne: testo, fondo, lettere, carattere
INSEGNE = [('bar', 'BAR SPORT', '7d1f1a', 'f3e6c8', NERO), ('alimentari', 'ALIMENTARI', '23513a', 'f2e8cf', NERO), ('panificio', 'PANIFICIO', 'd9a441', '4a2412', GRAZIE), ('ferramenta', 'FERRAMENTA', '1f3f63', 'f0ead8', NERO),
           ('pescheria', 'PESCHERIA', '2c6f86', 'f4f0e2', GRAZIE), ('municipio', 'MUNICIPIO', 'd8cdb2', '3b332a', GRAZIE), ('benzina', 'BENZINA', 'a4231a', 'f6efe0', NERO), ('motel', 'MOTEL', '2e6a70', 'f4ead0', NERO),
           ('dep1', 'DEPOSITO 1', '3a3f42', 'e8b63a', STRETTO), ('dep2', 'DEPOSITO 2', '3a3f42', 'e8b63a', STRETTO), ('dep3', 'DEPOSITO 3', '3a3f42', 'e8b63a', STRETTO), ('porto', 'DOGANA PORTO', 'e2ddcf', '1d3f63', STRETTO)]
MANIFESTI = ('sagra', 'circo', 'evacua', 'concerto', 'vendesi')
CARTELLI = ('pericolo', 'divieto', 'militare', 'uscita', 'b1', 'b2')
CELLE = {}
for i, s in enumerate(INSEGNE): CELLE[s[0]] = (2.0 * (i % 2), 4.0 - .375 * (i // 2 + 1), 2.0, .375)
for i, n in enumerate(MANIFESTI): CELLE[n] = (.8 * i, .66, .78, 1.08)
for i, n in enumerate(CARTELLI): CELLE[n] = (.66 * i, .0, .64, .64)


def hexc(h): return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def testo(d, box, t, car, col, riemp=.86, spazio=0):
    """Scrive t centrato nel riquadro, al corpo piu' grande che ci sta."""
    x0, y0, x1, y1 = box
    for s in range(int((y1 - y0) * 1.4), 5, -1):
        f = ImageFont.truetype(car, s); a = d.textbbox((0, 0), t, font=f)
        if a[2] - a[0] <= (x1 - x0) * riemp and a[3] - a[1] <= (y1 - y0) * .92: break
    d.text(((x0 + x1 - a[0] - a[2]) / 2, (y0 + y1 - a[1] - a[3]) / 2), t, font=f, fill=col)


def sagra(d, w, h):
    d.rectangle((0, 0, w, h), fill=(38, 92, 120)); d.ellipse((w * .28, h * .30, w * .72, h * .30 + w * .44), fill=(240, 176, 62))
    for k in range(5):
        y = h * (.56 + k * .045); q = [(0, y + 40)]
        for i in range(21): q.append((w * i / 20, y + 6 * np.sin(i * 1.25 + k)))
        d.polygon(q + [(w, y + 40)], fill=(20 + 8 * k, 66 - 6 * k, 92 - 8 * k))
    d.polygon([(w * .38, h * .55), (w * .62, h * .55), (w * .57, h * .60), (w * .43, h * .60)], fill=(240, 232, 210)); d.polygon([(w * .50, h * .36), (w * .50, h * .535), (w * .62, h * .535)], fill=(240, 232, 210))
    testo(d, (0, h * .04, w, h * .15), 'SAGRA', NERO, (244, 234, 208)); testo(d, (0, h * .155, w, h * .25), 'DEL MARE', NERO, (244, 234, 208))
    testo(d, (0, h * .79, w, h * .88), '12 AGOSTO', NERO, (240, 176, 62)); testo(d, (0, h * .89, w, h * .96), 'al molo vecchio', CORSIVO, (244, 234, 208), .7)


def circo(d, w, h):
    c = (w / 2, h * .52)
    for i in range(24):
        a, b = i / 24 * 6.2832, (i + 1) / 24 * 6.2832
        d.polygon([c, (c[0] + 400 * np.cos(a), c[1] + 400 * np.sin(a)), (c[0] + 400 * np.cos(b), c[1] + 400 * np.sin(b))], fill=(196, 48, 34) if i % 2 else (242, 222, 178))
    d.ellipse((w * .16, h * .30, w * .84, h * .30 + w * .68), fill=(28, 34, 52))
    for i in range(5):
        a = -1.5708 + i * 1.2566; d.polygon([(c[0] + r * np.cos(a + k), h * .30 + w * .34 + r * np.sin(a + k)) for k, r in ((-.32, 62), (0, 165), (.32, 62))], fill=(240, 184, 60))
    d.ellipse((w * .5 - 66, h * .30 + w * .34 - 66, w * .5 + 66, h * .30 + w * .34 + 66), fill=(240, 184, 60))
    d.rectangle((0, h * .04, w, h * .20), fill=(28, 34, 52)); testo(d, (0, h * .05, w, h * .19), 'CIRCO', NERO, (242, 222, 178), .8)
    d.rectangle((0, h * .84, w, h * .96), fill=(28, 34, 52)); testo(d, (0, h * .85, w, h * .95), 'TUTTE LE SERE', STRETTO, (240, 184, 60))


def evacua(d, w, h):
    d.rectangle((0, 0, w, h), fill=(236, 230, 212)); d.rectangle((0, 0, w, h * .21), fill=(178, 32, 24))
    testo(d, (0, h * .03, w, h * .18), 'AVVISO', NERO, (246, 240, 226), .84); testo(d, (0, h * .24, w, h * .36), 'EVACUAZIONE', STRETTO, (30, 28, 26), .92)
    r = np.random.default_rng(3)
    for i in range(9): d.rectangle((w * .1, h * (.40 + i * .032), w * (.9 if i % 4 != 3 else r.uniform(.4, .8)), h * (.40 + i * .032) + 3), fill=(92, 88, 80))
    d.polygon([(w * .2, h * .80), (w * .56, h * .80), (w * .56, h * .755), (w * .82, h * .835), (w * .56, h * .915), (w * .56, h * .87), (w * .2, h * .87)], fill=(178, 32, 24))
    testo(d, (0, h * .925, w, h * .985), 'RADUNO AL PORTO', STRETTO, (30, 28, 26), .8)


def concerto(d, w, h):
    d.rectangle((0, 0, w, h), fill=(226, 178, 66))
    for i, c in enumerate(((58, 32, 60), (150, 48, 58), (222, 106, 52))): d.pieslice((-w * .5 + i * 24, h * .26 + i * 24, w * .9 - i * 24, h * .26 + w * 1.4 - i * 24), 270, 360, fill=c)
    d.rectangle((w * .70, h * .28, w * .74, h * .66), fill=(38, 26, 40)); d.ellipse((w * .52, h * .61, w * .75, h * .73), fill=(38, 26, 40)); d.polygon([(w * .72, h * .28), (w * .94, h * .36), (w * .94, h * .44), (w * .72, h * .36)], fill=(38, 26, 40))
    testo(d, (0, h * .04, w, h * .20), 'MUSICA', NERO, (58, 32, 60)); testo(d, (0, h * .80, w, h * .89), 'IN PIAZZA', NERO, (58, 32, 60)); testo(d, (0, h * .90, w, h * .965), 'sabato ore 21', CORSIVO, (120, 36, 40), .72)


def vendesi(d, w, h):
    d.rectangle((0, 0, w, h), fill=(240, 236, 224)); d.rectangle((w * .06, h * .05, w * .94, h * .33), fill=(214, 70, 34))
    testo(d, (w * .06, h * .07, w * .94, h * .31), 'VENDESI', NERO, (250, 244, 230)); d.polygon([(w * .5, h * .40), (w * .84, h * .55), (w * .16, h * .55)], fill=(44, 50, 58)); d.rectangle((w * .24, h * .55, w * .76, h * .75), fill=(44, 50, 58))
    d.rectangle((w * .43, h * .61, w * .57, h * .75), fill=(240, 236, 224)); testo(d, (0, h * .79, w, h * .88), 'CASA CON VISTA', STRETTO, (44, 50, 58)); testo(d, (0, h * .89, w, h * .96), 'chiedere al bar', CORSIVO, (44, 50, 58), .7)


def cartello(n, d, w, h):
    if n == 'pericolo':
        d.rectangle((0, 0, w, h), fill=(228, 178, 42)); d.polygon([(w * .5, h * .06), (w * .90, h * .72), (w * .10, h * .72)], fill=(26, 26, 26)); d.polygon([(w * .5, h * .15), (w * .825, h * .68), (w * .175, h * .68)], fill=(228, 178, 42))
        testo(d, (w * .3, h * .24, w * .7, h * .67), '!', NERO, (26, 26, 26)); testo(d, (0, h * .77, w, h * .95), 'PERICOLO', NERO, (26, 26, 26))
    elif n == 'divieto':
        d.rectangle((0, 0, w, h), fill=(236, 232, 222)); d.ellipse((w * .16, h * .04, w * .84, h * .72), fill=(182, 30, 26)); d.rectangle((w * .26, h * .32, w * .74, h * .44), fill=(240, 236, 226))
        testo(d, (0, h * .75, w, h * .95), 'DIVIETO DI ACCESSO', STRETTO, (30, 30, 30), .94)
    elif n == 'militare':
        d.rectangle((0, 0, w, h), fill=(74, 84, 56)); d.rectangle((6, 6, w - 7, h - 7), outline=(226, 220, 196), width=4)
        testo(d, (0, h * .12, w, h * .42), 'ZONA', NERO, (226, 220, 196), .74); testo(d, (0, h * .42, w, h * .68), 'MILITARE', STRETTO, (226, 220, 196), .8); testo(d, (0, h * .70, w, h * .88), 'limite invalicabile', CORSIVO, (226, 220, 196), .78)
    elif n == 'uscita':
        d.rectangle((0, 0, w, h), fill=(22, 104, 66)); d.polygon([(w * .16, h * .36), (w * .52, h * .36), (w * .52, h * .20), (w * .84, h * .45), (w * .52, h * .70), (w * .52, h * .54), (w * .16, h * .54)], fill=(240, 240, 230)); testo(d, (0, h * .74, w, h * .94), 'USCITA', NERO, (240, 240, 230), .7)
    else:
        d.rectangle((0, 0, w, h), fill=(222, 216, 196)); d.rectangle((8, 8, w - 9, h - 9), outline=(52, 60, 42), width=6); testo(d, (0, h * .18, w, h * .82), n.upper(), NERO, (52, 60, 42), .7)


def foglio(N=1024):
    """Colore 0..1, riga 0 in alto."""
    im = Image.new('RGB', (1024, 1024), (150, 146, 136)); r = np.random.default_rng(5)
    def posa(n, disegna):
        x, y, w, h = CELLE[n]; W, H = round(w * PX), round(h * PX); c = Image.new('RGB', (W * 3, H * 3)); disegna(ImageDraw.Draw(c), W * 3, H * 3)
        im.paste(c.resize((W, H), Image.LANCZOS), (round(x * PX), round((LATO - y - h) * PX)))
    for n, t, fondo, lett, car in INSEGNE:
        def ins(d, w, h):
            d.rectangle((0, 0, w, h), fill=hexc(fondo)); d.rectangle((w * .012, h * .07, w * .988, h * .93), outline=hexc(lett), width=max(3, h // 34)); testo(d, (w * .04, h * .15, w * .96, h * .85), t, car, hexc(lett), .92)
        posa(n, ins)
    for n in MANIFESTI: posa(n, globals()[n])
    for n in CARTELLI: posa(n, lambda d, w, h: cartello(n, d, w, h))
    a = np.asarray(im, np.float32) / 255
    # sole, polvere e strappi: la carta scolorisce, il bordo si rompe
    from scipy.ndimage import gaussian_filter
    k = sum(gaussian_filter(r.random((1024, 1024)).astype(np.float32), s, mode='wrap') * s * m for s, m in ((2, .8), (9, 1.0), (40, 1.2))); k = (k - k.mean()) / k.std()
    g = a.mean(-1, keepdims=True); a = g + (a - g) * .80; a = a * .84 + .055; a = a * (1 + k[..., None] * .055)
    for n in MANIFESTI:
        x, y, w, h = CELLE[n]; X, Y, W, H = (round(v * PX) for v in (x, LATO - y - h, w, h)); yy, xx = np.mgrid[0:H, 0:W]
        e = np.minimum(np.minimum(xx, W - 1 - xx), np.minimum(yy, H - 1 - yy)); s = a[Y:Y + H, X:X + W]; q = k[Y:Y + H, X:X + W]
        s[(e < 1.5 + 2.2 * np.maximum(q, 0))] = (.80, .77, .70); piega = (np.abs(xx - W // 2) < 1) | (np.abs(yy - H // 2) < 1) | (np.abs(yy - H // 4) < 1) | (np.abs(yy - 3 * H // 4) < 1); s[piega] *= .90
    return np.clip(a, 0, 1)


if __name__ == '__main__':
    import sys
    Image.fromarray((foglio() * 255).astype(np.uint8)).save(sys.argv[1])
