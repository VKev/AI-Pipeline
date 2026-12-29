# Choose the form of a part

**Kind:** Knowledge. Turning a texture with `turn.py` and straightening a volume are Method.

Read this in step 3, for `form`, `bake` and the place of every part. Parameters, weak angles and engine names of each form: [geometry.md](geometry.md). UV: [uv.md](uv.md).

Contents: [turn the drawing first](#turn-the-drawing-first) · [facing or fixed](#facing-or-fixed) · [four rungs of round](#four-rungs-of-round) · [six questions](#six-questions) · [common mistakes](#common-mistakes) · [read a volume off a picture](#read-a-volume-off-a-picture) · [place](#place)

Most good looking VFX is **a 3D path and a 3D place with surfaces that face the camera**. Solids and meshes are for the cases where turning has to change the shape.

## Turn the drawing first

A quad that faces the camera shows **exactly one picture, from every side**. It is right only when the real thing looks the same from every side. Look at what will be drawn in the cell and ask: *when I walk behind it, is this drawing still true?* The answer goes into `bake`:

| `bake` | The cell holds | After turning | Choose |
|---|---|---|---|
| `round` | round puff, glow, dot, no up, down, left or right | still true | `sprite` |
| `axis` | a long straight shape | true, if its long axis is locked to a real direction | `streak`, `spike`, `upright`, `strip` |
| `bend` | crescent, hook, tail drawn with its bend | **wrong**: it bends to the same side of the screen seen from behind | draw it **straight**, let the path bend: `band`, `arc`, thin `strip` |
| `tail` | a cluster heavy at one end, swept to one side | **wrong**: the tail points against the wind | split: the round head is a `sprite`, the tail a `band` or `streak` |
| `view` | a ring drawn as an ellipse, the top of a disc, a cast shadow | **wrong**: perspective of one view | `ring`, `disc`, `ground`: the camera flattens them |
| `wrap` | a shape that wraps a body or feet | **wrong**: its far half is never hidden | `band`, `vortex`, `tube`, `helix` |
| `contact` | a base resting on the floor | **wrong from above**: it stands up | `ground`, `band` with `lean` 0–25 |

`check` stops at a "wrong" row on a facing quad. With a drawing at hand measure it:

```sh
python scripts/turn.py SCRATCH/dust.png --grid 4,8 --out SCRATCH/turn.png     # as sprite, set on a ring and seen from five angles
python scripts/turn.py SCRATCH/wind.png --grid 1,2 --form strip               # a strip may only be straight
```

Round drawings stay a ring of dust in all five pictures. Drawings with a tail wag it to **one** side of the screen: the most common fault of dust round a whirl or a stomp.

## Facing or fixed

The section above asks about the drawing, this one about the real thing. Both kinds stand side by side in one effect, the band fixed and its foam facing, so decide **per part**. Other views of the reference settle it:

| Kind | From another view | Usually |
|---|---|---|
| faces the camera (`sprite`) | its width in metres is **the same from every view**, also from the edge | things with volume, or light: glow, flash, puff, thin film, dot |
| long axis locked (`streak`, `spike`, `strip`) | gets shorter as its axis points at the eye, keeps its width | pieces with a direction: thrown foam, drops, rays, hairlines, a blade of energy held in the hand |
| lies in a plane (`arc`, `ring`, `ground`) | laid out flat (`views.py flat`) it is one shape from every view, a line on edge | body of a band, magic circle, ground mark |
| fixed, leaning out of the plane (`band`) | still wide from the edge, near side unlike far side | wall of dust, rim of a funnel, sash round a body |
| real volume (`solid`, `tube`, `shell`) | light and dark side change places | rock, ice, shell |

Settle the **place** first (`views.py depth`): with a wrong depth every kind of facing is wrong by the same amount. A first build exists: `python ../vfx-creator/scripts/angles.py turn` tries each kind on the page and scores it against all views at once.

With one view use the last column, write `confidence: "medium"`, and judge the turned build: something with volume that vanishes at an angle was wrongly fixed, something flat that is wide from everywhere was wrongly turned to the eye.

A wide strip facing the camera **splays into spikes** where its path folds towards the eye. A band with a texture and clear edges wider than 15 % of the radius it wraps stays fixed. Only glows and faint films may be wide and turn.

## Four rungs of round

"A round thing around a core" can be made in four ways that look the same in the reference view and differ only when turned. **No measurement from one camera tells them apart**, so start at the bottom and climb only with evidence.

| Rung | Form | Turned | Choose it when |
|---|---|---|---|
| flat card | `sprite` | the same picture | glow, flash, dot: no structure |
| **layered card** | `card`: 2–3 quads facing the eye around one centre, each with its `bias` | the same cluster, the layers slide over each other | torn and structured, different on every frame: burst shell, electric net, sheaf of spikes, bolts round a core |
| **false sphere** | `bulge`: a shallow dome whose belly always faces the eye | round, pattern curved and crowded at the rim | shining ball, bubble with a thick rim; nobody sees its back |
| real sphere | `dome` | another side, the far half shows | shield, covering dome. Needs `proof` |

Signs of a facing card: outline **open** or different on every frame; bright patches that do not thin out at the rim; a pattern that never slides along a curve; no far half; the thing in the centre is not covered by a near half. Two signs mean `card`. Taken for a real sphere it still matches the reference view and turns into **a crumpled ball**.

An axis locked quad vanishes along its axis. For a main shape add a `disc` across the axis that shows only when the eye is nearly in line with it, or use `flower`, which has a front plane, or `cone` when the flame opens evenly around the axis.

## Six questions

First: **does the reference show something countable**, arms, wisps, panes, icicles? The form has to keep that number, direction and emptiness, and only then add depth.

Go down the list and stop at the first "yes".

| # | Ask | Then |
|---|---|---|
| 1 | Do its light and dark side change places as it turns, and does it hide what is behind? | `solid`. The player can name it (sword, ice flower): `prop` |
| 2 | Is it stuck to a surface? | floor: `ground`. Standing around feet: `wall`. Round body: `tube` or `dome` close to it |
| 3 | Does it wrap an axis or a person, **with its inside visible**? | flat pattern: `ring`, `disc`. Whirl with arms: `vortex`. Panes on a body: `shell`. Smooth: `tube`, one end wider `cone`, round `dome` (with `proof`). Wound: `helix`. Weapon trail: `arc` |
| 4 | Does it go from here to there, or bend in space? | thin: `strip`. Wider than 15 % of the radius it wraps: `band`. Left behind by something that flies: `trail` |
| 5 | Has it a root and a tip? | grows from a point: `spike`. Pulled along its flight: `streak`. Always upright: `upright`. Wisp with its root on the source: `plume` |
| 6 | The rest | `round` drawing: `sprite`, several quads scattered in 3D. Structured cluster round a point: `card` |

Besides: `painted` when the detail only drifts with its carrier, `screen` when it is light on the scene, shake or a flash of the whole picture. `cross` and `flower` replace `spike`, `streak`, `upright` when a main shape has to stand still in space: `cross` when nobody looks along the axis, `flower` when somebody does.

## Common mistakes

| Thing | Often chosen | Better |
|---|---|---|
| beam body | a tube | `strip` is enough, a round column looks the same from every side. Two or three wound strips make it round. `tube` when the camera gets inside or looks along it |
| muzzle fire, jet | one `sprite` or `streak` | `flower` |
| wind funnel, fire cone, dust thrown up | many `strip` | `cone` in two layers sliding against each other, a few `band` outside |
| a pattern running along something that stands still | many `streak` in a row | one mesh with `uv.scroll` |
| exploding smoke, fire cluster | `dome`, a ball | several scattered `sprite`. A shell reads as a bubble |
| torn burst, electric shell, lightning net | `dome`, because its rim looks round from any height | `card`. A card is round from any height too, so that proves nothing |
| stream of smoke, cold vapour | round `sprite` all around | `plume`: 2–3 films with one root on the surface, each stream its own shape |
| gathering drawn as a spiral | strips all over a sphere | `vortex` with the counted arms, funnel 0.3–0.6 of the radius deep |
| band of a slash | a curved surface through points with guessed depths | `arc`, a **flat** sector with a constant outer radius: [weapon-swing.md](weapon-swing.md) |
| ice or stone shell | a smooth tube with a texture | `shell`: uneven thickness, ridges, gaps |
| wind round a body, dust on the floor, cloud rim | wide `strip`, `sprite` with a drawn crescent | `band`: `lean` 0–25 for floor dust, 60–80 for wind round a body, over 90 against a funnel wall; `curl` 40–170 |
| glow of a long thing | one round `sprite` each | rim light in its own shader. Round glows break into dots when turned |
| glow of a flat band or slash | in the plane of the band | `strip` facing the camera along the same path, or it vanishes on edge |
| ring round a beam | `sprite` | `ring` with `axis` along the beam |
| wave, puddle of light, crack, sign on the ground | a floating `ring`, an added standing card | `ground` at y = 0 and nothing else. From low down it is flat, and that is right |
| rays, fire or smoke standing on a floor ring | one card with the far half of the ring | two parts: `ground` for the ring, upright quads with their feet on the floor |
| lightning | a solid, a bent strip | `spike`: the whole bolt painted in one cell, from a 3D root to a 3D tip. Several round a core: one `card`. In a cell narrower than about 40 px branches and glow are lost |
| ball of energy | a solid sphere | one `sprite` with a rim and two or three `strip` wound round it |
| fire on a body | one large card | many small `upright` on its surface |
| small far chips of ice | `solid` for all | larger than a hand `solid`, smaller `sprite` or `streak` |

## Read a volume off a picture

| Volume | Signs | Often misread as |
|---|---|---|
| cylinder | two straight edges that converge exactly as perspective demands | cone, spindle |
| cone, funnel | straight edges that converge faster than perspective, or against it | cylinder |
| sphere | curved outline, **closed and the same all its life**, pattern crowded at the rim, far half seen through the near one | a card that faces the camera (very often), a disc |
| ring round an axis | ellipse, its flatness gives the tilt of the axis | a ring that faces the camera |
| band along a curve | width changes with its twist, it turns over somewhere | a flat stroke |
| cloud | lobes that cover each other, no common edge | one card |

Straighten a long volume and take the perspective out before deciding. `--depth` is the distance of both ends in metres, from `space`. Parallel edges are a cylinder:

```sh
python ../vfx-creator/scripts/look.py straight ref.png 660,520 1225,365 --depth 4.8,10.7 --out SCRATCH/straight.png
```

The reference may draw a volume wrongly, a perfect circle round a beam that flies sideways, a cloud on one plane. Choose the form that is right by meaning and say in `note` how the drawing differs.

## Place

- **On its anchor or on the axis of its force, `offset` is nearly always `[0, 0, 0]`.** Glow, ring, flash and beam body with one centre are written at one place. Three faults match the reference perfectly and leave the axis when turned:
  - **A card pushed along the view of the reference to separate layers.** The order of layers is `bias`, which follows the eye that is looking.
  - **A card moved to the centre of its box.** The box is off because something covers, cuts or lengthens it. It truly stands elsewhere: `aside`.
  - **An anchor moved back along its own line of sight.** What stands behind the target lies further along the **force**. Then project it and see whether it fits.
- **Loose pieces** round a point fill a sphere or a cone, at least 30 % as deep as wide. Structured shapes (whirl, ring, floor plate, shell) keep their structure and only gain depth.
- **Adding pieces on the far side keeps the density and rhythm of the reference.** Three clusters on the near half make five or six all round, still uneven, still with gaps. Evenly spread they become a comb. Write how into `rhythm`.
- **Depth on the floor is not the ratio of the box.** A low camera flattens the floor three or four times. Use the numbers `check` prints for `foot`.
- A cluster that needs thickness scatters its copies round the anchor in all directions (`count`, `spread`), not in a row along the view.
- A glow that faces the camera is round, both numbers of `size` equal, even when its box is flat.
- A flash on a solid sits on its **surface**. Two or three rings shifted along the axis have thickness.
