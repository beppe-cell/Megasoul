#!/usr/bin/env python3
"""Write the Gemini prompts for the Collega's animations in the left, front and back views.

Same 11 two-pose sheets as the right view (art/prompts/enemy-collega-anims.txt), with the view,
the props and the legs described by the side of the image. Output: art/prompts/enemy-collega-
views.txt and a JSON list used by the copy page.
"""
import json

STYLE = open("art/prompts/_style.txt", encoding="utf-8").read().strip()

VIEWS = {
    "left": dict(
        label="Sinistra", ref="art/raw/collega-left.jpg",
        view="in STRICT SIDE PROFILE facing LEFT (nose pointing left, one eye visible)",
        hold="the white plastic chair is held by his RIGHT hand, which is now the FAR arm (behind his body); "
             "the crushed coffee cup is in his LEFT hand, the NEAR arm, in front of his belly on the LEFT side of the image. "
             "He never lets go of either and never swaps hands.",
        sit_hand="his RIGHT hand (the far arm, behind his body) hangs beside the chair seat; his LEFT hand (near arm) holds the cup resting on his belly",
        fwd="in front of him (LEFT side of the image)", behind="behind him (RIGHT side of the image, partly hidden by his body)",
        R="RIGHT leg (the far leg)", L="LEFT leg (the near leg, nearest to the viewer)",
        ahead="ahead of his body (to the LEFT in the image)", back="behind his body (to the RIGHT in the image)",
        avoid="turning toward the viewer; a front, back or three-quarter view; the chair in the near hand; a mirror copy of a right-facing pose"),
    "front": dict(
        label="Fronte", ref="art/raw/collega-front-seed.jpg",
        view=("seen STRAIGHT from the FRONT: his chest and face point at the viewer, both shoulders equally "
              "wide, nose in the middle of the face, belly centred, both feet pointing toward the viewer; when he "
              "walks he comes straight DOWN the screen toward the camera, never sideways (slight top-down angle)"),
        hold="the white plastic chair is held by his RIGHT hand, which is on the LEFT side of the image; "
             "the crushed coffee cup is in his LEFT hand, on the RIGHT side of the image. "
             "He never lets go of either and never swaps hands.",
        sit_hand="his RIGHT hand (LEFT side of the image) hangs beside the chair seat; his LEFT hand (RIGHT side of the image) holds the cup resting on his belly",
        fwd="in front of him, toward the viewer (lower in the image, in front of his feet)",
        behind="behind him, away from the viewer (partly hidden behind his body)",
        R="RIGHT leg (on the LEFT side of the image)", L="LEFT leg (on the RIGHT side of the image)",
        ahead="ahead of his body, toward the viewer (lower in the image, the foot drawn a little bigger)",
        back="behind his body, away from the viewer (higher in the image, partly hidden by the other leg)",
        avoid="a side, back or three-quarter view; walking to the left or to the right; the body turned so one shoulder is hidden; the chair on the right side of the image; the cup on the left side of the image"),
    "back": dict(
        label="Spalle", ref="art/raw/collega-back.jpg",
        view="seen FROM BEHIND, walking away from the viewer (slight top-down angle); NO face, we see the back of his head",
        hold="the white plastic chair is held by his RIGHT hand, which is on the RIGHT side of the image; "
             "the crushed coffee cup is in his LEFT hand, on the LEFT side of the image. "
             "He never lets go of either and never swaps hands.",
        sit_hand="his RIGHT hand (RIGHT side of the image) hangs beside the chair seat; his LEFT hand (LEFT side of the image) holds the cup in his lap, hidden by his body",
        fwd="in front of him, away from the viewer (higher in the image, partly hidden by his body)",
        behind="behind him, toward the viewer (lower in the image)",
        R="RIGHT leg (on the RIGHT side of the image)", L="LEFT leg (on the LEFT side of the image)",
        ahead="ahead of his body, away from the viewer (higher in the image, partly hidden by his body)",
        back="behind his body, toward the viewer (lower in the image, the sole of the shoe visible)",
        avoid="a face; a front or side view; the chair on the left side of the image; the cup on the right side of the image"),
}

