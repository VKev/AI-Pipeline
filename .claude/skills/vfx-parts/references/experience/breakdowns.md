# Experience: what finished effects were built from

**Kind:** Experience. **Source:** breakdowns published by their authors, read in full, and the library of one game (367 effects, 2,437 parts).

**Read this when** judging a part count, or when so few parts seem impossible. Use it as a sense of scale. What the pictures of the effect at hand show decides.

## Published breakdowns

| Effect | Looks like | Built as |
|---|---|---|
| [Venom Slash](https://realtimevfx.com/t/venom-slash-breakdown-of-the-effect-included/18903) | a head, a body with strands, gaps, green glow, drops along the blade and on the floor | **2 parts.** One still ring mesh: mask × two noises, only the scroll of one noise makes the swing, colour from a ramp. One splash emitter: four drawings picked at random, on the arc and on the floor |
| [Magic explosion spell](https://realtimevfx.com/t/magic-explosion-spell-breakdown/19039) | dozens of streaks drawn in, a star with many rays | streaks: one swirl strip spawned with random turn and scale. Blast: two billboards, a star with all rays painted in and a flare, plus sparks |
| [Crystal Rose Aurelion](https://realtimevfx.com/t/crystal-rose-aurelion-fan-art-breakdown/31934) | a crown of dozens of spikes, an ornamented ring, a beam with ribbons and shards | crown: about five quads with a bunch of spikes each. One textured ring. Beam: five long pieces with panning textures. Shards: one mesh, faces shifted over one texture |
| [Frag launcher](https://realtimevfx.com/t/stylized-frag-launcher-explosion-overwatch-inspiration-breakdown-posted/1894) | one busy blast | 18 layers in 6 groups, starts 2–3 pictures apart. The torn ring is one eroded texture |
| [Mech missile hit](https://realtimevfx.com/t/mech-weapons-vfx-project/31868) | arms of fire, sparks, ring | one main quad, one flash quad, one ring quad, 1–5 arm quads stretched along their velocity, two spark emitters |
| [Discharge strike](https://realtimevfx.com/t/discharge-strike-vfx-breakdown/10878) | a bundle of bolts | one mesh of crossed strips, texture scrolls along u, a random offset per strip |
| [Energy beam](https://realtimevfx.com/t/breakdown-stylized-energy-beam/21866) | body, core, fire, star | a cylinder with a scrolling, clipped texture, the same mesh again, narrower, as core, two quads for the star |
| [Mesh trails](https://realtimevfx.com/t/vfx-basics-mesh-soulercoasters/1987) | something races along a curl | one curved strip with straight UV, clamped, offset −1 to +1 once |
| [Notes from League of Legends](https://realtimevfx.com/t/shannon-mcsheehan-lol-fx-knowledge-share/1133) | lines pulled to a centre, laser | lines: one mesh with spiral UV. Laser: a few stacked strips with tiling textures |
| [Waterfall in a game](https://realtimevfx.com/t/how-we-made-waterfall-in-season-a-letter-to-the-future/23420) | thousands of streams | two textures over five or six meshes, split by surface: body, foam layer, foot, splashes |
| [Fiery beam](https://realtimevfx.com/t/fiery-beam-effect-looking-for-advice/8683) | flames that wrap the hit | one cone mesh, two noises flowing against each other |
| [Tornado meshes](https://realtimevfx.com/t/how-do-you-make-your-tonado-meshes/20420) | countless flying streaks | dark cone, lower ribbons, upper ribbons |
| [Muzzle flash](https://realtimevfx.com/t/wondering-how-good-muzzle-flashes-are-made/13540) | petals and a core | one big front card is most of it, plus side cards of the same emitter |
| [Portal](https://realtimevfx.com/t/rodymuijrers-sketch-22/8663) | swirl, rim, depth | one disc with mirrored UV and a second UV for the rim, a dome behind for depth |
| [Rocket hit study](https://realtimevfx.com/t/overwatch-fx-pharah-rocket-study/758) | rolling fire in five colours, tearing ring | one grey flipbook with a gradient map, one still ring texture that is eroded |

Common to all: two to six materials, few drawings, and most of the life comes from **scroll, erosion, scale and a ramp**, not from more parts.

## Counts in one game's library

| Kind of effect | Parts, middle half |
|---|---|
| projectile | 2–5 |
| slash, normal attack | 3–7 |
| aura, weapon loop | 3–7 |
| hit | 4–9 |
| muzzle | 5–7 |
| explosion | 11–16 |
| ground area | 8–19 |

A reference that shows muzzle, projectile and impact together holds several of these. Two thirds of all parts draw **a single quad or mesh** with everything painted on it. Flashes live 0.03–0.2 s, bodies 0.2–0.7 s, residue longer. Additive blend is used by half of the glows, a tenth of the flashes, and almost never by fire and sparks.
