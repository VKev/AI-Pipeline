# Motion in 3D

Read this before writing the `space` section of a plan. Overall force vectors, impact and curves are in `physics.md`. Read that one first: the vectors decide the components, not the other way round. The 2D boxes say where something was on the screen. They never say how far away it was, and a drawn or generated picture can also be wrong about direction. So the 3D motion is designed, using the picture as evidence.

## What the picture decides

| Keep from the picture | Free to change |
|---|---|
| Which components exist and what each one means | Depth, always. It is never in the picture |
| Silhouette, line quality, colour, texture character | Direction and path of travel |
| Relative size and where each component is attached | Which way a ring or disc faces |
| Which moment is the strongest | How many particles, their timing and spacing |

The effect must still look like the picture. Its motion does not have to copy it. Change the motion when it makes the effect better in 3D, and write down what changed and why.

## Judge every component before using its motion

Ask these for each component. A "yes" says **what** to rebuild, not that everything may go. Prefer the smallest change that answers it: add depth, change the timing, turn the plane. Use `remake` when the path itself is wrong, and write in `keep` which structure of the picture survives it.

1. **Flat?** All of it lies on one plane facing the camera, or everything comes from one side, although the event happens in a volume. First ask whether the flatness **is** the shape: a spiral, a magic circle, a shock ring and a frost plate are dishes. They get depth (a funnel, a bowl, a second layer), they are not blown up into a sphere.
2. **Contradicts its meaning?** A gathering whose particles move outward, an impact whose sparks fall back in, a ring that does not surround the thing it belongs to.
3. **Impossible from another side?** A ring drawn as a perfect circle although the shot travels sideways, a glow that sits beside the muzzle once the view turns.
4. **Too little evidence?** Two or three pictures with nothing matched between them. A measured path from that is noise.
5. **Dull?** Everything moves the same way at the same time, with no curve, lead or follow-through.

Example. A mage gathers energy at the staff. The picture shows three broad spiral arms that wind into the tip, like a galaxy. Copied flat, they collapse to a line at 90°. Replaced by ribbons from every direction on a sphere, the depth is right and the picture is gone: thirty thin arcs at random tilts read as a tangle of wire. Right: law `vortex` with `arms: 3`, the same direction of turn, the same thick and thin, opened into a funnel along the shot, with a few loose motes on other paths. Rule: **what the eye can count or trace in the picture (arms, wisps, panes, points of a star) keeps its number, direction and proportion. Depth is added to it, never in place of it.** Scattered pieces without structure (sparks, motes) may fill a sphere.

`render` prints hints when a component leaves a large part of the circle empty or hardly moves between pictures. The hint is a question, not a verdict.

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
- `person`: `[foot_y, head_y, metres]` of an upright figure standing on the floor. Or give `height_m`.
- `vfov` or `focal_px`. With no evidence use 30–40° and say so.

### anchors
One per attachment point: muzzle, impact, body, foot. `px` with `ground_y` (pixel row of the floor directly below) gives a real depth. Use `depth` in metres only when the floor below is not visible. `origin` names the anchor whose floor point becomes x = z = 0, normally the contact.

### vectors
The overall forces, main one first. Section 1 of `physics.md`. A component lists the ones that move it in `force`, an emitter or a `tracks.ID` may name another with `force`.

An optional `field` with a `radius` in metres says how far the force is felt.

### solids
The hard things that forces meet. Which ones, and what they give back, is in section 2 of `physics.md`.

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
| `ball`, `fixed`, `ground` | body at the anchor, something that stays, something on the floor | core, marks |

Choose the law of smoke by its temperature: hot climbs, cold sinks. `burst` is right only for smoke torn off by a blow, for its first tenths of a second.

In `ref` mode each role has a default law (burst, debris, ray, smoke and drift → `burst`, ring → `ring`, mass → `ball`, static → `fixed`). Static marks around a body are usually `wrap`. Beam pieces are `along`.

A ring takes its `normal` from `axis`, `up`, `view`, a vector, or `auto`, which reads the tilt from the box. `auto` is only as good as the drawing. A ring around a beam faces the beam axis, whatever the box says.

`tracks.ID.path` with keys `[time, x, y, z, size, opacity]` in metres and a `why` replaces one track, for a hero piece with its own choreography.

### Time

Write `"clock": "seconds"`. Then `time` (first and last birth), `life`, `born`, `end` and every force are seconds as shown on the page, at `fps` frames per second (12 by default). A picture that is frame number n of the page, counted from 1, sits at n / 12 s. Life and speed then mean the same thing in every part of the effect, whatever the number of inserted frames. `poses` and `path` keep the image clock: 0 is image 1, 1 is image 2, negative is preroll.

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
| `like` | tracks whose look these pieces borrow |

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
One entry per family of the bbox report, masses included: `where`, `force`, `grow`, `life`, `hold`, `die`, optional `every`, `branch`, `after` with `lag`. `plume`, `haze` and `swirl` also need `change`, at least three outlines from birth to death, and `vary`, how two neighbours differ. Limits per kind are in section 10 of `physics.md`.

### forces

The list of events that the script checks. See section 9 of `physics.md`.

## Make the motion good, not only correct

- **Lead and follow.** Something small moves before the big event and something lingers after. Gathering tightens and stops for a beat before the release. The last impact lands while the beam is still on and outlives its peak.
- **Curves differ.** Never one shared arc. Vary tilt, turn, radius and life per particle. Inside one structure (the arms of a swirl) they agree in direction and differ in length, width and start.
- **Not a metronome.** Even births, one life, one speed and one size make a crowd read as a flat stamp, however good the drawing is. Smoke needs `gusts`, a life range of at least 1:2, a speed range of 1:2 and sizes of 1:2. `render` prints `đều như máy` with the property that is too even.
- **Overlap.** Components hand over: the core is still collapsing while the muzzle flash opens, the beam arrives a moment before the impact peaks.
- **Depth on purpose.** Send a few pieces past the camera side and a few behind the target. That is what makes a turn of the camera rewarding.
- **One main direction per component**, with 15–25% of the pieces breaking it.

## Reading the check

`render` prints one line per component and the page shows each one from five angles.

- `flat` is thickness against width. Under 40% on a volume law is a sheet: add depth, widen `cone`, or remake. A number near 100% is no praise either: a dish in the picture that comes out as a ball has lost its shape. `vortex` is judged by the depth of its funnel, not by `flat`.
- A ring off its anchor axis slides away from its centre when the view turns. Fix the anchor or the depth.
- `ref error px` in `ref` mode should be near zero except for rings and `along`. A large ring error means the drawn tilt and the chosen normal disagree. Decide which one is right and say so.
- `vector` lines compare the direction of the built motion with the force that should drive it. The main one carries a star.
- `solid` lines report which forces reach each hard thing, at what angle, what answers, and how many pieces go through it.
- `force` lines report whether the pull, the recoil, the impacts, the stop and the falls do what the plan says. Each BAD names the broken force.
- Look at 90° and at the top view yourself. A number can pass while the shape is ugly.
