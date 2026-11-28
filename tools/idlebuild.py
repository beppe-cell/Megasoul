#!/usr/bin/env python3
"""Lock the legs of idle frames to frame 1 and assemble the idle loop with its timing.

Gemini redraws the legs a little differently in every idle frame, so a standing character would
shuffle. Below the shirt hem every frame gets the legs of frame 1; the hands and the box cutter
of each frame are kept on top (they move with the breath).

Loop: 1 exhale, 2 inhale, 3 full breath, 2 exhaling, 1 exhale, 4 nod. 2.4 s per breath.
"""
import json
import numpy as np
from PIL import Image
from armswap import arm_mask, fill_from_neighbours
from legmirror import waist_row

FR = "art/sprites/player/frames/idle-{}-{}.png"
ORDER = [1, 2, 3, 2, 1, 4]
DUR = [400, 300, 500, 300, 350, 550]
FULL = (0, 0, 64, 128)


def lock_legs(d):
    f = {i: np.array(Image.open(FR.format(d, i)).convert("RGBA")) for i in range(1, 5)}
    cut1 = waist_row(f[1])
    legs1 = fill_from_neighbours(f[1], arm_mask(f[1], cut1, FULL))
    for i in (2, 3, 4):
        cut = max(cut1, waist_row(f[i]))
        out = f[i].copy()
        arms = arm_mask(f[i], cut, FULL)
        out[cut:] = legs1[cut:]
        out[arms] = f[i][arms]
        Image.fromarray(out, "RGBA").save(FR.format(d, i))
    return cut1


def main():
    anims = {}
    for d in ("front", "right", "back"):
        cut = lock_legs(d)
        frames = [Image.open(FR.format(d, i)).convert("RGBA") for i in ORDER]
        strip = Image.new("RGBA", (64 * len(frames), 128), (0, 0, 0, 0))
        for k, fr in enumerate(frames):
            strip.paste(fr, (64 * k, 0))
        strip.save(f"art/sprites/player/idle-{d}.png")
        if d == "right":
            left = Image.new("RGBA", strip.size, (0, 0, 0, 0))
            for k, fr in enumerate(frames):
                left.paste(fr.transpose(Image.FLIP_LEFT_RIGHT), (64 * k, 0))
            left.save("art/sprites/player/idle-left.png")
        gif = []
        for fr in frames:
            b = Image.new("RGBA", (64, 128), (46, 48, 56, 255)); b.alpha_composite(fr)
            gif.append(b.convert("RGB").resize((256, 512), Image.NEAREST))
        gif[0].save(f"art/preview-idle-{d}.gif", save_all=True, append_images=gif[1:], duration=DUR, loop=0)
        print(d, "legs locked below row", cut)
    path = "art/sprites/player/animations.json"
    data = json.load(open(path, encoding="utf-8"))
    for d in ("front", "right", "left", "back"):
        data["animations"][f"idle_{d}"] = {
            "strip": f"art/sprites/player/idle-{d}.png", "frame_size": [64, 128],
            "frames": len(ORDER), "loop": True, "duration_ms": DUR, "root_motion_px": [0] * len(ORDER),
            "source_frames": ORDER,
            "godot": {"speed_fps": 10, "frame_duration": [t / 100 for t in DUR]},
        }
    json.dump(data, open(path, "w", encoding="utf-8"), indent=2)


if __name__ == "__main__":
    main()
