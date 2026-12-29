# From one effect to components, from components to details

**Kind:** Method.

Read this first, before editing the draft: it covers components, their inventory, own part or painted, heroes, joins and stacking. Do it before grouping single particles. An effect with several attachment points that is split in one go ends up shallow everywhere, and the mistakes of one place hide behind the next.

## 1. Big components

A component is something **a player can name** and that **hangs on one place**. Three to seven are normal. One beam attack:

| Id | Component | Centre | Axis | Job |
|---|---|---|---|---|
| CHG | gathering at the staff | staff tip | shot direction | warns, builds tension |
| MUZ | muzzle while firing | staff tip | shot direction | the release, root of the beam |
| BEM | beam | middle of the line | shot direction | joins both fighters, carries the flow |
| HIT | impact on the enemy | hit point | against the shot | destruction |
| GND | reaction of the ground | enemy's feet | up | ties the effect to the floor |

- Two things that hang on two places never share a component. Same place, other moment and other job (gathering, then release) is also two components.
- Under 3 parts: merge into the nearest one. Over 14 parts: look again, it usually does two jobs.
- The component IDs written here are the components of the Motion step: it refuses other ones. Include what has no box of its own, such as light on the floor.
- A small effect with one attachment point (one hit, one slash) is one component. Still write it down.

Each component becomes one entry of `groups`. Its `why` says where it hangs and what job it does. The later steps and vfx-creator go through the effect component by component under these IDs, and the page shows one step at a time for the chosen one.

## 2. Inventory of one component

Take the tracks of the BBox step that carry `in` and `look`, then walk the enlarged picture (tiles at 4×, 20% overlap) with this list. "Not there" is a fine answer, not looking is not.

outer edge · colour masses inside · dark gaps with a shape · core and its thick and thin places · bright knots where strokes cross · electricity, **one line per kind** (thick bolt, bent bolt, hairline, forked root), each with root, body, kink, branch, tip · energy rays: thorn, soft ray, silk ray · curls, engraved lines · single strands of a ring, loose ends, broken arcs · flecks, ticks, dots · both ends of a long shape · haze, dust, light on the surroundings

For matter, not energy, walk this list as well:

smoke and vapour: each wisp by silhouette, its root on the source, overlapping films, holes, torn tip, flakes inside, haze between wisps · ice, stone, armour: outline against the body, panes, rim, joints, clear and frosted windows, shelves, bare patches · things that hang or grow: groups, longest and shortest, bare stretches, root · ground: plate, ridges, branches, grain, outer edge on every side, how it climbs onto the body · props that hold the effect: staff head, claw, hand, their light and shadow side

Every line of the inventory needs one home: its own part, `painted` on the part that carries it, or `exclude` with the reason. A hand painted beam has 15 to 25 lines. Under 8 lines for the main component means only the containers were counted.

## 3. Own part or drawn into the carrier

The inventory counts what is visible. The part list counts quads and meshes. Fifteen lines of inventory often end as three parts, because one texture holds many of them: [one-part.md](one-part.md). Start in the right column and move a line to the left only when its test is met.

| Own part | Drawn into the carrier (`painted`) |
|---|---|
| moves, flickers or dies by its own clock | only slides along with the carrier |
| crosses the outline of the carrier | stays inside the outline |
| glows on its own, or covers what is behind | same light as the carrier |
| it lies on another surface: floor, around an axis, facing the eye | same surface as the carrier |

## 4. Hero shapes, joins and stacking

- **Hero.** Close your eyes after ten seconds with the picture. What you still see (the wisps, the pane net, the frost plate, the spiral, the claw with the crystal) is a hero: `"hero": true`. A hero gets its own drawing, a trial drawing next to the reference, and a look from five angles in the later steps. Three to eight per effect. Dots are never heroes.
- **Joins.** Splitting cuts things that belong together. Write `joins` on both sides: `{"to": "P57", "how": "root melts into the rim, same light, no gap"}`. Copy them from the BBox families.
- **Stack.** Several parts on one object (the shell on the body, the plate under the blocks) need a map on the group: `"stack": [{"name": "Vỏ băng", "layers": ["P56", "P57", "P60"], "how": "Sương trong lòng ô ở sau, viền ở giữa, khe tối nằm đúng giữa viền"}]`, back to front. Without it each part is drawn alone and their lines miss each other.

Two stroke families never share a line, a part or a drawing, even when both are called lightning.

## 5. New, or used again

Before a component gets its own inventory, ask whether an earlier one already is this component at another place, angle, size or moment. Then it needs a placement, not a second analysis. Signs and levels: [reuse.md](reuse.md).
