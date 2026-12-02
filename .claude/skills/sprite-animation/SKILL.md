---
name: sprite-animation
description: >
  MEGASOUL sprite animation pipeline: write Gemini (Nano Banana) prompts for pose sheets, import
  the sheets at the seed's pixel size, check them, and build smooth game-ready loops with
  tools/animkit.py recipes (mirrored legs, swapped arms, prop in the right hand, in-betweens,
  timing, strips, previews, QA). Use for any new animation of the player, enemies or bosses
  (walk, run, idle, attack, roll, hit, death) or when an animation looks jerky, the arms do not
  alternate, the legs move in the wrong order or the weapon jumps hands.
---

# Sprite animation (MEGASOUL)

Turns Gemini pose sheets into smooth loops. The user generates the images in the Gemini app;
Claude writes the prompts, converts, checks and builds. Read `art/animazioni.md` for the history
of what went wrong and why each rule below exists.

## Rules every animation must respect

1. **Quality of the seed**: never downscale; frames stay on the sheet's own pixel grid
   (`--grid auto`) and on the character's palette (`art/palette/<character>.hex`).
2. **Prop hand**: the weapon is always in the RIGHT hand, the left hand always empty.
   Right hand = image left from the front, image right from behind, near hand in side view
   (facing right). Facing LEFT the near hand is the left one, so it is empty and the weapon is
   hidden behind the body. Automatic detection is NOT reliable (the cutter shares the shirt's
   reds). Remove the prop with hand-placed capsules (`tools/propmask.py`): for recipe-built
   animations put them on the few Gemini SOURCE frames (`remove_prop_from_sources`, skip
   `add_prop`, `flip_output: true`; see `art/anims/run_left.json`); for strips without a recipe
   put them per frame in `art/anims/propmasks.json` and run `tools/unarm.py`. Find the cutter
   on a grid zoom of the right-facing frame; mark capsules that stick out of the body with
   `"out"`; never let a capsule cover the shirt.
3. **Arms oppose legs**: right foot forward = right arm back. Check every key.
4. **Order of a step**: contact (front foot touches) -> down (weight) -> passing / kick ->
   flight or up -> contact of the other foot. Each step is driven by ONE leg; if the raised
   foot changes side in every frame, the sheet is not one step: regroup frames by leg.
5. **In-betweens: arms lead, legs follow** (in-between = arms of the next key on the legs of the
   current one). The other way round, the legs look faster than the arms.
6. **No head jumps**: consecutive frames within 5 px of head height (`inspect` warns).
7. **Equal frame durations** for loops; cycle 0.84 s for the run, 1.04 s for the walk.

## Workflow

1. **Prompt** (`art/prompts/anim-sheet.txt`): one image = 4 poses of ONE step of ONE leg,
   16:9, flat magenta. Fill the placeholders; always paste the full prompt with its AVOID
   (negative) block. Tell the user: new Gemini chat for each sheet, attach the reference at its
   original scale (never an enlarged crop), download PNG if possible.
   Gemini limits: at most 4 characters per 16:9 image at the seed's pixel size; it copies an
   attached image instead of changing it (asking for "the same frames with arms swapped" returns
   copies), so build the second step yourself instead of asking for it.
2. **Import**:
   `python tools/animkit.py import art/raw/<sheet>.jpg --out art/sprites/<char>/frames/src --prefix <anim>-<dir>- --size 96x128`
   Add `--flip` when the sheet has the weapon in the wrong hand (mirrors the sheet and fixes
   the frame order). Read the printed report: pixel-size drift, head jumps, raised foot pattern.
3. **Look** at the frames on green: `python tools/animkit.py sheet <frames...> --out /tmp/x.png`,
   then open the image. Note which keys lack the weapon, which arm never extends, the step order.
4. **Recipe** in `art/anims/<anim>_<dir>.json` (copy the closest existing one:
   `run_right.json` side view, `run_front.json` front, `run_back.json` back with arm swap and
   regrouped legs). Typical recipe:
   - keys 1-4 = Gemini's step (reordered if needed);
   - second step = `mirror_legs` (front/back) or the same leg poses (side), with the upper body
     of the opposite arm phase (`{"upper": X, "lower": Y}`);
   - `add_prop` where the weapon is missing (`down` front/back, `fist` side with the fist box);
   - `swap_arms` when one arm never extends (back view), after `clear`ing the weapon box.
