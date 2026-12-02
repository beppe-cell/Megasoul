#!/usr/bin/env python3
"""Fix Gemini's colour drift on a sheet BEFORE cutting (the palette snap turns drifted colours
into wrong ones: orange stripe -> pink skin tones, blue jeans -> purple blotches):
  - orange (the polo's stripe drawn orange) -> the concept's yellow #DDBF5D
  - bluish trousers (blue jeans) -> the charcoal trouser ramp, by brightness
  python tools/precolor.py sheet.jpg --out fixed.png
"""
import argparse

import numpy as np
from PIL import Image

ap = argparse.ArgumentParser()
ap.add_argument("img"); ap.add_argument("--out", required=True)
ap.add_argument("--no-stripe", action="store_true", help="back views: no yellow stripe, leave orange stains alone")
ap.add_argument("--max-lum", type=float, default=110,
                help="only blues darker than this are trousers (62 with a grey-blue shield in the picture)")
a = ap.parse_args()
px = np.array(Image.open(a.img).convert("RGB")).astype(int)
r, g, b = px[..., 0], px[..., 1], px[..., 2]
lum = r * .3 + g * .59 + b * .11
mag = (r > 150) & (b > 150) & (g < 110)
orange = ~mag & (r > 100) & (g > 40) & (g < 120) & (b < 60) & (r - g > 30) & (g - b > 15)
if a.no_stripe:
    orange[:] = False
px[orange] = (221, 191, 93)
blue = ~mag & (b > r + 8) & (lum < a.max_lum) & (b < 140)
for sel, c in ((blue & (lum < 35), (21, 19, 26)), (blue & (lum >= 35) & (lum < 55), (28, 29, 36)),
               (blue & (lum >= 55) & (lum < 75), (32, 34, 43)), (blue & (lum >= 75), (37, 38, 45))):
    px[sel] = c
Image.fromarray(px.astype(np.uint8)).save(a.out)
print(a.out, int(orange.sum()), "orange,", int(blue.sum()), "blue px fixed")
