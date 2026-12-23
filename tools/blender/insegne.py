"""Insegne e manifesti della mappa: due fogli 1024x1024 a 256 px per metro (strati 'signs' e 'signs2').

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

# secondo foglio: botteghe di contrada, cartelli di direzione, tabellone del cantiere, murale
INSEGNE2 = [('officina', 'AUTOFFICINA', '24435c', 'f2ead6', NERO), ('frantoio', 'FRANTOIO', '5a5f2c', 'f3ead0', GRAZIE), ('segheria', 'SEGHERIA', '6b3f22', 'f1dfba', NERO), ('vivaio', 'VIVAIO', '2f6a45', 'f4efda', GRAZIE),
            ('tabacchi', 'TABACCHI', '1d2f4a', 'f0ece0', NERO), ('trattoria', 'TRATTORIA', '8a2b22', 'f5e7c8', GRAZIE), ('gelati', 'GELATI', 'f0e6d2', 'c2483a', NERO), ('barbiere', 'BARBIERE', 'e6dfcf', '22485e', GRAZIE)]
VOCI = ('borgo', 'porto', 'fabbrica', 'fattoria', 'motel', 'villa', 'mulino', 'faro', 'trulli', 'cantiere', 'segheria', 'masseria')
CELLE2 = {}
for i, s in enumerate(INSEGNE2): CELLE2[s[0]] = (2.0 * (i % 2), 4.0 - .375 * (i // 2 + 1), 2.0, .375)
for i, n in enumerate(VOCI): CELLE2['v_' + n] = (1.33 * (i % 3), .28 * (i // 3), 1.30, .26)
CELLE2.update(murale=(.0, 1.13, 1.88, 1.36), cantiere=(1.90, 1.13, 1.34, 1.36), mercato=(3.26, 1.13, .73, 1.08))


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


def mercato(d, w, h):
    d.rectangle((0, 0, w, h), fill=(242, 232, 206)); d.rectangle((0, 0, w, h * .20), fill=(34, 92, 72)); testo(d, (0, h * .03, w, h * .17), 'MERCATO', NERO, (242, 232, 206), .88)
    for i, (x, y, r, c) in enumerate(((.30, .46, .15, (206, 70, 40)), (.58, .43, .17, (226, 150, 46)), (.44, .62, .16, (134, 150, 58)), (.72, .62, .13, (150, 48, 70)))):
        d.ellipse((w * (x - r), h * y - w * r, w * (x + r), h * y + w * r), fill=c); d.pieslice((w * (x - r), h * y - w * r, w * (x + r), h * y + w * r), 300, 60, fill=tuple(int(v * .84) for v in c)); d.polygon([(w * x, h * y - w * r), (w * (x + .07), h * y - w * (r + .08)), (w * (x + .02), h * y - w * (r - .02))], fill=(52, 92, 48))
    d.polygon([(w * .10, h * .70), (w * .90, h * .70), (w * .82, h * .80), (w * .18, h * .80)], fill=(122, 78, 44))
    testo(d, (0, h * .82, w, h * .90), 'OGNI GIOVEDÌ', NERO, (34, 92, 72), .84); testo(d, (0, h * .91, w, h * .975), 'in piazza, dalle 7', CORSIVO, (90, 70, 52), .72)


def cantiere(d, w, h):
    d.rectangle((0, 0, w, h), fill=(238, 234, 222)); d.rectangle((w * .03, h * .03, w * .97, h * .97), outline=(30, 34, 38), width=8); d.rectangle((w * .03, h * .03, w * .97, h * .24), fill=(226, 158, 32))
    testo(d, (w * .05, h * .05, w * .95, h * .22), 'LAVORI IN CORSO', NERO, (28, 28, 28), .94)
    # la palazzina come sara'
    for x0, y0, x1, y1, c in ((.10, .46, .46, .70, (196, 108, 70)), (.20, .34, .40, .46, (214, 136, 92))): d.rectangle((w * x0, h * y0, w * x1, h * y1), fill=c)
    for i in range(4):
        for j in range(2): d.rectangle((w * (.13 + i * .085), h * (.49 + j * .10), w * (.175 + i * .085), h * (.55 + j * .10)), fill=(52, 70, 84))
    d.rectangle((w * .06, h * .70, w * .50, h * .715), fill=(90, 120, 70))
    r = np.random.default_rng(8)
    for i, t in enumerate(('RESIDENZA', 'LE TERRAZZE')): testo(d, (w * .52, h * (.29 + i * .10), w * .95, h * (.38 + i * .10)), t, STRETTO, (30, 34, 38), .96)
    for i in range(6): d.rectangle((w * .54, h * (.53 + i * .035), w * (.54 + r.uniform(.22, .40)), h * (.53 + i * .035) + 6), fill=(120, 116, 106))
    d.rectangle((w * .03, h * .77, w * .97, h * .97), fill=(178, 34, 26)); testo(d, (w * .05, h * .79, w * .95, h * .95), 'VIETATO ENTRARE', NERO, (244, 238, 224), .92)


def murale(d, w, h):
    """Un airone fra le canne davanti al sole basso, a campiture piatte."""
    F_ = lambda *p: [(w * x, h * y) for x, y in p]
    d.rectangle((0, 0, w, h), fill=(38, 96, 110))
    for i, c in enumerate(((52, 118, 126), (92, 146, 138), (196, 170, 118), (222, 142, 74))): d.rectangle((0, h * (.18 + i * .13), w, h), fill=c)
    d.ellipse((w * .50, h * .16, w * .50 + h * .56, h * .72), fill=(240, 196, 104)); d.ellipse((w * .54, h * .215, w * .54 + h * .45, h * .665), fill=(246, 216, 146))
    d.polygon(F_((0, .62), (.18, .46), (.34, .60), (.52, .50), (.72, .64), (.88, .52), (1, .60), (1, .76), (0, .76)), fill=(70, 84, 92))
    d.rectangle((0, h * .74, w, h), fill=(28, 70, 84))
    for i in range(7): y = .78 + i * .032; d.polygon(F_((.46 - i * .02, y), (.92 + i * .01, y + .006), (.90, y + .016), (.50 - i * .01, y + .014)), fill=(214, 150, 84) if i % 2 else (150, 128, 98))
    b_ = (244, 238, 224); o = (28, 44, 58)
    d.polygon(F_((.16, .60), (.26, .50), (.40, .48), (.47, .55), (.40, .63), (.26, .68), (.10, .74)), fill=b_); d.polygon(F_((.10, .74), (.22, .58), (.36, .57), (.42, .62), (.28, .69)), fill=(120, 146, 158)); d.polygon(F_((.08, .77), (.20, .66), (.30, .66), (.18, .73)), fill=o)
    d.line(F_((.43, .54), (.485, .46), (.455, .37), (.475, .29), (.515, .265)), fill=b_, width=int(w * .028), joint='curve'); d.ellipse((w * .492, h * .232, w * .545, h * .300), fill=b_); d.polygon(F_((.535, .245), (.66, .275), (.535, .285)), fill=(232, 140, 48)); d.polygon(F_((.50, .245), (.42, .215), (.455, .25), (.52, .262)), fill=o)
    for x0, x1, x2 in ((.31, .325, .30), (.35, .372, .352)): d.line(F_((x0, .65), (x1, .78), (x2, .93)), fill=(232, 140, 48), width=int(w * .008), joint='curve')
    r = np.random.default_rng(4)
    for x in list(np.linspace(.0, .24, 9)) + list(np.linspace(.74, 1.0, 11)):
        t = r.uniform(.22, .52); q = r.uniform(-.05, .05); d.polygon(F_((x - .008, 1), (x + q, t), (x + .010, 1)), fill=(46, 104, 78) if r.random() < .6 else (112, 138, 70))
        if r.random() < .5: d.ellipse((w * (x + q) - w * .008, h * t - h * .02, w * (x + q) + w * .008, h * t + h * .07), fill=(112, 66, 40))


def foglio(quale=1):
    """Colore 0..1, riga 0 in alto."""
    im = Image.new('RGB', (1024, 1024), (150, 146, 136)); r = np.random.default_rng(5 if quale == 1 else 6); celle, carta = (CELLE, MANIFESTI) if quale == 1 else (CELLE2, ('mercato',))
    def posa(n, disegna):
        x, y, w, h = celle[n]; W, H = round(w * PX), round(h * PX); c = Image.new('RGB', (W * 3, H * 3)); disegna(ImageDraw.Draw(c), W * 3, H * 3)
        im.paste(c.resize((W, H), Image.LANCZOS), (round(x * PX), round((LATO - y - h) * PX)))
    for n, t, fondo, lett, car in INSEGNE if quale == 1 else INSEGNE2:
        def ins(d, w, h):
            d.rectangle((0, 0, w, h), fill=hexc(fondo)); d.rectangle((w * .012, h * .07, w * .988, h * .93), outline=hexc(lett), width=max(3, h // 34)); testo(d, (w * .04, h * .15, w * .96, h * .85), t, car, hexc(lett), .92)
        posa(n, ins)
    if quale == 1:
        for n in MANIFESTI: posa(n, globals()[n])
        for n in CARTELLI: posa(n, lambda d, w, h: cartello(n, d, w, h))
    else:
        for n in ('murale', 'cantiere', 'mercato'): posa(n, globals()[n])
        for n in VOCI:
            def voce(d, w, h): d.rectangle((0, 0, w, h), fill=(238, 236, 226)); d.rectangle((w * .018, h * .09, w * .982, h * .91), outline=(28, 34, 44), width=5); testo(d, (w * .05, h * .14, w * .95, h * .86), n.upper(), NERO, (28, 34, 44), .86)
            posa('v_' + n, voce)
    a = np.asarray(im, np.float32) / 255
    # sole, polvere e strappi: la carta scolorisce, il bordo si rompe
    from scipy.ndimage import gaussian_filter
    k = sum(gaussian_filter(r.random((1024, 1024)).astype(np.float32), s, mode='wrap') * s * m for s, m in ((2, .8), (9, 1.0), (40, 1.2))); k = (k - k.mean()) / k.std()
    g = a.mean(-1, keepdims=True); a = g + (a - g) * .80; a = a * .84 + .055; a = a * (1 + k[..., None] * .055)
    if quale == 2:      # la vernice del murale si scrosta e lascia vedere l'intonaco
        x, y, w, h = (round(v * PX) for v in (0, LATO - 1.13 - 1.36, 1.88, 1.36)); q = k[y:y + h, x:x + w]; a[y:y + h, x:x + w][q > 1.75] = (.70, .64, .55)
    for n in carta:
        x, y, w, h = celle[n]; X, Y, W, H = (round(v * PX) for v in (x, LATO - y - h, w, h)); yy, xx = np.mgrid[0:H, 0:W]
        e = np.minimum(np.minimum(xx, W - 1 - xx), np.minimum(yy, H - 1 - yy)); s = a[Y:Y + H, X:X + W]; q = k[Y:Y + H, X:X + W]
        s[(e < 1.5 + 2.2 * np.maximum(q, 0))] = (.80, .77, .70); piega = (np.abs(xx - W // 2) < 1) | (np.abs(yy - H // 2) < 1) | (np.abs(yy - H // 4) < 1) | (np.abs(yy - 3 * H // 4) < 1); s[piega] *= .90
    return np.clip(a, 0, 1)


if __name__ == '__main__':
    import sys
    Image.fromarray((foglio(int(sys.argv[2]) if len(sys.argv) > 2 else 1) * 255).astype(np.uint8)).save(sys.argv[1])