5. **Build**: `python tools/animkit.py build art/anims/<recipe>.json`. It writes frames, strip
   (and mirrored strip), preview GIF, the `animations.json` entry and runs the asset QA. Fix
   every warning (head jumps: raise `waist_slack` up to ~7; leg pattern: regroup keys).
6. **Check by eye** on green (`sheet`), send the preview GIF to the user, commit.
   `build` ends with `tools/spriteclean.py` (specks, pin-holes, 1-2 px slits, waist gaps between
   shirt and trousers, outline spurs, dark contour on every edge). For strips made outside a
   recipe run `python tools/spriteclean.py` (all strips in animations.json, their frames and
   previews).

## Tools

- `tools/animkit.py` — import / inspect / build / sheet (entry point).
- `tools/pixelize.py` — conversion details (grid, palette, seam split, baseline, alignment).
- `tools/legmirror.py`, `tools/runside.py`, `tools/runfb.py`, `tools/armswap.py` — library
  functions animkit uses (compose, strip_hand, swap, add_knife).
- `tools/spriteclean.py` — final clean-up pass (also run by `build` and `unarm.py`).
- `tools/unarm.py` — left-facing side strips: mirror + remove the prop from the near hand.
- `tools/walktiming.py` — root motion measured from the planted foot (walk).
- Prompts: `art/prompts/anim-sheet.txt`, `_style.txt`, `player-turnaround.txt`.

## Runs (lesson)

- Use `"inbetweens": "none"` for runs: arms-only in-betweens make the legs hold two frames and
  then jump. Build every frame as a key (compose `upper`/`lower`, `mirror_legs`) instead.
- Down frames: `{"op": "soften_dip", "ref": "s1"}` keeps the head drop at most 4 px. Side views
  stretch a thigh row (default `row_offset` 5); front/back use `"row_offset": 22` (shins).
- Side composites: `"cut_below_waist": 10` keeps the seam under the hips so the seat is never
  trimmed; `"waist_slack": 7`.
- Capsule kinds in `remove_prop_from_sources`: plain (prop colours, refilled from cloth),
  `"out"` (everything but the hand outside the body), `"erase"` (cleared last, after refill).

## One-shot animations (wake-up, death, hit)

- Recipe keys: `"loop": false`, `"durations_ms": [...]` (one per frame) instead of `cycle_ms`.
- Wide poses (lying, airborne): canvas 192×128, import with `--size 192x128 --align feet`.
  Check each sheet's drawn pixel size: if a pose comes out shorter than 115 px, import that
  sheet with `--grid <source px per game px>` (e.g. 5) instead of `auto`.
- Ops: `{"op": "shift", "dx": .., "dy": ..}` keeps the toes / knees planted between frames;
  `{"op": "remove_badge"}` hides the name badge in side views. End on a pose centred like idle.
- In-betweens for non-cyclic moves: `{"op": "rotate", "angle": deg_clockwise, "pivot": [x, y],
  "region": [x0, y0, x1, y1], "keep_legs": [x0, y0, x1, y1]}` on the next key, turned back toward the previous one about the
  planted point (foot, hip, knee). Keep planted hands/feet out of the region so they stay put.
  Prefer `keep_legs` (planted trousers/shoes stay, everything else turns whole) to a plain
  `region` box: a box cuts hips and hanging arms.
- Automatic in-betweens for one-shots: recipe keys `"auto_tweens": true, "tween_ms": 60-90`.
  One frame is inserted where the head jumps > 8 px or the torso turns > 8 degrees (upper body
  turned and lowered halfway about the hip, legs fixed). Check the result by eye: big pose
  changes (arm swings) still need a Gemini pose.
- Every view of an animation keeps the same timing: same cycle length and the same beats
  (contact, impact, recovery) at the same times, even with a different number of frames.
  Check with `python tools/animtiming.py <animations.json ...>` after building.
- Same scale in every animation and view: compare head size, not height (`python
  tools/headsize.py frames...`). Re-import a sheet with `--grid <native px * measured head /
  target head>` when its head is off by more than ~2 px. One-shots that hand over to a loop end
  on that loop's first frame.
- Walk prompts name every limb in every frame (standing leg, swinging leg, each arm, head
  height): contact, down, passing, up, then the same with the other leg. Gemini repeats poses
  or swaps the legs when the frames only name the phase.
