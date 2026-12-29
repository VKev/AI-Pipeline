# What is one part

**Kind:** Knowledge. The ranges for `grains` are Experience, counted in the library of one game.

Read this before merging or splitting, every time. It decides **the smallest number of quads or meshes that draws this picture**.

Contents: [what a texture can hold](#what-a-texture-can-hold) · [what forces a second part](#what-forces-a-second-part) · [carriers](#nine-carriers) · [tell them apart](#tell-them-apart-on-the-picture) · [read the measurement](#read-the-measurement) · [look-alikes](#many-things-that-are-one-part) · [particles and masses](#particles-and-masses)

## What a texture can hold

Before writing a second part, ask whether the first one could have it painted in, or have the shader do it.

| Seen in the picture | One material does it with |
|---|---|
| many rays, needles, dots round one centre | all of them painted in one star texture, the card grows |
| bright core, orange body, dark red rim | one grey texture and a colour ramp |
| holes and torn edges that open with time | erosion: a threshold that climbs over the grey values or over a noise |
| strands that run along a band | a stretched noise that scrolls, times a mask that keeps the outline |
| thin bright lines and a broad soft body on one arc | two noises of different width, multiplied |
| a head that travels along a slash, a beam that shoots out | the texture offset goes from −1 to +1 once, clamped |
| soft halo round a sharp shape | the wide falloff of the same texture, or bloom |
| two regions that cool one after the other | a ramp with a second threshold |
| four different splashes, twelve needles in six colours | one atlas, a random cell per particle, one ramp |
| facets of a crystal that sparkle differently | one mesh whose faces point at different places of one texture |

## What forces a second part

Only these. Each one is something a texture on the same quad cannot do. Write them as `split: [[code, reason with the ID of the neighbour]]`.

| Code | It holds when | The test |
|---|---|---|
| `clock` | it is still there long after the rest has gone, or starts clearly later | more than 2.5× the life, or a start more than about 3 pictures apart. A few pictures of stagger inside one card is erosion |
| `motion` | another law: the body stays, the bits fly off and fall | the marks leave the outline of the first part and never come back |
| `shape` | another surface: floor, round an axis, standing, facing the eye | walk round it in your mind: do both keep their place on one surface? |
| `anchor` | another place | muzzle, target, floor, weapon |
| `colour` | it must cover what is behind while the other one adds light | dark smoke against glow. **Not** "one is orange, one is yellow" |
| `layer` | it lies in front of **and** behind another part | something else passes between them |
| `copy` | placed again on purpose, with a chosen angle or start | it goes into `reuse`. Never for a random spray |

`look`, `size`, and `colour` or `layer` without the test above are **weak**: they hold only when the pieces also move apart. If a weak reason is all there is, write `apart`: which texture, mask or ramp was tried in thought and what it could not do. `check` asks for it.

A part is also **the set of pixels that cool along one curve**. Read the same spot over the pictures, cream, orange, red, char. A rim that goes the same way a little earlier is the same part.

## Nine carriers

| `carrier` | One part made of | `copies` | `holds` | Typical |
|---|---|---|---|---|
| `card` | one quad, everything painted on it, grows, turns and dissolves as one | 1 | every mark on it | star flash with 20 rays, main blast, rune circle |
| `sheet` | one mesh that stays put, its texture slides under a mask | 1–3 | strands or noise, mask, what fades at the ends | slash, beam body, ring wave, waterfall, whirl |
| `cluster` | a few quads with one small bunch on each, turned and scaled differently | 2–12 | 3–6 marks per card | crown of spikes, tufts of smoke, side flames of a muzzle |
| `grains` | many particles, own path and age | 6–200 | one mark, or an atlas with one mark per cell | sparks that arc and fall, embers, dust |
| `trail` | a strip made of the path something flew | 1 per mover | the look along its length | tail of a shot |
| `solid` | a body with thickness that hides what is behind | any | faces, rim | rocks, ice, projectiles |
| `light` | only light, no drawing | 1–3 | nothing, `light` instead | halo, light on the floor, its image in a wet floor |
| `warp` | nothing visible, it bends the picture behind it | 1–3 | nothing, `warp` instead | heat, shock ring, glass, shield, portal |
| `screen` | an effect on the finished frame that somebody boxed | leave out | nothing | white cover, streak across the lens |

The last three draw nothing of their own: [light-and-surfaces.md](light-and-surfaces.md), [screen-and-warp.md](screen-and-warp.md). When two of the others fit, take the one with fewer copies. A bunch of marks per card is the usual middle way: low count, still some depth.

## Tell them apart on the picture

Take two neighbouring pictures and look at the marks **and** at the outline that holds them.

1. **Does the outline move?** No, and the marks inside run along it, are born at one end and vanish at the other: `sheet`.
2. **Do the marks keep their arrangement?** Same neighbours, same angles, only bigger, turned or shifted. Then look at **one single mark**: it grew by the same factor as the bunch: `card`. The gaps grew and the mark kept its size: `grains`.
3. **Does the same small bunch come back at other angles?** `cluster`. Count the bunches, not the marks.
4. **Do they fall, curve, brake each at its own rate, or die one by one?** `grains`.
5. **Is it over in one to three pictures?** Whatever appears together, shares a centre and disappears together is a `card` until a picture shows otherwise.

"It changes every frame" has two answers: one card that plays a flipbook, or several layers on different clocks. [layers.md](layers.md) tells them apart.

## Read the measurement

| `one.py` says | It measured | Do |
|---|---|---|
| `one card` | one scale, turn and shift carries every mark, and the marks grow with it | `card`, or `cluster` when the bunch repeats elsewhere |
| `one mesh, sliding texture` | the outline overlaps itself from first to last picture while the pattern inside runs one way | `sheet` |
| `separate pieces` | marks go their own ways, or gaps grow and marks do not | `grains` |
| `stands still` | neither moves, only brightness changes | `card` or `sheet`, by the surface it lies on |
| `not enough evidence` | fewer than four marks in two pictures, pictures too far apart, or layers over each other | the five questions above, `confidence` medium or low |

On the `sheet` picture the fourth column lays the earlier picture over the later one after the found move: white where they agree, red and cyan where they do not. `scroll` draws a stretched image: slanted stripes are a sliding texture, upright ones stand still. It cannot know loose pictures that are not neighbours in time, a camera that moves (take that out first, `../vfx-bbox/scripts/steady.py`), and flashes that last one picture.

## Many things that are one part

| Looks like | Usually is |
|---|---|
| a slash of edge, strands, gaps, glow | one ring or arc mesh, two noises times a mask, a ramp. The strands never leave the arc. A second part is only what does |
| a star flash with thick rays, thin rays and dots | one card |
| a crown of thirty spikes | five cards with three to five spikes each |
| a flower of flame whose tongues start one after the other | one `cluster`, one tongue per card |
| a bundle of lightning | one mesh with several strips, each shifted along the texture so that they fire at different moments |
| streaks that gather into a point | one curved strip, spawned many times with random turn and scale |
| a muzzle flash with side flames | one emitter, a front card and four side cards from one atlas |
| concentric rings that open together, ornaments round a ring | one textured ring. Rings that overtake each other are two copies |
| a tornado of a thousand streaks | two or three cones or ribbons with sliding textures |
| a shock ring that tears into pieces | one ring texture that is eroded, not a set of arcs |
| a beam with rim, body, strands, bright knots | one or two tubes with rich sliding textures. The core is the same mesh again with a narrower mask. Own parts only for what leaves the tube, or passes in front of and behind the core |

And one box that is two parts: fire and the smoke that outlives it · a spike on its root and the chip that flies off · a spark and its smoke tail · burst sparks and the embers that drift later · a flat ring on the floor and the vapour that stands on it · light on the floor and the halo in the air.

A stylized beam, ring or flash that comes out flat needs **more in its texture, not more parts**.

## Particles and masses

Marks that really fly apart (`grains`) stay one part while one emitter with random ranges could draw all of them. In finished effects three quarters of such parts stay under 2.4× between the smallest and the largest size and 2.9× between speeds, and keep one hue. Count and direction are never a reason.

**Same material is not same shape.** Five wisps that a viewer can tell apart are five drawings. They may share a part only when `shapes` lists every silhouette. "Same smoke, other direction" is how five wisps become one feather pasted fifty times.

| Mass | Split | Keep together |
|---|---|---|
| smoke, vapour | rooted wisp / free veil / haze on the floor / dust inside | wisps of one root, with their `shapes` |
| ice or stone on a body | outer blocks / pane net with its rim / things that hang | rim and panes, or their lines will not meet |
| ground | plate / blocks that stand on it / vapour above it | plate and its ridges: ridges drawn alone read as lightning |
| thrown water, foam | bursts at another moment or place / foam that sits on the band | pieces of one burst, whatever their size |
| swirl | arms / loose motes / centre | all arms: their number is the shape |
