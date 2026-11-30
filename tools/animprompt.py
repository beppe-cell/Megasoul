#!/usr/bin/env python3
"""Write Gemini prompts for a character animation, one sheet per leg phase, with every limb
named by the SIDE OF THE IMAGE, how far it moves and relative to which limb.

  python tools/animprompt.py collega walk front            # prints 4 sheets
  python tools/animprompt.py player walk back --out art/prompts/player-walk-back.txt

Lessons built in (see art/animazioni.md):
- Gemini copies the pose and ANGLE of the attached reference: attach a reference already in the
  target view (front seed for front, side seed for side). Never a three-quarter seed for front.
- Gemini moves one leg only unless each frame states both legs; "left/right leg" of the
  character is ignored or swapped: name legs and hands by the side of the IMAGE.
- At most 2 poses per 16:9 sheet for wide characters; one sheet = one leg's half step.
- Distances are given in pixels relative to the other foot / the head in the reference, so
  frames differ and the head bob stays small.
- After generating, run tools/sheetcheck.py on the imported frames before building.
Character data: art/chars/<name>.json (identity, props per hand, reference per view).
"""
import argparse
import json

VIEW = {
    "front": dict(
        view=("seen STRAIGHT from the FRONT, exactly like the attached reference: chest and face toward the "
              "viewer, both shoulders equally wide, nose in the middle; he walks straight DOWN the screen toward "
              "the camera, never sideways"),
        A="LEFT", B="RIGHT",  # image side of the character's right / left limbs
        fwd="LOWER in the image and drawn 1-2 pixels bigger (closer to the viewer)",
        back_="HIGHER in the image and partly hidden behind the other leg",
        avoid="a three-quarter or side view; walking to the left or right; one shoulder hidden"),
    "back": dict(
        view=("seen STRAIGHT from BEHIND, exactly like the attached reference: back of the head, no face, both "
              "shoulders equally wide; he walks straight UP the screen away from the camera"),
        A="RIGHT", B="LEFT",
        fwd="HIGHER in the image and partly hidden by the body (farther from the viewer)",
        back_="LOWER in the image, the sole of the shoe visible",
        avoid="a face; a three-quarter or side view; walking to the left or right"),
    "right": dict(
        view="in STRICT SIDE PROFILE facing RIGHT, exactly like the attached reference (nose pointing right)",
        A="NEAR", B="FAR",
        fwd="to the RIGHT of the body (ahead)", back_="to the LEFT of the body (behind)",
        avoid="turning toward the viewer; a front, back or three-quarter view"),
    "left": dict(
        view="in STRICT SIDE PROFILE facing LEFT, exactly like the attached reference (nose pointing left)",
        A="FAR", B="NEAR",
        fwd="to the LEFT of the body (ahead)", back_="to the RIGHT of the body (behind)",
        avoid="turning toward the viewer; a front, back or three-quarter view; a mirror copy of a right-facing pose"),
}


def leg(v, which):
    """'R'/'L' = the character's right/left leg, named the way Gemini can see it."""
    side = v["A"] if which == "R" else v["B"]
    if side in ("NEAR", "FAR"):
        return f"the {side} leg (the one {'nearest to' if side == 'NEAR' else 'farthest from'} the viewer)"
    return f"the leg on the {side} SIDE OF THE IMAGE"


def hand(v, which):
    side = v["A"] if which == "R" else v["B"]
    if side in ("NEAR", "FAR"):
        return f"the {side} hand"
    return f"the hand on the {side} side of the image"