- Gemini moves only one leg per sheet unless told otherwise: name the moving leg by the side of
  the IMAGE in the task line ("the moving leg is the leg on the LEFT side of the image; the other
  stays planted"), then give every frame BOTH legs by image side (foot lower/higher in the image,
  on the floor or lifted). One sheet per leg; ask for the other leg in separate sheets.

## Fast path (use this; every step exists because a mistake cost hours before)

1. **Reference in the target view first.** Gemini copies the pose and ANGLE of the attached
   image. Before any front/back animation make a frontal/back seed (pose from the player's seed,
   identity from the character: `art/prompts/enemy-collega-front-seed.txt`). Record it in
   `art/chars/<char>.json` under `refs.<view>`, with `head_px.<view>`.
2. **Prompts from the tool, not by hand:** `python tools/animprompt.py <char> walk <view>`.
   Each sheet = one leg's half step (2 frames). Every frame names BOTH legs and both hands by the
   SIDE OF THE IMAGE (or near/far in side views), says how far each moves in pixels and relative
   to which limb or the reference head height. 4 sheets = full walk.
3. **Import** each sheet with `pixelize.py --grid auto` (192x160 or 256x160 for props).
4. **Check before building:** `python tools/sheetcheck.py <char> <view> frames...`.
   It flags: scale off (re-import with `--grid native*factor`), prop in the wrong hand (mirror
   the sheet: front/back characters are near-symmetric), duplicates, and reads each frame's phase
   (CONTACT/DOWN/PASSING/UP + leg) from the feet, then prints the cycle order and what is MISSING.
   Generate only the missing poses (one small sheet), never the whole set again.
5. **Build** with a recipe: frames placed by head (front/back walk), torso (side walk, hit) or
   toe/heel (seated, attack); same total time as the other views (`tools/animtiming.py`).
6. Look at the strip once, zoomed on the legs, frame by frame, before sending it.

Do not: specchiare le gambe in vista frontale (frontlegs.py rompe le gambe: draft only); use a
three-quarter seed for the front; let Gemini decide which leg moves; describe legs as the
character's left/right only; send an animation without running sheetcheck.
- Every prompt given to the user starts with the full text of `art/prompts/_style.txt`
  (animprompt.py and collega_view_prompts.py embed it): the user pastes one block per chat.
- Timing the user approved is fixed: when a tool change (e.g. in-betweens borrowing time) alters
  durations, restore the approved total in every view and re-run `tools/animtiming.py` on all
  animations, not only the one being edited. Approved totals: art/animazioni.md.
- Give the user the prompts directly in the chat, one code block per sheet (not only a file).
- Attack prompts for every view always include the THRUST pose (the weapon pushed out toward the
  opponent: toward the camera from the front, up the screen from behind, ahead in side views)
  and the SWING in-between before it, not only wind-up, raised, slam and recovery.

## Weapons (the box cutter is only the starting weapon)

- art/weapons.json: weapon CLASSES (short, long, heavy), each with its own moveset and timing,
  drawn once with the class's reference weapon; weapons of the same class reuse it.
- Player attack prompts say "the weapon" shape of the class's reference weapon; keep the weapon
  in the RIGHT hand and the fist clearly drawn so a different weapon can replace it.
- For each attack frame record the hand anchor (grip pixel + blade angle) in
  art/anims/weapon_anchors.json (`tools/weaponrig.py guess` gives a first guess; check it), and
  build a "-bare" strip without the weapon (propmask capsules). `weaponrig.py compose` then draws
  any weapon of that class. In the game (Godot) the weapon is a child sprite on the hand anchor.
- Side views: Gemini makes the NEAR arm (drawn over the shirt) do every action. For a FAR-arm
  action say what each arm looks like in the picture: "the near arm, drawn on top of the shirt,
  stays back behind the hip; the far arm, whose shoulder is hidden behind the torso, comes out
  in front of the chest", and put "the arm drawn over the shirt reaching forward" in AVOID.