SHEETS = [
    ("1-sleep", "sleeping seated", "sit",
     "asleep, slumped deep in the chair, chin on his chest, belly up (breathing in), mouth closed.",
     "same seat, belly down and shoulders sagging (breathing out), head dropped a little lower, mouth hanging open."),
    ("2-standup-a", "getting up from the chair (part 1)", "sit",
     "waking with a start: still seated, head jerked up, eyes half open, shoulders raised.",
     "leaning far forward to stand: hips lifting off the seat, the cup forearm on his left knee, the right hand pushing on the chair seat."),
    ("3-standup-b", "getting up from the chair (part 2)", "rise",
     "half standing, deep crouch, knees bent, back round, the chair still upright {behind}.",
     "standing in the hunched pose of the reference, the chair tilted on two legs {behind}."),
    ("4-walk-a", "shuffling walk, dragging the chair (part 1 of 4: the {R} steps)", "drag",
     "CONTACT. {R}: straight, reaching {ahead}, heel touching the floor, toes up. {L}: {back}, knee slightly bent, heel lifted, only the toes on the floor, pushing off. Cup arm (left): swung forward, cup in front of his belly. Chair arm (right): pulled back, chair dragging behind. Body leaning forward, head at normal height.",
     "DOWN. {R}: foot now flat on the floor, knee bent, carrying all his weight. {L}: still {back}, heel up, toes on the floor, knee bent more. Cup arm: still forward. Chair arm: still back. Body at its LOWEST: head 3 pixels lower than in frame 1, shoulders sagging."),
    ("5-walk-b", "shuffling walk, dragging the chair (part 2 of 4: the {L} swings through)", "drag",
     "PASSING. {R}: straight and vertical under his body, foot flat, carrying his weight. {L}: lifted off the floor, knee bent, the foot swinging forward just above the floor, right beside the {R}. Both arms hanging close to his sides: cup at belly level, chair arm straight down. Body rising, head back at normal height.",
     "UP. {R}: straight, the heel lifting, standing on its toes. {L}: swung {ahead}, knee bent, foot in the air just about to land heel first. Cup arm: moving back toward his hip. Chair arm: moving forward a little. Body at its HIGHEST: head 2 pixels higher than in frame 1."),
    ("6-walk-c", "shuffling walk, dragging the chair (part 3 of 4: the {L} steps)", "drag",
     "CONTACT. {L}: straight, reaching {ahead}, heel touching the floor, toes up. {R}: {back}, knee slightly bent, heel lifted, only the toes on the floor, pushing off. Cup arm (left): pulled back beside his hip. Chair arm (right): swung forward a little, the chair still dragging behind. Body leaning forward, head at normal height.",
     "DOWN. {L}: foot now flat on the floor, knee bent, carrying all his weight. {R}: still {back}, heel up, toes on the floor, knee bent more. Cup arm: still back at his hip. Chair arm: still forward. Body at its LOWEST: head 3 pixels lower than in frame 1."),
    ("7-walk-d", "shuffling walk, dragging the chair (part 4 of 4: the {R} swings through)", "drag",
     "PASSING. {L}: straight and vertical under his body, foot flat, carrying his weight. {R}: lifted off the floor, knee bent, the foot swinging forward just above the floor, right beside the {L}. Both arms hanging close to his sides. Body rising, head back at normal height.",
     "UP. {L}: straight, the heel lifting, standing on its toes. {R}: swung {ahead}, knee bent, foot in the air just about to land heel first. Cup arm: moving forward again. Chair arm: moving back. Body at its HIGHEST: head 2 pixels higher than in frame 1."),
    ("8-attack-a", "attack with the chair (part 1)", "hold",
     "wind-up: crouched, the chair swung low and far back {behind}, the cup arm forward for balance, eyes wide open for the first time.",
     "raised: the chair lifted high over his head with the right arm, body arched backward, belly forward, mouth open."),
    ("9-attack-b", "attack with the chair (part 2)", "hold",
     "IMPACT (not a wind-up, not a raised chair): the chair smashed down onto the floor {fwd}, upside down, legs splayed up; body folded forward over it, right arm fully extended down, weight on the front leg.",
     "recovery: bent over, out of breath, still gripping the chair upside down on the floor {fwd}, head hanging, open and vulnerable."),
    ("10-hit", "getting hit", "hold",
     "recoil: struck from the front, head thrown back, eyes squeezed shut, body bent backward, the chair swinging up {behind}.",
     "stagger: a small step back, shoulders hunched, the cup held close to his chest."),
    ("11-death", "death: one last break", "hold",
     "knees giving way, staggering back, the chair sliding under him, eyes rolling up.",
     "he collapses SITTING on the plastic chair one last time, slumped, head fallen forward on his chest, arms hanging, the cup tipped over in his hand, lifeless."),
]

