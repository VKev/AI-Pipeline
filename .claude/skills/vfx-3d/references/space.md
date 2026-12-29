# The `space` section: motion in 3D as JSON

**Kind:** Method (keys of the plan).

Read this when writing the `space` section of a plan. Which force, which reaction and which curve to choose is decided first, in [physics.md](physics.md): the vectors decide the components, not the other way round. This file gives the keys.

Contents: [example](#plan-section) · [camera](#camera) · [anchors](#anchors) · [vectors](#vectors) · [solids](#solids) · [components](#components) · [laws](#laws) · [time](#time) · [emitter keys](#emitter-keys) · [measured particles, `fly`](#measured-particles-that-obey-a-force) · [mounted recoil, `kick`](#recoil-of-what-is-mounted) · [`small`](#small) · [`forces`](#forces)

## Plan section

```json
"space": {
  "clock": "seconds", "fps": 12,
  "camera": {"horizon_y": 375, "vfov": 33, "person": [812, 455, 1.75], "why": "Chân trời theo mép sàn, pháp sư cao 1,75 m."},
  "origin": "HIT",
  "vectors": [
    {"id": "F0", "main": 1, "kind": "push", "name": "Beam tới ngực quái", "at": "MUZ", "to": "HIT", "time": [2.5, 5.5], "peaks": [2.5], "strength": 10, "why": "Khối thẳng dài nhất trong ảnh."},
    {"id": "F1", "kind": "pull", "name": "Hút về gậy", "at": "MUZ", "of": "F0", "time": [0.1, 2.4], "strength": 4, "why": "Nạp cho beam."},
    {"id": "F3", "kind": "hit", "name": "Dội lại từ quái", "of": "F0", "on": "QUAI", "time": [2.67, 5.7], "peaks": [2.67], "strength": 8, "why": "Thân cứng."}],
  "solids": [
    {"id": "QUAI", "name": "Thân quái", "shape": "capsule", "at": [0, 0, 0], "height": 2.5, "radius": 0.55, "matter": "hard", "hold": "heavy", "gives": ["stop", "splash"], "why": "Vật chất dội ngược từ đây."}],
  "anchors": {
    "MUZ": {"px": [700, 512], "depth": 5.4, "why": "Đầu trượng, cùng độ sâu với pháp sư."},
    "HIT": {"px": [1224, 365], "ground_y": 560, "why": "Ngực quái, chân ở y=560."}
  },
  "components": [
    {"id": "CHG", "name": "Tụ lực ở đầu trượng", "force": ["F1"], "anchor": "MUZ", "toward": "HIT", "members": ["R*", "X1"], "mode": "remake",
     "why": "Ref vẽ các dải trên một mặt phẳng, chỉ ở phía sau. Dựng lại thành dòng hút từ mọi phía.",
     "emitters": [
       {"id": "ribbon", "law": "converge", "shape": "ribbon", "count": 26, "time": [0.1, 1.4], "life": [0.8, 1.1], "radius": 1.6, "core": 0.07, "turn": 45, "size": 0.05, "like": ["R1", "R2"]},
       {"id": "core", "law": "ball", "radius": 0.2, "time": [0.1, 0.1], "life": 2.4}]},
    {"id": "BEM", "name": "Tia beam", "force": ["F0"], "anchor": "MUZ", "toward": "HIT", "members": ["B*"], "law": "along", "why": ""},
    {"id": "HIT", "name": "Trúng đòn", "force": ["F3"], "anchor": "HIT", "axis": [-0.5, 0, 0.85], "cone": 110, "members": ["*"], "why": ""}],
  "tracks": {"D07": {"law": "ground"}, "SW": {"normal": "axis"}}
}
```

### camera
- `horizon_y`: pixel row of the horizon. Extend two parallel floor edges until they meet, or take the row where a flat floor fades out.
- `person`: `[foot_y, head_y, metres]` of an upright figure standing on the floor. Or give `height_m`. `person` ignores the tilt of the camera, so for a view from high above use `height_m`.
- The horizon may lie outside the picture. A camera that looks down 28° has a negative `horizon_y`; together with `height_m` that is a complete camera.
- `vfov` or `focal_px`. With no evidence use 30–40° and say so.

### anchors
One per attachment point: muzzle, impact, body, foot. `px` with `ground_y` (pixel row of the floor directly below) gives a real depth. Use `depth` in metres only when the floor below is not visible.

A guessed `depth` is the usual cause of an effect that is right in the reference and off to one side from everywhere else, because a point can slide along its own pixel ray and the picture does not change. So choose the depth by what the point belongs to: on the path of the shot it lies on that path, behind the target it lies further **along the force**, never further along the view. `check` finds the depth that puts the point on the force and stops when a much better one exists; a real exception gets `aside` with the reason.

The impact anchor lies on the **surface** the shot meets, not in the middle of the solid. Coordinates typed by hand (`[x, y, z]`) are measured from the floor under `origin`; name an anchor instead wherever you can. `origin` names the anchor whose floor point becomes x = z = 0, normally the contact.

### vectors
The overall forces, main one first: [physics.md section 1](physics.md#1-draw-the-overall-vectors-first). A component lists the ones that move it in `force`, an emitter or a `tracks.ID` may name another with `force`.

An optional `field` with a `radius` in metres says how far the force is felt.

### solids
The hard things that forces meet. Which ones, and what they give back, is in [physics.md section 2](physics.md#2-name-the-hard-things).

- `shape`: `plane` (`at`, `normal`, up by default), `capsule` (`at` with `height` and `radius` when it stands on the floor, or `from`, `to` and `radius` for a staff or barrel), `sphere` (`at`, `radius`), `box` (`at`, `size` as width, height, depth, `yaw`).
- `at`, `from` and `to` take an anchor or `[x, y, z]` in metres. Standing shapes use the floor below the anchor. `offset` moves the shape.
- `matter`: `hard`, `brittle`, `soft`. `hold`: `fixed`, `heavy`, `held`, `loose`. `gives`: any of `recoil`, `splash`, `spread`, `bounce`, `knock`, `stop`, `crack`. All three and `why` are required.
- `jolt`: `[{"time": 2.67, "dist": 0.05, "settle": 0.3}]`, how far a hit moves it. `shows`: component or components that draw the cracks.
- `bounce` and `slip` override what `matter` gives to loose pieces.
- A simple shape is enough: this is what forces hit, not what is drawn. `vfx-creator` uses the same shapes as stand-ins for the figures.

### components
Three to seven big components, each something a player would name: gathering at the staff, beam, impact on the enemy, ground reaction. Two things at different attachment points are never one component. These IDs are reused by `vfx-parts` as groups and by `vfx-creator` as components, so keep them stable.

- `members`: IDs, patterns such as `R*`, or `type:Spark`. Exact IDs win, then the first component that matches. Every track needs an owner.
- `toward` (another anchor) or `axis` gives the direction. `cone` is the half angle around it, 180 is all around.
- `mode: "ref"` keeps the measured screen path and adds depth. `mode: "remake"` builds the emitters and leaves the measured paths in the upper picture only.

### laws

| Law | Motion | Use |
|---|---|---|
| `burst` | outward from the anchor, fast then slow; `drop` metres of fall | sparks, debris, spikes |
| `converge` | inward from a sphere, slow then fast, curling by `turn` degrees | motes and loose pieces of a gathering, implosion |
| `vortex` | `arms` spiral arms wind into the anchor on a funnel around `axis`: all turn the same way, faster near the centre | a gathering or a drain whose picture shows countable arms |
| `recoil` | a cone opening against the shot, full speed at once, then braked | the kick when something fires |
| `orbit` | around the axis at `radius` | shield, aura. Never a gathering or a shot |
| `wrap` (ref only) | on a shell around the anchor, half in front and half behind | bands and arcs that surround a body |
| `along` | on the line to `toward`, `radius` around it, `turn` twists it | beam flow, trail |
| `ring` | grows from `core` to `radius`, facing the axis | shock, magic circle |
| `rise` | upward by `height` from a disc | aura, embers, **hot** smoke |
| `seep` | slides off a surface, spreads, sinks and creeps along the floor, curling | **cold** vapour, mist, ground fog, dry ice |
| `bolt` | kinked line, kinks in random directions around it | lightning |
| `coat` | covers the solid of its `spread` force from the contact outwards, patch by patch, and stays | frost, fire, petrifying, corrosion |
| `cyclone` | rides the wall of a standing whirl from `space.winds`, all pieces the same way round | tornado, water spout, spinning funnel. See [whirl.md](whirl.md) |
| `ball`, `fixed`, `ground` | body at the anchor, something that stays, something on the floor | core, marks |

Choose the law of smoke by its temperature: hot climbs, cold sinks. `burst` is right only for smoke torn off by a blow, for its first tenths of a second.

In `ref` mode each role has a default law (burst, debris, ray, smoke and drift → `burst`, ring → `ring`, mass → `ball`, static → `fixed`). Static marks around a body are usually `wrap`. Beam pieces are `along`.

A ring takes its `normal` from `axis`, `up`, `view`, a vector, or `auto`, which reads the tilt from the box. `auto` is only as good as the drawing. A ring around a beam faces the beam axis, whatever the box says.

`tracks.ID.law` corrects one track. Boxes that are slices of one diagonal beam are `along`, light on the floor is `ground`. Left alone they are placed at the depth of the anchor and drift off the beam; `check` says so.

What is born at a point stays born there. For `burst` and `recoil` the crowd is scaled to the boxes of `like` around the anchor and never moved: a box that hangs to one side means the crowd flies that way, so tilt `axis`, narrow `cone`, or name the true source with `at`. Only `along` and `rise` slide, and only on their own line.

`tracks.ID.path` with keys `[time, x, y, z, size, opacity]` in metres and a `why` replaces one track, for a hero piece with its own choreography. Add `"shape": "ring"` when the piece is a circle (`size` is then its radius) and `normal`: `up`, `axis` or a vector. This is how a target marker that slides over the floor before it settles is written.

### Time

Write `"clock": "seconds"`. Then `time` (first and last birth), `life`, `born`, `end` and every force are seconds as shown on the page, at `fps` frames per second (12 by default). A picture that is frame number n of the page, counted from 1, sits at n / 12 s. Life and speed then mean the same thing in every part of the effect, whatever the number of inserted frames. `poses` and `path` keep the image clock: 0 is image 1, 1 is image 2, negative is preroll.

`"tail": 54` next to `preroll` in the plan adds 0–60 frames after the last picture, so an effect whose pictures stop at its peak can still end. `poses` may then use image times up to n (n pictures, the last one is n - 1). A single picture is enough: it needs `preroll` and `tail`, `inserts` stays `[]`, and nothing about its movement is measured. Say so in the report.

Without `clock` an older plan keeps the image clock everywhere and renders as it did before. The keys below need the seconds clock.

### Emitter keys

| Key | Meaning |
|---|---|
| `count`, `radius`, `core`, `size` | how many, how far, how close to the anchor they start or end, thickness in metres |
| `force`, `peak` | the vector it obeys, and which of its peaks. `law`, `aim`, `drag`, `cone` and `time` may then be left out |
| `aim` | `toward`, `away`, `up`, `down`, `force` for the direction of its vector, or `reflect` with the component's `surface` normal. With solids prefer `force` and a `hit` vector with `on` |
| `cone`, `hollow` | outer and inner half angle around `aim`. A hollow cone leaves room for a body |
| `drag`, `gravity` | braking (3 is air), and m/s² downward |
| `floor`, `bounce`, `slip` | `die`, `bounce` or `none`. Height kept as `bounce`², sideways speed kept as `slip` |
| `pull` | exponent of `converge`, 2.1–2.6 |
| `turn` | degrees of bend or twist over a life |
| `arms`, `depth`, `trail` | `vortex` only. Number of arms counted in the picture, depth of the funnel in metres (positive opens against the axis), degrees over which followers trail behind their arm |
| `sink`, `lift`, `curl`, `height` | `seep` only. Metres per second down and up, sideways drift in metres, `[lowest, highest]` birth above the anchor |
| `gusts` | births come in that many uneven puffs instead of an even stream. Use it for every smoke, dust and splash |
| `kind` | `plume` or `haze`: the crowd is judged by the stricter limits for smoke |
| `swell`, `height`, `reach` | growth of the size, climb of `rise`, length of `along` when it aims away |
| `fade_in`, `fade_out` | share of the life. `burst` and `recoil` start at full opacity |
| `grow`, `until` | `coat` only. Seconds one patch needs, and when the layer goes. `time` is the first and last patch, `radius` how far over the surface it runs |
| `through` | solids these pieces may pass, also possible on the component |
| `like` | the bbox IDs this emitter stands for. The cloud is moved once and scaled once so that its centre and width fall on their boxes, direction and curve stay those of the law. One small ID stands for all small IDs of its part at that spot. `pin: false` turns it off |
| `at` | another anchor for this emitter alone, for example the squeeze at the waist of a whirl whose component hangs on its foot |

`size` is a number, or `[smallest, largest]`.

A tornado or any standing whirl adds `winds`, `layers` and the `cyclone` keys: [whirl.md](whirl.md).

### Measured particles that obey a force

`fly` on a component sends measured tracks through their exact box at the picture, and lets a force decide everything before and after it.

```json
"fly": {
  "SM*": {"kind": "burst", "born": 4.42, "jitter": 0.03, "life": 1.0, "drag": 4.5, "gravity": 3},
  "DB*": {"kind": "burst", "born": 4.58, "life": 2, "drag": 1.6, "gravity": 9.8, "floor": "bounce", "fade_in": 0.07},
  "SC*": {"kind": "pull", "born": 1.2, "end": 2.3, "pull": 3, "turn": 30}}
```

Measured pieces ignore the solids, because their place in the picture is evidence. If they cross one, the solid or the depth of its anchor is wrong.

`burst` is thrown from the anchor and braked, `toss` is the same without drag, `pull` goes into the anchor and vanishes at `end`. Works for a track seen in one picture. A track that has `tracks.ID.path` keeps that path.

### Recoil of what is mounted

`"kick": [{"time": 2.5, "dist": 0.14, "settle": 0.35, "hold": 0.35, "until": 5.5}]` on a component pushes its measured rings, balls and fixed marks back along the shot, then lets them return. Needs `toward` or `axis`. At the pictures they stay exactly where they were measured.

### small
One entry per family of the bbox report, masses included. Keys and limits per kind: [small-strokes.md](small-strokes.md).

### forces

The list of events that the script checks: [physics.md section 9](physics.md#9-declare-the-events-and-let-the-script-check-them).
