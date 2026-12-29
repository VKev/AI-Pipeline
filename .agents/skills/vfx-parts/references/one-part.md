# What is one part

**Kind:** Knowledge. The section "Sixteen effects taken apart by their makers" is Experience: published breakdowns, read in full.

Read this first, before any split. It answers the question this whole skill exists for: **what is the smallest number of quads or meshes that draws this picture?**

Contents: [the rule](#the-rule) · [what a texture can hold](#what-a-texture-can-hold) · [what forces a second part](#what-forces-a-second-part) · [seven carriers](#seven-carriers) · [tell them apart on the picture](#tell-them-apart-on-the-picture) · [read the measurement](#read-the-measurement) · [look-alikes](#many-things-that-are-one-part) · [sixteen effects](#sixteen-effects-taken-apart-by-their-makers)

## The rule

**One part is one emitter or one mesh with one material.** Everything its texture, mask and shader can draw belongs to it. A box per mark is how the marks are found, not how they are built:

- forty sparks that burst from one point can be **one billboard** with forty sparks painted on it, or **one emitter** with forty particles, or **one mesh** of crossed planes. In all three cases it is **one part**.
- a slash with an edge, strands, holes and a glow can be **one ring mesh** with two noises sliding over each other.

So there are always two separate numbers, and they are never the number of IDs:

| Number | Key | Example |
|---|---|---|
| how many parts | the list itself | 1 |
| how many quads or meshes this part has alive together | `copies` | 1 card, or 5 cards with a cluster each, or 40 particles |

Start every component at **one part** and make each further part earn its place. Splitting is easy to undo in a list and expensive in a build: every part gets its own drawing, material, clock and review in the six steps that follow.

## What a texture can hold

Before writing a second part, ask whether the first one could simply have it painted in, or have the shader do it.

| Seen in the picture | One material does it with |
|---|---|
| many rays, needles, dots round one centre | all of them painted in one star texture, the card grows |
| bright core, orange body, dark red rim | one grey texture and a colour ramp |
| holes and torn edges that open with time | erosion: a threshold that climbs over the grey values or over a noise |
| strands that run along a band | a stretched noise that scrolls, times a mask that keeps the outline |
| thin bright lines and a broad soft body on one arc | two noises of different width, multiplied, in one material |
| a head that travels along a slash, a beam that shoots out | the texture offset goes from −1 to +1 once, clamped |
| soft halo round a sharp shape | the wide falloff of the same texture, or bloom |
| different sizes and lengths in one burst | drawn that way, or random scale in one emitter |
| four different splash drawings | one 2 × 2 atlas, a random cell per particle |
| twelve different needles in six colours | one atlas and one colour ramp |
| facets of a crystal that sparkle differently | one mesh whose faces each point at another place of one texture |

## What forces a second part

Only these. Each one is something a texture on the same quad cannot do.

| Reason | Code | The test |
|---|---|---|
| it is still there long after the rest has gone, or it starts clearly later | `clock` | more than 2.5× the life, or a start more than about 3 pictures apart. A few pictures of stagger inside one card is erosion |
| it moves by another law: the body stays, the bits fly off and fall | `motion` | the marks leave the outline of the first part and never come back |
| it lies on another surface: floor, round an axis, standing, facing the eye | `shape` | walk round it in your mind: do both keep their place on one surface? |
| it hangs on another place | `anchor` | muzzle, target, floor, weapon |
| it must cover what is behind while the other one adds light | `colour` | dark smoke against glow. **Not** "one is orange, one is yellow" |
| it lies both in front of and behind another part | `layer` | something else passes between them |
| the maker placed it again on purpose | `copy` | it goes into `reuse` |

`look`, `size`, and `colour` in the sense of hue are **weak** reasons. They hold only when the pieces also have to move apart. If a weak reason is all there is, write `apart`: which texture, mask or ramp was tried in thought and what it could not do. `check` asks for it.

## Seven carriers

`carrier` says what one quad or mesh of this part already carries.

| `carrier` | One part made of | `copies` | `holds` | Typical |
|---|---|---|---|---|
| `card` | one quad, everything painted on it, grows, turns and dissolves as one | 1 | every mark on it | star flash with 20 rays, main blast flipbook, rune circle, light cone |
| `sheet` | one mesh that stays put, its texture slides under a mask | 1–3 | tiling strands or noise, mask, what fades at the ends | slash, beam body, ring wave, waterfall, whirl, water surface, trail strip |
| `cluster` | a few quads with one small bunch painted on each, turned and scaled differently | 2–12 | 3–6 marks per card | crown of spikes, sheaf of sparks, tufts of smoke, side flames of a muzzle |
| `grains` | many particles, one mark each, own path and age | 6–200 | one mark, or an atlas with one mark per cell | sparks that arc and fall, embers, snow, dust |
| `trail` | a strip made of the path something flew | 1 per mover | the look along its length | tail of a shot, weapon trail |
| `solid` | a body with thickness that hides what is behind | any | faces, rim | rocks, ice, projectiles |
| `light` | only falloff, no drawing | 1–3 | nothing | halo, light on the floor |

When two carriers fit, take the one with fewer copies. A bunch of marks per card is the usual middle way: it keeps the count low and still gives depth.

## Tell them apart on the picture

Take two pictures that follow each other and look at the marks **and** at the outline that holds them.

1. **Does the outline move?** No, and the marks inside run along it, are born at one end and vanish at the other: **`sheet`**. This is the case that is missed most: it looks like dozens of flying strokes.
2. **Do the marks keep their arrangement?** Same neighbours, same angles, only bigger, turned or shifted. Then look at **one single mark**:
   - it became bigger by the same factor as the whole bunch: **`card`**
   - the gaps grew and the mark kept its size, or became thinner: **`grains`**
3. **Does the same small bunch come back at other angles?** Two or three marks with the same spacing, seen again turned or mirrored: **`cluster`**. Count the bunches, not the marks.
4. **Do they fall, curve, slow down each at its own rate, or die one by one?** **`grains`**.
5. **Is it over in one to three pictures?** A flash has no time to show any of this. Everything that appears together, shares a centre and disappears together is a **`card`** until a picture shows otherwise.

Things that prove nothing: how many marks there are, how different their sizes are, gaps between them, several colours, several IDs, several stroke families.

## Read the measurement

```sh
python scripts/one.py test  INPUT_DIR SCRATCH/parts.json               # every part of the plan
python scripts/one.py find  INPUT_DIR                                  # which IDs move as one drawing, before there is a plan
python scripts/one.py sheet INPUT_DIR SCRATCH/one.jpg V05,V09 SCRATCH/parts.json
python scripts/one.py scroll INPUT_DIR X1,Y1 X2,Y2 --out SCRATCH/k.png  # beam or trail: slanted stripes are a sliding texture, upright stripes stand still
```

| It says | It measured | Do |
|---|---|---|
| một tấm | one scale, turn and shift carries every mark, and the marks grow with it. Or the pixels of the whole shape do, outline included | `card`. A bunch that repeats elsewhere: `cluster` |
| một mesh, vân trượt | the outline overlaps itself from first to last picture while the pattern inside runs one way | `sheet` |
| nhiều mảnh tự đi | marks go their own ways, or gaps grow and marks do not | `grains` |
| đứng yên | neither moves, only brightness changes | `card` or `sheet`, decided by the surface it lies on |
| chưa đủ chứng cứ | fewer than four marks in two pictures, the pictures are too far apart, or several layers overlap | look, with the five questions above, and set `confidence` to medium or low |

`check` runs the same measurement and stops when plan and measurement contradict each other. Open the `sheet`: in the fourth column the earlier picture lies over the later one after the found move, white where they agree, red and cyan where they do not. Then change `carrier`, or write `against`: what the machine got wrong (IDs joined wrongly, two layers in one box, camera moved).

It cannot know: loose pictures that are not neighbours in time, a camera that rushes in (take that out first with `vfx-bbox/scripts/steady.py`), and flashes that last one picture.

## Many things that are one part

| Looks like | Usually is |
|---|---|
| a slash made of edge, strands, gaps, glow | one ring or arc mesh, two noises times a mask, colour ramp. The strands never leave the arc |
| a star flash with thick rays, thin rays and dots | one card. Splitting rays by thickness is splitting a drawing |
| a crown of thirty spikes | five cards with a bunch of three to five spikes each |
| a bundle of lightning | one mesh with several strips, each strip shifted along the texture so that they fire at different moments |
| streaks that gather into a point | one curved strip, spawned many times with random turn and scale. One part |
| a muzzle flash with side flames | one emitter with a front card and four side cards from an atlas of eight drawings |
| pieces of ornament round a ring | one textured ring |
| a tornado of a thousand streaks | two or three cone or ribbon meshes with panning textures, not a thousand particles |
| wet splashes along a slash **and** on the floor | one atlas of four drawings used at both places: one part per place at most, one source |
| fire that is yellow, orange and dark red | one grey flipbook and one ramp |
| a shock ring that tears into pieces | one ring texture that is eroded, not a set of arcs |
| a beam with rim, body and flowing strands | one or two tubes with sliding textures. The core is a second copy with a narrower mask |

And the other way round, one box that is two parts: fire and the smoke that outlives it; a spike that stays on its root and the chip that flies off; a flat ring on the floor and the vapour that stands on it.

## Sixteen effects taken apart by their makers

What the authors say they built. Use the counts as a sense of scale.

| Effect | Looks like | Built as |
|---|---|---|
| [Venom Slash](https://realtimevfx.com/t/venom-slash-breakdown-of-the-effect-included/18903) | a head, a body with strands, gaps, green glow, drops along the blade and on the floor | **2 parts.** One still ring mesh: mask × two noises, only the scroll of one noise makes the swing, colour from a ramp. One splash emitter: four drawings picked at random, dissolved, used on the arc and on the floor |
| [Magic explosion spell](https://realtimevfx.com/t/magic-explosion-spell-breakdown/19039) | dozens of streaks drawn in, a star with many rays | streaks = one swirl strip spawned with random turn and scale. Blast = two billboards, a star with all rays painted in and a flare, plus sparks |
| [Crystal Rose Aurelion](https://realtimevfx.com/t/crystal-rose-aurelion-fan-art-breakdown/31934) | a crown of dozens of spikes, a ring full of ornaments, a beam with ribbons and shards | crown = about five quads with a bunch of spikes each. Ring = one textured ring. Beam = five long pieces with panning textures. Shards = one mesh, faces shifted over one texture |
| [Frag launcher](https://realtimevfx.com/t/stylized-frag-launcher-explosion-overwatch-inspiration-breakdown-posted/1894) | one busy blast | 18 layers in 6 groups, starts 2–3 pictures apart. The torn ring is one eroded texture; one texture returns at other scale and tint |
| [Mech missile hit](https://realtimevfx.com/t/mech-weapons-vfx-project/31868) | arms of fire, sparks, ring | one main quad, one flash quad, one ring quad, 1–5 arm quads stretched along their velocity, two spark emitters |
| [Discharge strike](https://realtimevfx.com/t/discharge-strike-vfx-breakdown/10878) | a bundle of bolts | one mesh of crossed strips along curves, texture scrolls along u, a random offset per strip |
| [Energy beam](https://realtimevfx.com/t/breakdown-stylized-energy-beam/21866) | body, core, fire, star | a cylinder with a scrolling, clipped texture; the core is the same mesh again, narrower; star = two quads |
| [Mesh trails](https://realtimevfx.com/t/vfx-basics-mesh-soulercoasters/1987) | something races along a curl | one curved strip with straight UV, clamped, offset −1 to +1 once |
| [Notes from League of Legends](https://realtimevfx.com/t/shannon-mcsheehan-lol-fx-knowledge-share/1133) | fire wave, laser, bubble, lines pulled to a centre | fire wave = three groups. Lines to the centre = one mesh with spiral UV. Laser = a few stacked strips with tiling textures |
| [Waterfall sketch](https://realtimevfx.com/t/filo-sketch-9-wip/3316), [waterfall in a game](https://realtimevfx.com/t/how-we-made-waterfall-in-season-a-letter-to-the-future/23420) | thousands of streams | two textures over five or six meshes, split by surface: body, foam layer, foot, splashes |
| [Fiery beam](https://realtimevfx.com/t/fiery-beam-effect-looking-for-advice/8683) | flames that wrap the hit | one cone mesh, two noises flowing against each other |
| [Tornado](https://realtimevfx.com/t/l-j-sketch-12/4677), [its meshes](https://realtimevfx.com/t/how-do-you-make-your-tonado-meshes/20420) | countless flying streaks | dark cone, lower ribbons, upper ribbons |
| [Muzzle flash](https://realtimevfx.com/t/wondering-how-good-muzzle-flashes-are-made/13540) | petals and a core | often one big front card is most of it, plus side cards of the same emitter |
| [Portal](https://realtimevfx.com/t/rodymuijrers-sketch-22/8663) | swirl, rim, depth | one disc with mirrored UV and a second UV for the rim, a dome behind for depth |
| [Rocket hit study](https://realtimevfx.com/t/overwatch-fx-pharah-rocket-study/758) | rolling fire in five colours, tearing ring | one grey flipbook with a gradient map, one still ring texture that is eroded |

Common to all of them: two to six materials, few drawings, and most of the life comes from **scroll, erosion, scale and a ramp**, not from more parts.
