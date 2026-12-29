# Screen effects and invisible parts that bend

**Kind:** Knowledge, except where marked.

Read this when a picture changes at its corners, when something bends, blurs or shifts although nothing is drawn there, and before writing `screen.json`.

Contents: [scene or frame](#in-the-scene-or-on-the-frame) · [object or spot](#an-invisible-part-object-or-spot) · [five questions](#five-questions) · [kind and beat](#which-kind-for-which-beat) · [curve](#shape-of-the-curve) · [look-alikes](#easy-to-mix-up) · [order](#order-of-the-stack) · [safety](#safety-and-comfort)

## In the scene or on the frame

| Sign | It is |
|---|---|
| all four corners change at once | **screen effect** on the whole frame |
| the resting background shifts, bends or gets colour rims everywhere | **screen effect** on the whole frame |
| background and people bend only around one place, further away all is still | **invisible part**, carrier `warp`: next section |
| bright only near the source | light, [light-and-surfaces.md](light-and-surfaces.md) |
| something in front hides it | in the scene, a normal part |
| its pattern follows the perspective of the floor | in the scene, a normal part |

A box that turns out to be an effect on the frame, a white cover or a lens streak across the whole picture, becomes a part with carrier `screen`, so that no later step draws a card for it. A screen effect nobody boxed needs no part, only its entry in `screen.json`.

## An invisible part: object or spot

It draws nothing. It changes the picture **behind** it: `bend`, `blur`, `split` (colours pulled apart), `invert`, `tint`. Find it with the scan, then look at the place yourself:

```sh
python scripts/bend.py scan INPUT_DIR --clean 1 --json SCRATCH/bend.json --sheet SCRATCH/bend.png
```

It prints every area that bends against a clean picture and writes one box per picture: copy those into `boxes` of the part. An empty or covered background shows no bending, for the scan and for the viewer alike.

| `warp.as` | What it is | Signs | Typical |
|---|---|---|---|
| `object` | a quad or a mesh in the scene whose material shows the background shifted | keeps an outline and travels with a thing · something in front of it stays straight and covers it · its edge runs along a blade, a shield, a portal | heat above a fire, wake of a blade, glass, shield, portal, jet of a thruster |
| `spot` | a screen effect with a centre and a radius | no outline, fades out evenly · bends everything there, also what stands in front · lasts a few frames at a hit | pulse of a hit, pressure ring of an explosion |

One camera often cannot settle it. Then choose by its job: it has to be hidden by things, to follow a mesh or to last → `object`; a short push at one moment → `spot`. Say so in `why`, `confidence` medium.

```json
{"id": "HZ1", "group": "HIT", "name": "Air ripples round the hit", "carrier": "warp", "copies": 1, "members": [], "boxes": [null, [520, 210, 180, 180], [500, 190, 220, 220], null],
 "warp": {"as": "spot", "does": ["bend"], "why": "Tile joints left of the target bend by 9 px in pictures 2 and 3, nothing is drawn there"},
 "shape": "Round area, fades to the outside", "texture": "None, a noise shifts the background", "motion": "Pulses once", "clock": [2, 2, 4], "order": 12, "split": [["shape", "Draws nothing, bends what is behind HT1"]], "confidence": "medium", "note": "Boxes from bend.py scan"}
```

Then declare the effect that runs it in `screen.json`: kind `warp` (every place its own way) or `shock` (a ring that pushes outward), with `"parts": ["HZ1"]`.

**What gets bent:** background and people. Fire and strokes are drawn afterwards and stay crisp, or their edges turn into waves and the texture step measures the wrong shape. Faint veils behind a figure and discs on the floor bend with the background.

## Five questions

For every screen effect. One without an answer: leave the effect out.

1. **Which force causes it?** Contact, burst, lock on, wind up. Usually one force may use strong effects, all others stay far weaker.
2. **Where does the viewer have to look at that moment?** A rim effect leaves the middle clean. An effect that covers the frame hides the very place, so it has to be short.
3. **What is lost without it?** Weight, direction, a warning. "It looks nicer" is not enough.
4. **Does something in the scene say the same already?** A white dome over half the frame is the flash.
5. **How often per fight?** An ultimate may be strong. A normal hit every half second is left with a very small shake.

A screen effect strengthens a force that is already there. A weak shape is repaired in the shape.

## Which kind for which beat

The full vocabulary with parameters: `python scripts/screen.py kinds [KIND …]`.

| Beat | Fits | Does not |
|---|---|---|
| warning, lock on | rim noise, dark corners, colour shift that rises slowly | flash, strong shake |
| wind up | slow zoom, dark corners, a little less saturation | jerky shake |
| shot, hit | `smear` for 1–4 frames with the shake, `warp` round the centre for a few frames | bending the whole frame |
| the very contact frame | negative or two tones, flash, hitstop, shake at its peak | anything that rises slowly |
| right after contact | colour shift, blur from the centre, `shock` ring | dark corners |
| fading | colour shift and rim noise return to 0 | a new effect |

## Shape of the curve

- **Caused by a hit:** strongest on the first frame, then falls fast and slower. From 0 to 1 within one frame.
- **Caused by gathering:** slow, then fast, gone the moment it is released.
- **Steps** (`hold`) for what lives one to three frames. A smoothed negative is a grey frame.
- Every effect returns to **exactly 0** before the effect ends, and before the smoke has gone: first the frame gets clean, then the scene.

## Easy to mix up

| Seen | May be | How to tell |
|---|---|---|
| red and blue rims | colour shift | the shift **grows with the distance from the centre** and flips on the other side |
| | two layers drawn apart | the same shift everywhere, on one thing only |
| whole frame bright for one frame | flash | the picture underneath is still there, only paler |
| | negative | the darkest background became the lightest, light strokes became dark |
| | a bright mass fills the frame | the far corners stay dark |
| coloured grain at the rim | rim noise | sticks to nothing, off again the background is as before |
| | video compression | squares of eight pixels that stand still on a grid |
| the frame moves | shake | every piece of background shifts by the same vector |
| | local bending | only near one place, every piece its own way |
| sparks become streaks | `smear`: the camera jerked during the exposure | streaks are **parallel** on all sparks although they fly different ways, the next frame has another angle |
| | fast particles | every streak follows its own flight |
| | blur from a centre | streaks get longer away from the centre, the centre stays sharp |
| dark corners | an effect | they deepen and leave with the beat |
| | light of the scene | dark all through the video |
| a wave on the floor | drawn ring | the tiles under it stay straight |
| | `shock` ring | the tiles themselves bend |

## Order of the stack

The runtime applies them in this order: ring and local bending → colour shift and rim twist → blurs → rim grain → grading → two tones → negative → flash → dark corners → speed lines → film grain. Bloom comes before all of them. Of two effects of the **same kind** at the same time only the stronger one runs, so separate them in time. `warp` is the exception, several run together.

## Safety and comfort

- **No more than three flashes within one second.** This is the threshold of [WCAG 2.3.1](https://www.w3.org/WAI/WCAG22/Understanding/three-flashes-or-below-threshold.html) for light sensitive people. A flash is one pair of brighter and darker over a large part of the view. Saturated red is more dangerous than white. A skill that can be pressed repeatedly counts all its overlapping presses. `check` counts, it does not replace a dedicated test before release.
- Raising the brightness by 30–50% instead of a white cover keeps the beat and spares the eye.
- A game needs switches for less flash and less shake.
- Colour shift above 1% of the frame height makes text hard to read. The interface is drawn **after** the screen effects.
- Shifting the camera feels better than turning it. If it turns, below one degree. No zoom and no blur in the middle while the player aims.