## Combat (side views): uniformity and the back arm
- Gemini draws every side-view action with the NEAR arm. For back-arm (off-hand) punches: build a
  rough pose with `tools/fararm.py BASE ARM_SRC OUT` (near-arm punch shaded, pasted behind the
  guard's torso), upscale it on magenta, and attach it ALONE as a pose guide with a "redraw clean,
  the punching arm is the FAR arm, torso turns a little toward the viewer" prompt
  (art/prompts/player-combo-offhand-right.txt). The raw composite is not shippable.
- Import every combat sheet at the same head scale as idle (head row 39-40 px for the player);
  re-import with a scaled --grid instead of resizing.
- All combo moves start and end on one shared guard frame; no auto in-betweens on combo moves;
  never two nearly identical poses in a row (reads as vibration). Align on the torso.

## Weapons in the hand (tools/holdweapon.py)
- Weapons are separate Gemini sprites, one per direction (art/weapons/<id>/<dir>.png), scaled to
  the player's pixel size; never rotate pixel art in code.
- Anchors [x, y, blade dir, forearm dir] in art/anims/weapon_anchors.json. Hammer grip: blade
  out of the thumb side at 45-90 degrees from the forearm, butt out of the little-finger side;
  the fist and the forearm are redrawn over the weapon (handle through the hand).
- Armed: only the weapon hand attacks (class moveset); off-hand moves are bare-hands only.

## Prompts in chat
- Give EVERY sheet as a FULL prompt in its own code block (style block + whole task), never "same as sheet 1, replace X": the user copies each one as is.

## Guide sheets (Gemini free = 1K): more frames per sheet
- tools/guidesheet.py puts existing frames pixel-exact at 3x in a 2x8 grid, empty cells between;
  Gemini draws only the in-betweens; tools/cutsheet.py cuts by cells at the same scale (lossless
  round trip: keys come back identical). 16 frames per sheet instead of 4-5.
- Gemini's in-betweens often repeat the contact pose. Measure the stride (ground span of the
  feet) of every frame and ORDER by it: contact (max) -> down -> passing (min) -> up -> contact;
  drop or reuse duplicates. Place in-betweens by the head x (average of the neighbours).

## Walk standard: 12 frames (6 per leg), reference art/reference/walk-cycle-12-saint11.gif
1 CONTACT (front leg touches) - 2 DOWN (impact, torso and head down) - 3 DOWN+ (lowest frame,
arms at their widest) - 4 PREPARE PASSING (head one frame late, back foot lifts) - 5 PASSING
(rising, free leg passes) - 6 UP (highest point). Arms always opposite to the legs; the leg on
the ground always moves backwards. Our old 8-frame walks = frames 1, 2, 5, 6 of each leg: add 3
and 3 (down, down+) with a 12-cell guide sheet (2 x 6, tools/guidesheet.py --cols 6 --rows 2).

## Walk keys first (Richard Williams, art/reference/walk-williams-keys.jpg)
CONTACT (legs and arms widest) -> DOWN (lowest, front leg takes the weight) -> PASSING (planted
leg straight, free leg passes) -> UP (highest, push off the toes) -> CONTACT with the other leg.
Make the 8 keys first (guide sheet 2 x 4, far leg darker), check the leg order, THEN in-betweens.

## Limbs and frame order: tools/limbs.py
- `show` paints near leg red, far leg cyan, near arm yellow, far arm green, head white: check the
  split by eye in one image. `order` prints per frame which leg is in front, stride, foot lift,
  head height, Williams phase and the leg carrying the weight, then the cycle order.
  `swap` makes the other step (same poses, near/far leg colours swapped, shoes kept).
- It needs the far leg drawn DARKER (purplish family) than the near leg (bluish family): always
  ask Gemini for it. Without that contrast nobody (tool or Claude) can tell the legs apart.

## Cut-out rig (tools/rig.py): the end of per-frame drawing for side views
Gemini draws the character ONCE taken apart (art/prompts/rig-parts-player.txt: body, upper arm,
forearm, thigh, shin, foot); tools/rig.py animates the pieces from joint angles (walk from the
Williams chart, any frame count). Leg order, arm opposition, scale and far-side shading are then
guaranteed by construction. Per-frame Gemini sheets only for poses a rig cannot do (falls, wake).

