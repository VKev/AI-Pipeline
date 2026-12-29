# Peeling a picture into layers

**Kind:** Method.

Read this before deciding the parts of any component that looks like one complicated, ever changing picture: an explosion, a hit, a burst of fire. What looks like "a new drawing on every frame" is nearly always six to ten simple layers that each keep one drawing and overlap on different clocks.

Contents: [the idea](#the-idea) · [six cuts](#six-cuts-in-this-order) · [see and measure the layers](#see-and-measure-the-layers) · [when a layer is clean](#when-a-layer-is-clean) · [seen before](#seen-before)

## The idea

A part is **one still drawing plus one law of change**. The drawing says what it is, the law (scale, spin, noise that eats it, colour that cools) says how it lives. If a part seems to need a new drawing on every frame, it is not peeled far enough: two layers with different clocks are still glued together. Peel again before thinking of frames.

Never cut a component by picture number ("frames 3 to 9"). Cut it by what is there.

## Six cuts, in this order

Each cut separates things that could never share one drawing. Stop when a layer passes [the test](#when-a-layer-is-clean).

| # | Cut by | Ask | Typical result |
|---|---|---|---|
| 1 | **clock** | what is gone after 3 pictures, what is still there after 10? | flash / body / residue |
| 2 | **light or cover** | does it add light to what is behind, or hide it? | glow, core, sparks / smoke, dark gaps, scorch |
| 3 | **surface** | when the camera walks around it, does it lie on the floor, stand, wrap a body, or face the viewer? | ground ring and crack / column / shell / puff |
| 4 | **edge** | crisp border, or no border at all? | drawn shape / shader falloff |
| 5 | **force** | flies out, spreads, rises, falls, spins, stays? | sparks / ring / smoke / debris / mark |
| 6 | **scale of detail** | one big silhouette, or many small pieces? | body mesh or sheet / marks painted on it, or particles when they leave it |

Usual outcome for a stylized fire hit: core star · dark gaps behind it · two or three flame tongues · ring · soft halo · needles · dots · smoke. Every one of them has one drawing. **These are layers to look for, not a list to fill in**: star, needles and dots that open and die together are one card, and dark gaps are a step of its colour ramp.

A silhouette that opens like a flower is **several tongues with different start, tilt and length**, not one flower that changes shape: one part, a few cards. When all tongues start and end together, it is one card. A cloud that billows is **8 to 20 puffs of 3 or 4 drawings**, each growing and being eaten at its own time.

## See and measure the layers

```sh
python scripts/peel.py sheet INPUT_DIR SCRATCH/peel.jpg --at 5,9,14 --box 600,200,420,380
python scripts/peel.py curve INPUT_DIR --from 5 --to 20 --box 600,200,420,380 --centre 810,390
```

| Column | Look for |
|---|---|
| `core`, `body` | is it one shape? Two unlike shapes in the column are two parts |
| `line` | sparks and needles: do they keep their arrangement and grow together (painted on one card), or does each fly its own way (particles)? `one.py test` measures it |
| `dark` | gaps and smoke. A dark gap inside the fire is a layer of its own or a dark step of the drawing, never "less fire" |
| `glow` | the light without its shapes. Becomes a falloff in the shader |
| `stay` | what is left later: marks, smoke, embers. The body of the flash must **not** contain it |

`curve` turns the reference into numbers a still drawing can follow: birth, peak, death, radius and strength over age. Take **sizes, counts, colours and clocks** from the reference. Where the drawing itself comes from is decided by the texture step: from a picture where the part stands alone, or drawn new where it was always covered ([overlap.md](overlap.md)).

Write per part, in the plan: the drawing (`shapes`, `style`) and in `motion` the law of change. "Changes every frame" is not a law. Say what a viewer would say: "opens in two frames, then thins from the tips, holes near the root first".

## When a layer is clean

Ask of every part. A no means peel again.

1. **Can it be described with one drawing?** One sentence, no "and then it becomes".
2. **Is it complete by itself?** Alone on grey it is a finished shape, without a hole where another layer stood.
3. **Does it belong to one thing only?** No piece of floor in a standing layer, no person, no neighbour's halo.
4. **Would switching it off take away exactly one piece of information?**
5. **Could it be used again?** Turned, scaled, recoloured and started later, it still makes sense. A layer that only fits one picture of one video is a crop, not a part.

## Seen before

| Seen | Why | Do |
|---|---|---|
| five fire hits built as sheets of 100 to 144 cells lifted from the video | the whole hit was treated as one shape that changes every picture | seven to nine layers with one drawing each |
| the outline of a person burnt into the flame | light, person and flame share the same pixels, a lifted sheet keeps them all | one part per cell: take it where it stands alone, or cut away what lies over it, see [overlap.md](overlap.md) |
| a crack that looked like holes in the smoke | ground and air were cut out of one picture | cut 3 (surface) comes before drawing |
| a halo with the crisp shape of the layer below | light was cut together with its source | glow is a falloff, never a drawing |
| right in the camera of the reference, a cardboard sheet from the side | every layer was a picture of that camera | complete drawings on the right surface |
