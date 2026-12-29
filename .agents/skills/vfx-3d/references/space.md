# The `space` section: keys

**Kind:** Method (keys of the plan).

Read this in step 2, when writing `space`. Which force, which reaction and which curve is decided first, in [physics.md](physics.md): the vectors decide the components, not the other way round.

Contents: [example](#example) · [camera](#camera) · [anchors](#anchors) · [vectors](#vectors) · [solids](#solids) · [lights](#lights) · [components](#components) · [ref or remake](#ref-or-remake) · [laws](#laws) · [time](#time) · [emitter keys](#emitter-keys) · [`fly`](#fly-measured-particles-that-obey-a-force) · [`kick`](#kick-recoil-of-what-is-mounted) · [`small`, `winds`, `forces`](#small-winds-forces)

## Example

```json
"space": {
  "clock": "seconds", "fps": 12,
  "camera": {"horizon_y": 375, "vfov": 33, "person": [812, 455, 1.75], "why": "Horizon from the floor edges, the mage is 1.75 m tall."},
  "origin": "HIT",
  "vectors": [
    {"id": "F0", "main": 1, "kind": "push", "name": "Beam into the chest", "at": "MUZ", "to": "HIT", "time": [2.5, 5.5], "peaks": [2.5], "strength": 10, "why": "Longest straight mass on the picture."},
    {"id": "F1", "kind": "pull", "name": "Gathering at the staff", "at": "MUZ", "of": "F0", "time": [0.1, 2.4], "strength": 4, "why": "Feeds the beam."},
    {"id": "F3", "kind": "hit", "name": "Thrown back by the body", "of": "F0", "on": "BODY", "time": [2.67, 5.7], "peaks": [2.67], "strength": 8, "why": "Hard body."}],
  "solids": [
    {"id": "BODY", "name": "Monster", "shape": "capsule", "at": [0, 0, 0], "height": 2.5, "radius": 0.55, "matter": "hard", "hold": "heavy", "gives": ["stop", "splash"], "why": "Matter comes back from here."}],
  "anchors": {
    "MUZ": {"px": [700, 512], "depth": 5.4, "why": "Staff head, same depth as the mage."},
    "HIT": {"px": [1224, 365], "ground_y": 560, "why": "Chest, feet at y = 560."}
  },
  "components": [
    {"id": "CHG", "name": "Gathering at the staff", "force": ["F1"], "anchor": "MUZ", "toward": "HIT", "members": ["R*", "X1"], "mode": "remake", "keep": "the bright motes and their size",
     "why": "The reference draws the bands on one plane, behind the staff only. Rebuilt as a stream from all sides.",
     "emitters": [
       {"id": "ribbon", "law": "converge", "shape": "ribbon", "count": 26, "time": [0.1, 1.4], "life": [0.8, 1.1], "radius": 1.6, "core": 0.07, "turn": 45, "size": 0.05, "like": ["R1", "R2"]},
       {"id": "core", "law": "ball", "radius": 0.2, "time": [0.1, 0.1], "life": 2.4}]},
    {"id": "BEM", "name": "Beam", "force": ["F0"], "anchor": "MUZ", "toward": "HIT", "members": ["B*"], "law": "along", "why": ""},
    {"id": "HIT", "name": "Impact", "force": ["F3"], "anchor": "HIT", "axis": [-0.5, 0, 0.85], "cone": 110, "members": ["*"], "why": ""}],
  "tracks": {"D07": {"law": "ground"}, "SW": {"normal": "axis"}}
}
```

## camera

- `horizon_y`: pixel row of the horizon. Extend two parallel floor edges until they meet, or take the row where a flat floor fades out. It may lie outside the picture: a camera that looks down 28° has a negative one.
- `person`: `[foot_y, head_y, metres]` of an upright figure on the floor, or `height_m`. `person` ignores the tilt, so from high above use `height_m`.
- `vfov` or `focal_px`. With no evidence use 30–40° and say so.

## anchors

One per attachment point: muzzle, impact, body, foot. `px` with `ground_y` (pixel row of the floor directly below) gives a real depth. `depth` in metres is for a floor that is not visible.

**A guessed `depth` is the usual cause of an effect that is right in the reference and off to one side from everywhere else**: a point can slide along its own line of sight and the picture does not change. Choose the depth by what the point belongs to. On the path of the shot it lies on that path. Behind the target it lies further **along the force**, never along the view. `check` finds the depth that puts the point on the force and stops when a much better one exists. A real exception gets `aside` with the reason.

The impact anchor lies on the **surface** the shot meets. `origin` names the anchor whose floor point becomes x = z = 0, normally the contact. Coordinates typed by hand, `[x, y, z]`, are measured from there: name an anchor instead wherever you can.

## vectors

The overall forces, the main one first: [physics.md](physics.md#1-the-overall-vectors). Optional `field: {"radius": metres}` says how far a force is felt. A component lists the ones that move it in `force`, an emitter or a `tracks.ID` may name another.

## solids

Which ones, and what they give back: [physics.md](physics.md#2-the-hard-things).

- `shape`: `plane` (`at`, `normal`, up by default), `capsule` (`at`, `height`, `radius` when it stands on the floor, or `from`, `to`, `radius` for a staff), `sphere` (`at`, `radius`), `box` (`at`, `size` as width, height, depth, `yaw`). Positions take an anchor or `[x, y, z]`, `offset` moves the shape.
- Required: `matter` (`hard`, `brittle`, `soft`), `hold` (`fixed`, `heavy`, `held`, `loose`), `gives` (`recoil`, `splash`, `spread`, `bounce`, `knock`, `stop`, `crack`), `why`.
- `jolt`: `[{"time": 2.67, "dist": 0.05, "settle": 0.3}]`, how far a hit moves it. `shows`: the components that draw the cracks. `bounce` and `slip` override what `matter` gives to loose pieces.
- A simple shape is enough. `vfx-creator` uses the same ones as stand-ins for the figures.
- `material`: ID from `materials` of the Part step. It brings the `finish` (matte, satin, gloss, wet, metal, translucent), which says how light answers on this solid.

## lights

One lamp per **source**, not per bright patch. On the picture light on a floor is a patch, in space it is a lamp above a surface, and the patch then follows by itself from every angle.

```json
"lights": [{"id": "L1", "name": "Orb at the staff", "from": ["PT01", "PT02"], "at": "MUZ", "offset": [0, 0, 0], "to": "HIT", "reach": 1.2, "why": "Pool under the staff, half as bright 1.2 m away."}]
```

| Key | Meaning |
|---|---|
| `from` | IDs of the drawn parts that shine. A `cast` or `mirror` part finds its lamp when one of its own `light.from` is in here |
| `at`, `offset` | anchor or `[x, y, z]`: where the source stands, not where the patch lies |
| `to` | makes the lamp a line: beam, blade, lightning |
| `reach` | metres along the surface, from the point nearest to the lamp to where the light has fallen to half. A point lamp at height h over a floor gives about 0.77 h |

The clock is the one of the source. What `check` compares, and what a line means:

- **cast**: the surface point nearest to the lamp has to fall on the box of the patch. Beside it: height or depth of the lamp is off, or another part shines there.
- **mirror**: the image of the lamp stands as far below the surface as the lamp stands above it. Satin smears it into a streak towards the camera, gloss and wet keep its outline.
- **Pool much narrower than its height allows**: the lamp hangs lower, or this is a drawn mark on the floor and no light. Go back to the Part step.
- **A lamp that lights nothing** although floor or people stand close: either they really stay dark, or the Part step missed that light.

## components

The components of the Part step, under the same IDs. Two attachment points are never one component.

- `members`: IDs, patterns such as `R*`, or `type:Spark`. Exact IDs win, then the first component that matches. Every track needs an owner.
- `toward` (another anchor) or `axis` gives the direction. `cone` is the half angle around it, 180 is all around.

## ref or remake

`mode: "ref"` keeps the measured path on the screen and adds depth. `mode: "remake"` builds the emitters and leaves the measured paths in the picture. Boxes never say how far away something was, and a drawn or generated picture can also be wrong about direction. Its **look** is kept (what exists, silhouette, line, relative size, attachment, the strongest moment). Its **motion** may change where that makes the effect better in 3D (depth, path, which way a ring faces, number and timing of particles): say what and why.

Ask of every component. "Yes" says **what** to rebuild, take the smallest change that answers it:

1. **Flat?** All of it lies on one plane facing the camera although it happens in a volume. A spiral, a magic circle, a shock ring and a frost plate **are** dishes: they get depth, they are not blown up into a ball.
2. **Contradicts its meaning?** A gathering that moves outwards, sparks that fall back into the impact.
3. **Impossible from another side?** A perfect circle round a shot that travels sideways.
4. **Too little evidence?** Two or three pictures with nothing matched between them: a measured path from that is noise.
5. **Dull?** Everything moves the same way at the same time.

`remake` is for a path that is wrong as a whole. Write in `keep` which structure survives: **what can be counted or traced in the picture, arms, wisps, panes, keeps its number, direction and proportion. Depth is added to it, never in place of it.** Three broad arms replaced by thirty thin ribbons from every direction have the right depth, and the picture is gone.

## laws

| Law | Motion | For |
|---|---|---|
| `burst` | outward from the anchor, fast then slow | sparks, debris, spikes |
| `converge` | inward from a sphere, slow then fast, curling by `turn` | motes of a gathering, implosion |
| `vortex` | `arms` wind into the anchor on a funnel round `axis` | a gathering with countable arms |
| `recoil` | a cone opening against the shot, full speed at once, then braked | the kick when something fires |
| `orbit` | round the axis at `radius` | shield, aura. Never a gathering or a shot |
| `wrap` (ref only) | on a shell round the anchor, half in front, half behind | bands that surround a body |
| `along` | on the line to `toward`, `radius` around it, `turn` twists it | beam flow, trail |
| `ring` | grows from `core` to `radius`, facing the axis | shock, magic circle |
| `rise` | upwards by `height` from a disc | aura, embers, **hot** smoke |
| `seep` | slides off a surface, spreads, sinks and creeps along the floor | **cold** vapour, mist, dry ice |
| `bolt` | kinked line | lightning |
| `coat` | covers the solid of its `spread` force from the contact outwards, and stays | frost, fire, corrosion |
| `cyclone` | rides the wall of a standing whirl from `space.winds` | tornado, spout: [whirl.md](whirl.md) |
| `ball`, `fixed`, `ground` | body at the anchor, something that stays, something on the floor | core, marks |

- In `ref` mode each role has a default: burst, debris, ray, smoke, drift → `burst`, ring → `ring`, mass → `ball`, static → `fixed`.
- `tracks.ID.law` corrects one track. Slices of one diagonal beam are `along`, light on the floor is `ground`. Left alone they stand at the depth of the anchor and leave the beam.
- `normal` of a ring: `axis`, `up`, `view`, a vector, or `auto`, which reads the tilt from the box and is only as good as the drawing. A ring round a beam faces the beam axis.
- **What is born at a point stays born there.** The crowd of `burst` and `recoil` is scaled to its `like` boxes round the anchor and never moved: a box that hangs to one side means the crowd flies that way, so tilt `axis`, narrow `cone`, or name the true source with `at`. Only `along` and `rise` slide, and only on their own line.
- `tracks.ID.path`, keys `[time, x, y, z, size, opacity]` in metres with a `why`, replaces one track, for a hero piece. `"shape": "ring"` makes it a circle of radius `size` with a `normal`.

## time

Write `"clock": "seconds"`: `time` (first and last birth), `life`, `born`, `end` and every force are then seconds of the page at `fps` frames per second (12 by default). Picture number n of the page sits at n / fps. `poses` and `path` keep the picture clock: 0 is picture 1, negative is preroll. `tail` of the Motion plan adds frames after the last picture, so an effect can still end.

## emitter keys

| Key | Meaning |
|---|---|
| `count`, `radius`, `core`, `size` | how many, how far, how close to the anchor they start or end, thickness in metres: a number or `[least, most]` |
| `force`, `peak` | the vector it obeys, and which of its peaks. `law`, `aim`, `drag`, `cone`, `time` may then be left out |
| `aim` | `toward`, `away`, `up`, `down`, `force`, or `reflect` with the component's `surface` normal. With solids prefer `force` and a `hit` vector with `on` |
| `cone`, `hollow` | outer and inner half angle round `aim`. A hollow cone leaves room for a body |
| `drag`, `gravity` | braking (3 is air), and m/s² downwards |
| `floor`, `bounce`, `slip` | `die`, `bounce` or `none`. Height kept as `bounce`², sideways speed as `slip` |
| `pull`, `turn` | exponent of `converge`, 2.1–2.6. Degrees of bend over a life |
| `arms`, `depth`, `trail` | `vortex`: arms counted in the picture, depth of the funnel (positive opens against the axis), degrees over which followers trail |
| `sink`, `lift`, `curl`, `height` | `seep`: m/s down and up, sideways drift, `[lowest, highest]` birth above the anchor |
| `gusts` | births in that many uneven puffs. For every smoke, dust and splash |
| `kind` | `plume` or `haze`: judged by the stricter limits for smoke |
| `swell`, `height`, `reach` | growth of the size, climb of `rise`, length of `along` that aims away |
| `fade_in`, `fade_out` | share of the life. `burst` and `recoil` start at full opacity |
| `grow`, `until` | `coat`: seconds one patch needs, when the layer goes |
| `through` | solids these pieces may pass |
| `like` | the bbox IDs this emitter stands for: its width is taken from their boxes once, direction and curve stay those of the law. `pin: false` turns it off |
| `at` | another anchor for this emitter alone |

## `fly`: measured particles that obey a force

Sends measured tracks through their exact box at the picture and lets a force decide everything before and after it. Works for a track seen in one picture. `burst` is thrown and braked, `toss` the same without drag, `pull` goes into the anchor and vanishes at `end`.

```json
"fly": {
  "SM*": {"kind": "burst", "born": 4.42, "jitter": 0.03, "life": 1.0, "drag": 4.5, "gravity": 3},
  "DB*": {"kind": "burst", "born": 4.58, "life": 2, "drag": 1.6, "gravity": 9.8, "floor": "bounce", "fade_in": 0.07},
  "SC*": {"kind": "pull", "born": 1.2, "end": 2.3, "pull": 3, "turn": 30}}
```

Measured pieces ignore the solids. If they cross one, the solid or the depth of its anchor is wrong.

## `kick`: recoil of what is mounted

`"kick": [{"time": 2.5, "dist": 0.14, "settle": 0.35, "hold": 0.35, "until": 5.5}]` on a component pushes its measured rings, balls and fixed marks back along the shot, then lets them return. Needs `toward` or `axis`.

## `small`, `winds`, `forces`

`small` has one entry per family of the BBox step: [small-strokes.md](small-strokes.md). `winds` and `layers` describe a standing whirl: [whirl.md](whirl.md). `forces` is the list of events the script checks: [physics.md](physics.md#9-declared-events).