### Walk from a mannequin pose guide (leg order solved by construction)
Gemini cannot keep the leg order of a walk by itself, and Claude cannot judge depth without
colour contrast. Do not ask Gemini to invent poses. `tools/rig.py mannequin --frames 16` renders
a block mannequin with the player's proportions whose walk is correct by maths (Williams keys,
bob, near limbs light, far limbs dark). Paste frames 1-8 (one step) between two real contact
frames with `guidesheet.py --cols 5 --rows 2 --lines` and ask Gemini to REDRAW the real character
over each mannequin pose (prompt `art/prompts/guide-walk-right-mannequin.txt`). The rig never
ships: the cut-out look reads as a puppet. Cut with cutsheet, check with `limbs.py order`, repeat
the step twice for 16 frames.
Gemini copies the mannequin too literally (lines across the knees, rectangular legs, box shoes,
tube arms: "sembra un manichino"). Always run a second REFINE pass: the cut frames between two
real frames, prompt `art/prompts/guide-walk-right-refine.txt` (keep the pose, fix the anatomy).
One step repeated twice is fine for the LEGS (same trouser colour), never for the ARMS: they
swing at stride frequency, so step B needs the opposite arm poses or they snap at the seam.
Arms pass: legs locked, two sheets (`guide-walk-right-arms-a/-b.txt`) with the near-hand offset
per cell (-5..+5 game px, cosine) and the far arm opposite. Gemini turns black shoes brown on
refine passes: recolour browns below the hands to the shoe/trouser ramp after cutting.
Best single-pass walk: `rig.py soft --frames 16` (capsule dummy, no inner lines, outer outline,
shirt over the near thigh, near arm opposite the near leg) on one 8x2 sheet, plus the real frame
as a separate identity image. Prompt `art/prompts/guide-walk-right-16soft.txt`. All 16 frames
are distinct, so legs and arms stay right across both steps; no repetition, no arm sheets.
Every pose-guide prompt must say explicitly: the dummy is ONLY for position and angle, never
copy-paste its limbs; draw the REAL legs and arms of the identity reference with the same
details, shading, colours and style (describe them: highlight edge, shadow edge, folds, shoes).
Same method for the run: `rig.py soft --gait run --frames 16` (stance 0-0.35, flight lifted,
high knee, torso lean 10, arms bent 85 and pumping), prompt `art/prompts/guide-run-right-16soft.txt`.
Jitter after cutting a Gemini sheet: Gemini draws the head 1-2 px off the dummy's bob at random.
Shift only the UPPER BODY (rows down to the shirt hem) so the head top = dummy head + constant;
feet stay on the ground. Horizontal: `tools/headalign.py` (head-shape overlap, not mean x).
Still "trema" / "manca di slancio": `tools/framefix.py` locks one head on every frame (the
redrawn face boils otherwise), dips the upper body 1-2 px after contact (`--body`) and lifts the
flight frames 6-8 px (`--lift`). Gemini keeps the feet on the ground in flight: always re-lift.
Every pose-guide prompt carries a HANDS paragraph: hands intact as in the identity reference
(same size, shape, skin, shading, outline, fingers), only rotated and placed where the dummy's
hand is; never shrunk, melted into sleeve or hip, blobs, stumps or mittens.
Run v2 ("più slancio, rotazione del torso, mani più dettagliate"): `render_run` leans 14-18 deg
(most at push-off), twists the shoulders 3 px with the arms and the hips the other way, pumps
the arms 46 deg, stride x1.2, flight 7 px, and the soft dummy has a `fist()` hand. Frames reach
68 px: too wide for 8x2 cells (57), so two 5x2 sheets (cells 91) with 2 frames of overlap
(A = frames 1-10, B = 9-16 + 1-2). Prompts `guide-run-right-a/-b.txt`.
Two-sheet run assembly: cut both with `--fw 96`, A cells 1-8 + B cells 1-8, centre on the head,
`headalign.py`, then `framefix.py --headlock 1 --unbrown --body <head = dummy head + c>
--lift <dummy ground lift>` (order matters: align before the head lock). Tell A from B by the
near arm in cell 1 (A: near arm back, B: near arm forward).
Idle: `rig.py soft --gait idle --frames 16` (breath b: knees 6-14, lean 4-11, shoulders drop
2 px, arms lag 0.12 cycle), identity image = `idle-right-1.png`, prompt
`guide-idle-right-16soft.txt`. After cutting: feet must not move (align on the feet, headlock).
Idle lesson: Gemini returns 16 near-identical idle frames that differ only by redraw noise (it
boils). Pick the cleanest cut frame and build the breath with `tools/breathe.py` (upper body and
hands with their outline sink 2 px, head leans 1 px, legs fixed). The dummy sheet is still worth
it: it gives a clean, on-model standing pose.
Front/back walk: `rig.py soft --gait front-walk|back-walk --frames 16` draws the dummy directly
(capsule legs side by side, lifted foot higher and shorter leg, leg in front lower on screen,
hands lower when forward, 1 px bob). Labels by IMAGE side: left-of-image leg/arm light.
Identity image = `idle-front-1.png`. Prompt `guide-walk-front-16soft.txt`.
Joint markers: no dots, no borders ("cambia solo il colore delle articolazioni"): in `soft`
every limb segment has its own strong colour (thigh/shin, upper arm/forearm/hand), the colour
change marks the joint. Every prompt adds a JOINTS paragraph (colours are guide marks only) and a
DO NOT SIMPLIFY THE CONCEPT paragraph: keep every detail of the reference, only animate it.
With the bordered dummy Gemini may still copy the forearm/hand border as a dark line across the
wrist: `framefix.py --seams` (dark pixel, lum < 40, with skin on two opposite sides within 3 px
-> skin). Run it on every cut that used the bordered dummy.
Front run follows `art/reference/run-front-cycle-16.png` for legs and body (feet converging
under the body, contact leg reaching to the viewer, kick up behind, knee forward, body sway,
low at passing, airborne before contact) but NOT its caricatural arms: normal swing, forward
fist in front of the lower chest, back fist by the hip (`render_front_run`).
Colour drift fix BEFORE cutting: `tools/precolor.py` (orange stripe -> concept yellow, blue jeans
-> charcoal ramp); otherwise the palette snap turns them into pink/purple blotches on the legs.
Melted hands: `tools/handfix.py` pastes the idle's real fists, OK for hanging hands, NOT for a
fist crossing the torso (leaves holes): regenerate instead, attaching
`art/raw/guide/hands-front-ref.png` as a THIRD image with a HANDS paragraph pointing at it.
After cutting, drop components under 40 px before measuring: Gemini's figures can overflow their
cell and leave the feet of the row above in the cell below, which wrecks height alignment.
The hands close-up as third image worked: the run-front fists came out readable.
Head lock must take the WHOLE head (top to collar) and seat its chin on each frame's own collar,
clearing the old head down to the collar: with a fixed row count, frames whose head was drawn
longer kept a second chin/mouth under the pasted one ("la bocca fa un effetto strano").
The locked head also follows each frame's collar in x (`collar_x`): a head pinned in place while
the body sways reads as "la testa è disconnessa dal corpo".
`collar()` = first row with >= 12 red shirt pixels: the red lips/open mouth also pass the shirt
colour test, and a collar found at the mouth left the frame's own mouth under the locked head
("sbavatura nella parte inferiore della bocca"). Pick a head source with a clean mouth and chin.
Back views have no yellow stripe: run `precolor.py --no-stripe`, or orange stains on the back
turn into yellow specks.
Back run arms ("le mani non vanno bene come movimento"): from behind, a weak swing reads as
hanging arms. Dummy: the arm swinging back has the elbow raised and out (fist by the waist), the
arm swinging forward is a short upper arm with the elbow low and tight, fist hidden.
Back-view arm swing reference: `art/reference/walk-3views.gif` (user's choice, for the back run
arms): back-swinging arm opens, fist outside the hip; forward arm bends, forearm hidden in front,
elbow at the waist; shoulders tilt.
Back run: forearms must stay visible beside the torso ("gli avambracci stanno nascosti dal
busto"): the forward arm is foreshortened at the side of the waist, not hidden in front.
`tools/assemble16.py gemini.jpg guide.json dummy16.png --out ... --gif ... [--no-stripe]` runs
the whole cut-and-fix pipeline for a 16-cell dummy sheet; body corrections are clamped to +-2 px
(a bigger one means a mis-measured frame and tears the waist).
Still vibrating ("vibra troppo"): `--bodylock N` (framefix / assemble16) also locks the shirt:
frame N's shirt rows collar..hem pasted inside every frame's own torso outline, aligned on the
collar, skin never overwritten. Works when the forearms stay outside the torso (back run).
Up-down jitter: measure head tops AFTER the head lock (assemble16 pass 2), then move the upper
body so the head follows the dummy's bob exactly (clamp +-4). When the torso goes up, fill the
gap with the trousers' waist row, never by repeating the shirt hem (a red band).
"Le spalle vibrano": `--bodylock` also copies the first `--shoulders` rows under the collar
WHOLE (outline and sleeves), so the shoulder silhouette is the same in every frame.
When a 16-frame sheet keeps vibrating and reads unclear ("tutto vibra, il movimento non è
chiaro"), go to 8 KEY POSES in 4x2 cells (114 px wide), exaggerated dummy (`--amp 1.6`),
prompt asking for identical head/shirt/outline across cells; 8 frames at ~75 ms vibrate half as
much (each drawing stays twice as long). Prompt `guide-run-back-8.txt`.
Back run, final choice of the user: built from the approved back WALK with `tools/walk2run.py`
(40 ms, bounce 3 px up between contacts, sway 1.5 px, upper body hunched 1 px). Gemini back-run
sheets (16 and 8 poses) kept vibrating or looked wrong ("orribile").
Movesets (`docs/moveset.md`): `rig.py pose art/anims/moveset-<class>.json` renders key poses from
angles (0 = hanging down, positive = forward; near = left side), optional weapon guide `prop`.
Two 4x2 sheets per class (cells 114 px), prompts `guide-moveset-<class>-a/-b.txt` with a
per-cell description of each pose; third image = fist close-up (`hands-front-ref.png`).
Side pose dummy: shoulder = orange disc, upper arm (biceps) = pink, so shoulder and biceps read
apart from the red torso ("si devono distinguere anche i bicipiti e le spalle").
Side view, far-arm punches ("ha dato il pugno con lo stesso braccio"): Gemini throws every
punch with the near arm. Fix: dummy `twist` (far shoulder forward) + near arm bent at the chin
over the punching arm; regenerate the far-arm move on a sheet whose top row holds the finished
near-arm frames as reference, prompt stating the far arm starts hidden behind the chest
(`guide-moveset-unarmed-cross.txt`).
Armed side poses: weapon = yellow `prop` stick in the RIGHT (far) hand; `far_front: true` draws a
raised far arm over the head with an outline and a blue tint so it does not melt into the hair.
Third image for weapons = fists + the weapon sprite enlarged (`hands-cutter-ref.png`).
Side sheets: run `precolor.py --no-stripe` too (the side polo has only a small badge; the stripe
fix turned orange stains into a yellow blob). Armed cuts are anchored on the FEET (not the bbox),
so a weapon far from the body does not shift the figure.
Weapon hand consistency beats the far-hand theory: Gemini draws the side-view cutter in the near
(light) arm in almost every cell, and the user flags the one cell where it switches. Keep ONE hand
across all frames; a recovery pose can reuse the approved armed idle frame (feet-anchored).
Moving a weapon between hands by pixel surgery leaves smears: don't.
Lunges reach ~105 px: armed attack frames are 128 px wide (moveset-light-b), not 112.
Heavy two-handed weapons: prop with `head` (orange ball = striking end), length 42 so it stays in
the cell; overhead poses tilt the weapon back (angle 230-240) to fit 128 px of height. 3 poses
per move, cells 3x2 of 152 px (`--cols 3 --rows 2`), frames 150 px wide. No weapon sprite yet:
the prompt describes it (pallet-jack tiller: red tube, rubber loop grip, steel hinge block).
`framefix.collar` = first row of the LONGEST run of wide-red rows and `shirt_hem` walks down from
it, so a red weapon (pallet-jack tube) or red shoes are never taken for the shirt. Heavy weapon
frames: 224x160 canvas, feet anchored, components far from the figure dropped. Gemini drew red
shoes on sheet A: recoloured below the legs only.
Weapons and shields: generate the OBJECT first (`art/prompts/weapon-<id>.txt`, 8 views on
magenta, player seed attached for scale), cut it into `art/weapons/<id>/`, and attach its views
to every moveset sheet; otherwise Gemini redesigns the object from sheet to sheet (the
pallet-jack handle changed length between runs).
Cutting sheets with a held object: snap to the player palette PLUS the object's palette
(`art/palette/player-shield.hex` = player + coperchio), or the object turns pink/black.
Front/back attacks: `tools/pose3d.py <moveset.json> --view front|back` projects the approved side
key poses through a 3D skeleton (x forward, z sideways), with the game camera's pitch (nearer =
lower on screen, K=0.45) and arm drift (front: reaching fists to the centre line; back: outward,
beside the head, or they hide behind it). His LEFT = light side: image right in front view,
image left in back view. Prompts `guide-moveset-<class>-<view>-<a|b>.txt`.

- Front views of attacks: Gemini turns the figure three-quarter to show a punch sideways. pose3d
  now keeps the chest square (twist x0.35, torso >= 30 px) and drops a forward fist low and big
  (arms projected with K 0.85, fist drawn over the torso); the prompt says STRICTLY FRONTAL, the
  fist BIG and LOW in front of chest/belly, foreshortened, never stretched sideways.
- pose3d dummy is now a human mannequin (neck, chest trapezoid, waist, belt, polo collar V in front,
  ears, face with brows/eyes/nose/mouth, fists with thumb) so Gemini cannot misread facing or arms.
- Front/back attack frames: place with `tools/placefeet.py ... --head` (head centre fixed at the
  cell centre): placing on the feet made the figure slide left and right.
- A Gemini row drawn bigger: rescale its cells in the precolored source (LANCZOS, bottom-centre)
  before cutsheet, never the cut pixel frames.
- Pose guides now use a shaded wooden ARTIST'S MANNEQUIN (the user rejected the flat dummies):
  `tools/mocap.py` renders real motion capture (CMU BVH in art/reference/mocap/, any azimuth and
  pitch); `tools/posemannequin.py spec.json --view side|front|back` puts the same mannequin on our
  own key poses (pose3d skeleton -> CMU names). Every body part its own colour (mocap.PART), his left side light/warm, right side dark.
  CMU has boxing (13_17, 13_18, 14_01-03), swordplay 02_07-09, baseball swing 124_07, chopping wood
  79_01, lunges 144_11/17, blocks 144_07/26; no uppercut or shoulder charge.
- Back-view punches: Gemini draws them sideways whenever the guide hides the fist. posemannequin
  back view (pitch 15) lifts a stretched arm so it stands almost vertical beside the head, fist at
  head-top level (top camera: away from the viewer = up on screen); the prompt says the same.
- Back view, hand crossing in front of the body (slashes): Gemini draws it BEHIND the back if any
  piece peeks out. posemannequin keeps such a hand above the hip line and hides its prop; the prompt
  says "hidden by his back: no hand, no cutter, only the shoulder rolled forward".
- Heavy weapon front/back: art/anims/moveset-heavy-views.json (approved side sequence + prop yaw and
  cross for sideways swings, two_hands: the right hand set on the handle next to the left).
  Weapon reference for Gemini: art/raw/guide/heavy-weapon-ref.png (approved side frame + fists).
- Shield sheets: precolor's blue-jeans fix blackens the grey-blue lid. Run `precolor.py --max-lum 58`
  (only dark navy is trousers) and cut with `art/palette/player-shield.hex`. Measure the scale on the
  polo (shirt rows/width), not on the head, when an arm or the shield is near the head.
- Armed walk/run/idle without Gemini: `tools/armprop.py strip --fw W --view right|front|back
  --weapon cutter|shield` finds the bare-skin hands per frame (arm end farthest from the shoulder;
  missing shadowed arm mirrored about the polo; side far hand = near hand half a cycle later) and
  pastes the object sprite from art/weapons/ (cutter in his right hand, shield in his left), fist
  pasted back over the handle. Output in art/sprites/player/frames/src/armed/.
- Holding an object convincingly: an open relaxed hand never grips. `tools/gripkit.py` stamps a
  closed pixel-art fist with the object through it (ASCII map, wrist at the top, recoloured with the
  frame's skin/outline, turned in 90-degree steps along the forearm) over the hand; armprop uses it.
- Approved armed method (cutter): the hand is NEVER redrawn. `tools/handcut.py --arm left|right`
  (front/back) draws the cutter out of the bottom of the fist found by `tools/fistbottom.py`
  (lowest hand pixel, outer edge, polo-centred arm side, above y 104 so shoes are never taken);
  `--side-far` (side) puts the far right fist (near fist half a cycle later, darker) BEHIND the body
  with the blade forward and slightly up.
- Held cutter, final rule (user): right hand in EVERY frame, fixed in the hand's own frame (same grip
  point and same angle from the forearm), turning with wrist and forearm, smoothed so it never jumps;
  the hand redrawn over the handle is the hand's real silhouette (arm end + its outline, rows filled),
  never a circle. `tools/holdcut.py --view front|back|side [--blade-only]` does all of it and asserts
  the side of the fist per frame.