WALK_AVOID = ("\nWALK RULES: the arms always swing opposite to the legs; one leg moves at a time while the "
              "other carries the weight; the chair never lifts off the floor. AVOID in this sheet: both feet "
              "in the same position; both legs bent the same way; the swinging leg drawn as the standing one; "
              "a frame identical to the other frame or to the reference.")

TEMPLATE = """TASK: Draw a NEW sprite sheet: exactly 2 frames of the "{action}" animation of the enemy in the
attached image, {view}. The 2 frames are in order and clearly different poses. Returning the
reference unchanged or two similar frames is a failed result.
REFERENCE (identity, style and scale only): the attached enemy: same face, balding grey hair,
brown cardigan, pink-grey shirt, dark trousers, slippers; same pixel size and outline thickness,
about 120 pixels tall when standing; the head is exactly as big as in the reference in every
pose, also seated or bent over. Do not zoom in or out.
PROPS: {props}
POSES, left to right:
Frame 1: {f1}
Frame 2: {f2}
COMPOSITION: 2 characters in one row, a wide empty magenta gap between them, nothing touching or
cropped, both on the same ground line. Flat solid pure magenta background (#FF00FF).
AVOID: copies of the reference; two similar frames; the chair or the cup changing hand or
disappearing; a second chair; {avoid}; a different size; smaller pixels or finer detail than
the reference; motion lines, dust, impact effects, liquid splashes; floor, shadow; text.{extra}"""


def props(v, kind):
    if kind == "sit":
        return "he SITS on the white plastic chair (under him); " + v["sit_hand"] + "."
    if kind == "rise":
        return ("the chair is now " + v["behind"] + ", its backrest gripped by his RIGHT hand; "
                "the coffee cup stays in his LEFT hand in front of his belly.")
    if kind == "drag":
        return v["hold"] + " The chair is dragged " + v["behind"] + ", tilted on two legs scraping the floor."
    return v["hold"]


def build():
    out, items = [], []
    for key, v in VIEWS.items():
        for name, action, kind, f1, f2 in SHEETS:
            sub = dict(R=v["R"], L=v["L"], behind=v["behind"], fwd=v["fwd"], ahead=v.get("ahead", ""), back=v.get("back", ""))
            text = TEMPLATE.format(action=action.format(**sub), view=v["view"], props=props(v, kind),
                                   f1=f1.format(**sub), f2=f2.format(**sub), avoid=v["avoid"],
                                   extra=WALK_AVOID if kind == "drag" else "")
            fname = f"art/raw/collega-{key}-{name}.jpg"
            items.append(dict(view=key, label=v["label"], sheet=name, action=action, ref=v["ref"],
                              save=fname, prompt=STYLE + "\n\n" + text))
            out += [f"=== {key} {name} -> {fname}  (allegare {v['ref']}, 16:9) ===", STYLE, "", text, ""]
    head = ("# Collega: animazioni nelle viste sinistra, fronte, spalle. Generato da tools/collega_view_prompts.py.\n"
            "# Ogni foglio: chat Gemini nuova, 16:9, blocco _style.txt prima, allegare la vista indicata.\n\n")
    open("art/prompts/enemy-collega-views.txt", "w", encoding="utf-8").write(head + "\n".join(out))
    return items


if __name__ == "__main__":
    items = build()
    json.dump(items, open("art/prompts/enemy-collega-views.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(len(items), "prompts")
