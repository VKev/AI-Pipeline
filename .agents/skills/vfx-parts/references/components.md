# Components, heroes, joins

**Kind:** Method.

Read this in step 2, before grouping single particles, and again in step 5 for heroes, joins and stacks. An effect with several attachment points that is split in one go ends up shallow everywhere, and the mistakes of one place hide behind the next.

## Big components

A component is something **a player can name** and that **hangs on one place**. Three to seven are normal. One beam attack:

| Id | Component | Centre | Axis | Job |
|---|---|---|---|---|
| CHG | gathering at the staff | staff tip | shot direction | warns, builds tension |
| MUZ | muzzle while firing | staff tip | shot direction | the release, root of the beam |
| BEM | beam | middle of the line | shot direction | joins both fighters, carries the flow |
| HIT | impact on the enemy | hit point | against the shot | destruction |
| GND | reaction of the ground | enemy's feet | up | ties the effect to the floor |

- Two places never share a component. Same place, other moment and other job (gathering, then release) is also two.
- A small effect with one attachment point, one hit or one slash, is one component. Still write it down.
- Over 14 parts it usually does two jobs. Under 3 parts next to larger neighbours, ask whether it belongs to one of them.
- Include what has no box of its own, such as light on the floor.
- Each becomes one entry of `groups`, with a `why` that says where it hangs and what job it does. All later steps go through the effect under these IDs.

## Inventory of one component

Take the tracks that carry `in` and `look`, then walk the enlarged picture with the list of the BBox step, [inside-big-shapes.md](../../vfx-bbox/references/inside-big-shapes.md). It counts what is **visible**, the part list counts quads and meshes: fifteen lines of inventory often end as three parts. Start with `painted`, move a line to its own part only when its test is met:

| Own part | Drawn into the carrier (`painted`) |
|---|---|
| moves, flickers or dies by its own clock | slides along with the carrier |
| crosses the outline of the carrier | stays inside the outline |
| covers what is behind while the carrier adds light | same light as the carrier |
| lies on another surface: floor, round an axis, facing the eye | same surface |

## Heroes, joins and stacks

- **`hero`.** Close your eyes after ten seconds with the picture. What you still see, the wisps, the pane net, the spiral, the claw with the crystal, is a hero. It gets its own drawing, a trial next to the reference and a look from all sides in the later steps. Three to eight per effect. Dots are never heroes.
- **`stages`**, for a hero that lives through three pictures or more: `{"birth": …, "peak": …, "fade": …}`, the silhouette at each moment, what is in front of it and what shows through. A white dome at birth and a torn shell four pictures later are two drawings, and one bright picture does not tell.
- **`joins`.** Splitting cuts things that belong together. Write on both sides where they must meet again: `{"to": "P57", "how": "root melts into the rim, same light, no gap"}`. Copy them from the BBox families.
- **`stack`**, on the group, when several parts sit on one object: `[{"name": "Ice shell", "layers": ["P56", "P57", "P60"], "how": "frost behind the panes, rim in the middle, dark gap exactly in the middle of the rim"}]`, back to front. Without it each part is drawn alone and their lines miss each other.
