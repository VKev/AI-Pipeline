# Layers: peel a busy picture, see what covers what

**Kind:** Method. Lines marked (EXP) are Experience from one stylized fire effect rebuilt from video.

Read this when a component looks like one complicated, ever changing picture (an explosion, a hit, a burst of fire), when parts lie over each other, and before the plan goes to `vfx-texture`.

Contents: [the idea](#the-idea) · [six cuts](#six-cuts-in-this-order) · [see and measure](#see-and-measure) · [one part or two](#one-part-or-two) · [who is in front](#who-is-in-front) · [often forgotten](#the-five-that-are-often-forgotten) · [when a layer is clean](#when-a-layer-is-clean)

## The idea

A flat picture shows one colour per pixel, the effect has several layers there. **Most detail in a reference is not drawn detail: it is simple parts covering each other on different clocks.** What looks like "a new drawing on every frame" is nearly always a few layers that each keep one drawing.

A part is **one still drawing plus one law of change** (scale, spin, noise that eats it, colour that cools). If it seems to need a new drawing on every frame, two layers are still glued together: peel again before thinking of frames. Never cut a component by picture number ("frames 3 to 9"), cut it by what is there.

It is finished when you can say for every patch which part it belongs to, what lies in front and what is hidden behind. Two layers that stay glued here end up in one texture, and then neither can move, cool or die on its own.

## Six cuts, in this order

| # | Cut by | Ask | Typical result |
|---|---|---|---|
| 1 | **clock** | what is gone after 3 pictures, what is still there after 10? | flash / body / residue |
| 2 | **light or cover** | does it add light to what is behind, or hide it? | glow, core, sparks / smoke, dark gaps, scorch |
| 3 | **surface** | does it lie on the floor, stand, wrap a body, or face the viewer? | ground ring and crack / column / shell / puff |
| 4 | **edge** | crisp border, or no border at all? | drawn shape / shader falloff |
| 5 | **force** | flies out, spreads, rises, falls, spins, stays? | sparks / ring / smoke / debris / mark |
| 6 | **scale of detail** | one big silhouette, or many small pieces? | body / marks painted on it, or particles when they leave it |

A stylized fire hit usually gives: core star, dark gaps, two or three flame tongues, ring, soft halo, needles, dots, smoke. **These are layers to look for, not a list to fill in**: star, needles and dots that open and die together are one card, and dark gaps may be a step of its colour ramp. A cloud that billows is 8 to 20 puffs of 3 or 4 drawings, each growing and being eaten at its own time.

## See and measure

```sh
python scripts/peel.py sheet  INPUT_DIR SCRATCH/peel.jpg --at 5,9,14 --box 600,200,420,380       # core, body, line, dark, glow, stay
python scripts/peel.py curve  INPUT_DIR --from 5 --to 20 --box 600,200,420,380 --centre 810,390  # birth, peak, death, size, strength per layer
python scripts/cover.py table INPUT_DIR                                                          # which picture shows each part alone
python scripts/cover.py sheet INPUT_DIR SCRATCH/cover.jpg HIT4,CUT3
```

`peel.py`: two unlike shapes in one column are two parts. The body of a flash must not contain what `stay` still shows later. `cover.py` needs a rendered plan:

| `table` says | Do |
|---|---|
| a picture where the part stands alone | write it in `note`, the texture step cuts the drawing there |
| covered by X everywhere | X is cut away first: check the `order` of both on the sheet |
| nobody owns this patch | a part is missing, back to the inventory |

Then use your own eyes, enlarged:

1. **Posterise** to four or five brightness steps. A step with an outline of its own (a star inside a blob) is a layer.
2. **One picture on, one back.** What moves apart, or cools at another moment, was never one part.
3. **Follow the body**: shift each picture so that it stays in place. What still moves lies on it or behind it.
4. **Fit a circle to every stroke** of a ring or swirl. Clearly different centres or radii are several rings lying on each other.
5. **Subtract a clean picture** of the same camera, times three. Glassy discs, faint rays and thin smoke appear only here.
6. **Look for the rim.** Pieces of one part melt into one mass with a single rim. A rim through the middle belongs to another part.
7. **After the bright part has gone**, look at what is still there: a dark, wider band behind a bright stream shows only then.

## One part or two

| Sign | Verdict |
|---|---|
| same width, colour and life, only turned or scaled | one part, several pieces |
| two kinds burst from one point | same birth, same death, growing together: one card. One outlives or leaves the other: two parts |
| same shape, one bright, one dark behind it | two parts, one source: write it in `reuse` |
| outline kept, its place on the body changes | its own part, it rides on the body or stays in the world |
| outline changes on every picture, size of the blobs stays | one part made of noise. Not frames, not several parts |
| a dark or dull patch over the fire that keeps its place | a cooled part in front, not a hole |
| an outline that is another one, thinner or with holes | the same drawing burning away: an age, not a new shape |
| one half of a cluster already red while the other is still cream | **two clusters of a different age.** Lay out the ages with `../vfx-texture/scripts/clump.py ages`, give each its own box in `vfx-bbox`, write the lag in `motion` and both outlines in `shapes`. They may share one drawing |

## Who is in front

Decide each pair on a picture where both are visible: the one whose outline is complete is in front. A usual stack for a fire hit, back to front (EXP): glow, dark spikes, petals or claws, mass, ring, star, thin yellow spikes, needles, embers. Pieces on a moving body are in front of it. The halo of a cluster is behind the **whole** cluster: one per piece draws lines through the mass.

## The five that are often forgotten

Around every ring, burst and hit ask for each. Write the part, or why it is not there:

- dark or dull patches inside the bright body: they hide the background, a hole shows it
- dark masses in front of the fire and between its tongues: they give the burst its depth
- rays or a light veil outside the rim: only the clean picture subtracted shows them
- loose sparks, needles, embers: one picture on they leave the body
- a glassy disc with a sharp outer edge, on the floor or behind the body, before the burst

A part that rests on one or two boxes: open those pictures and ask whether the box lies where the part is said to be. (EXP) A light that sat in the hand for 38 pictures was missed because its one box was named after the family it looked like.

## When a layer is clean

A "no" means peel again.

1. One drawing describes it, in one sentence without "and then it becomes".
2. Alone on grey it is a finished shape, without a hole where another layer stood.
3. It holds nothing foreign: no floor in a standing layer, no person, no neighbour's halo.
4. Switching it off takes away exactly one piece of information.
5. Turned, scaled, recoloured and started later it still makes sense. A layer that only fits one picture is a crop, not a part.

In `motion` write the law the way a viewer would say it: "opens in two frames, then thins from the tips, holes near the root first". "Changes every frame" is not a law.