def walk_sheets(c, view):
    v = VIEW[view]
    out = []
    for mover, planted in (("R", "L"), ("L", "R")):
        M, P = leg(v, mover), leg(v, planted)
        out.append((f"walk-{mover.lower()}1", f"{M} steps forward", [
            ("CONTACT", [
                f"MOVING leg = {M}: knee straight, foot {v['fwd']}, about 10 pixels from the other foot, "
                f"heel on the floor, toes up",
                f"{P}: {v['back_']}, about 10 pixels from the moving foot, heel lifted 3 pixels, only the toes "
                f"on the floor",
                "arms swing opposite to the legs: the arm on the side of the MOVING leg is back, the other "
                "arm forward",
                "head at its normal height (as in the reference)"]),
            ("DOWN", [
                f"{M}: SAME place as in frame 1, foot now flat, knee bent, carrying all the weight",
                f"{P}: same place as in frame 1, heel lifted 5 pixels, knee bent more",
                "arms as in frame 1",
                "head 3 pixels LOWER than in frame 1"])]))
        out.append((f"walk-{mover.lower()}2", f"{P} swings through", [
            ("PASSING", [
                f"{M}: straight and vertical under the body, foot flat, carrying all the weight",
                f"MOVING leg = {P}: knee bent, foot lifted 6 pixels off the floor, right beside the ankle of the "
                f"standing leg",
                "both arms hanging close to the body",
                "head at its normal height"]),
            ("UP", [
                f"{M}: straight, heel lifted 3 pixels, standing on the toes",
                f"MOVING leg = {P}: foot still 4 pixels off the floor, now {v['fwd']}, about to land heel first",
                "arms swinging the other way than in frame 1 of the previous sheet",
                "head 2 pixels HIGHER than normal"])]))
    return v, out


def render(c, view, v, name, what, frames, ref):
    props = []
    if c.get("prop_right"):
        props.append(f"{c['prop_right']} is in {hand(v, 'R')}")
    if c.get("prop_left"):
        props.append(f"{c['prop_left']} is in {hand(v, 'L')}")
    style = open("art/prompts/_style.txt", encoding="utf-8").read().strip()
    lines = [f"=== {name} -> art/raw/{c['key']}-{view}-{name}.jpg  (attach {ref}; 16:9) ===",
             style, "",
             f"TASK: Draw a NEW sprite sheet with exactly {len(frames)} frames of the character in the attached "
             f"image WALKING, {v['view']}. In this sheet: {what}. Each frame states BOTH legs; follow them "
             f"exactly. Returning the reference unchanged or similar frames is a failed result.",
             f"REFERENCE (identity, pixel size and angle): {c['identity']}; about {c['height_px']} pixels tall, "
             f"the head exactly as big as in the reference. Do not zoom in or out.",
             "PROPS: " + ("; ".join(props) + ". Never swapped, never dropped." if props else "none.")]
    for i, (phase, items) in enumerate(frames, 1):
        lines.append(f"Frame {i} ({phase}):")
        lines += [f"- {s}" for s in items]
    lines += ["COMPOSITION: the frames in one row, wide empty magenta gaps, nothing touching or cropped, same "
              "ground line, flat solid pure magenta background (#FF00FF).",
              f"AVOID: {v['avoid']}; the props in the other hand; both feet side by side at the same height in a "
              "CONTACT or DOWN frame; both feet on the floor in a PASSING or UP frame; the non-moving leg moving; "
              "two frames alike; a different size; smaller pixels or finer detail than the reference; motion "
              "lines; text; floor; shadow.", ""]
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("char"); ap.add_argument("anim", choices=["walk"]); ap.add_argument("view", choices=list(VIEW))
    ap.add_argument("--out")
    a = ap.parse_args()
    c = json.load(open(f"art/chars/{a.char}.json", encoding="utf-8"))
    c["key"] = a.char
    ref = c["refs"].get(a.view, "(a reference IN THIS VIEW: make one first)")
    v, sheets = walk_sheets(c, a.view)
    text = "\n".join(render(c, a.view, v, n, w, f, ref) for n, w, f in sheets)
    text += ("# Build order of the 8 frames: r1.1 r1.2 r2.1 r2.2 l1.1 l1.2 l2.1 l2.2 "
             "(contact, down, passing, up for each leg). Check with tools/sheetcheck.py.\n")
    if a.out:
        open(a.out, "w", encoding="utf-8").write(text)
    print(text)


if __name__ == "__main__":
    main()
