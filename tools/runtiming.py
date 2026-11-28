#!/usr/bin/env python3
"""Assemble the run strips and write their timing and root motion to animations.json.

Exhausted jog: one step in 420 ms (about 143 steps per minute). In the side frames the planted
foot moves back about 40 px over one step, so the body advances 10, 12, 10, 8 px across contact,
down, push and flight. Front and back use the same timing.
"""
import json
from PIL import Image, ImageDraw

FR = "art/sprites/player/frames/run-{}-{}.png"
DUR = [110, 120, 100, 90] * 2
ROOT = [10, 12, 10, 8] * 2
PX_PER_UNIT = 77
W, H = 96, 128


def strip(d, mirror=False):
    s = Image.new("RGBA", (W * 8, H), (0, 0, 0, 0))
    for i in range(8):
        f = Image.open(FR.format(d, i + 1)).convert("RGBA")
        s.paste(f.transpose(Image.FLIP_LEFT_RIGHT) if mirror else f, (W * i, 0))
    return s


def main():
    strip("right").save("art/sprites/player/run-right.png")
    strip("right", True).save("art/sprites/player/run-left.png")
    strip("front").save("art/sprites/player/run-front.png")
    strip("back").save("art/sprites/player/run-back.png")
    path = "art/sprites/player/animations.json"
    data = json.load(open(path, encoding="utf-8"))
    step_px = sum(ROOT[:4])
    data["run"] = {"step_ms": sum(DUR[:4]), "cycle_ms": sum(DUR), "stride_px": step_px,
                   "avg_speed_units_per_s": round(step_px / (sum(DUR[:4]) / 1000) / PX_PER_UNIT, 3)}
    for d in ("right", "left", "front", "back"):
        data["animations"][f"run_{d}"] = {
            "strip": f"art/sprites/player/run-{d}.png", "frame_size": [W, H], "frames": 8, "loop": True,
            "duration_ms": DUR, "root_motion_px": ROOT,
            "godot": {"speed_fps": 10, "frame_duration": [t / 100 for t in DUR]},
        }
    json.dump(data, open(path, "w", encoding="utf-8"), indent=2)
    print(data["run"])
    for d in ("right", "front", "back"):
        g = []
        for i in range(8):
            b = Image.new("RGBA", (W, H), (46, 48, 56, 255)); b.alpha_composite(Image.open(FR.format(d, i + 1)))
            g.append(b.convert("RGB").resize((W * 4, H * 4), Image.NEAREST))
        g[0].save(f"art/preview-run-{d}.gif", save_all=True, append_images=g[1:], duration=DUR, loop=0)
    SW, SH, Z, x = 480, 136, 2, 0.0
    frames = []
    for cyc in range(4):
        for i in range(8):
            sc = Image.new("RGBA", (SW, SH), (30, 32, 38, 255)); dr = ImageDraw.Draw(sc)
            dr.rectangle([0, 128, SW, SH], fill=(52, 54, 60, 255))
            for tx in range(0, SW, 16):
                dr.line([(tx, 128), (tx, SH)], fill=(70, 72, 80, 255))
            sc.alpha_composite(Image.open(FR.format("right", i + 1)), (int(x), 0))
            frames.append(sc.convert("RGB").resize((SW * Z, SH * Z), Image.NEAREST))
            x += ROOT[i]
            if x > SW - W:
                x -= SW - W
    frames[0].save("art/preview-run-right-floor.gif", save_all=True, append_images=frames[1:],
                   duration=DUR * 4, loop=0)


if __name__ == "__main__":
    main()
