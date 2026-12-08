"""Bake a rigged 3D animation into pixel-art sprites: 8 directions x N frames, transparent background.

    python tools/bake3d.py art/3d/player/player-rig.glb walk art/3d/player/walk8 [--pitch 10]

Serves the repo on a local port, renders with tools/bake3d.js (prototipo/player3d.html, headless chromium),
then writes OUT.png (rows = yaw 0,45..315, columns = frames, 112x144 each) and OUT.gif (2x preview, 12 fps).
Yaw 0 = front, 90 = character facing screen left, 270 = facing screen right.
"""
import argparse, functools, http.server, os, subprocess, tempfile, threading
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H, K = 112, 144, 4
NAMES = ['fronte', '3/4 fronte', 'lato', '3/4 retro', 'retro', '3/4 retro', 'lato', '3/4 fronte']


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('model'); ap.add_argument('anim'); ap.add_argument('out')
    ap.add_argument('--pitch', type=float, default=10); a = ap.parse_args()
    h = functools.partial(http.server.SimpleHTTPRequestHandler, directory=ROOT)
    h.log_message = lambda *x: None
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), h); threading.Thread(target=srv.serve_forever, daemon=True).start()
    model = os.path.relpath(os.path.abspath(a.model), os.path.join(ROOT, 'prototipo'))
    url = f'http://127.0.0.1:{srv.server_port}/prototipo/player3d.html?m={model}'
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(['node', os.path.join(ROOT, 'tools', 'bake3d.js'), url, tmp, str(a.pitch), a.anim], check=True)
        fs = sorted(os.listdir(tmp)); n = len(fs) // 8
        frame = lambda d, f: Image.open(f'{tmp}/d{d:03d}-f{f:02d}.png').convert('RGBA').resize((W, H), Image.NEAREST)
        sheet = Image.new('RGBA', (W * n, H * 8))
        for i in range(8):
            for f in range(n): sheet.paste(frame(i * 45, f), (f * W, i * H))
        sheet.save(a.out + '.png')
        g = []
        for f in range(n):
            o = Image.new('RGB', (W * 2 * 4, (H * 2 + 14) * 2), (40, 40, 44)); dr = ImageDraw.Draw(o)
            for i in range(8):
                x, y = (i % 4) * W * 2, (i // 4) * (H * 2 + 14); im = frame(i * 45, f).resize((W * 2, H * 2), Image.NEAREST)
                o.paste(im, (x, y), im); dr.text((x + 8, y + H * 2), f'{i * 45} {NAMES[i]}', fill=(200, 196, 188))
            g.append(o)
        g[0].save(a.out + '.gif', save_all=True, append_images=g[1:], duration=1000 // 12, loop=0)
    srv.shutdown(); print(a.out, sheet.size, n, 'frames')


if __name__ == '__main__':
    main()
