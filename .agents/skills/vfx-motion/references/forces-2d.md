# Read forces off a flat picture

**Kind:** Knowledge for the signs and the chain, Method for the keys.

Read this in step 3, before writing `points`, `forces`, `bodies` and `laws`. Everything is on the picture: pixels, picture numbers from 1, angles with 0 right and 90 up.

Contents: [the chain](#the-chain) · [nine forces](#nine-forces-and-how-they-show) · [who really moves](#who-really-moves) · [what a flat picture cannot say](#what-a-flat-picture-cannot-say) · [keys](#keys) · [example](#example)

## The chain

Answer the first three before writing anything about parts.

1. **Where does the strongest force start and where does it go?** Cover the small pieces with your hand. The long axis, the bright end and the side where matter piles up tell it. One force is the main one, all others feed it or answer it.
2. **What does it meet?** Everything a thrown stone would bounce off: floor, body, weapon, wall, shield. Light, smoke, magic circles and the beam itself stop nothing.
3. **What comes back?** The thing that fires is pushed the other way (`react`). At the far end matter comes off the surface (`hit`) and runs along it (`spread`).
4. **What feeds it before, what is left after?** A gathering (`pull`), then weight on the heavy pieces and lift on the hot ones.
5. **When is each at its strongest?** The peak of an answer never comes before the peak of what it answers.

Three to seven forces are enough for a rich effect. More usually means that parts were counted instead of forces.

## Nine forces and how they show

| `kind` | On the picture | Do not confuse with |
|---|---|---|
| `push` | long shapes share one axis, one end advances, bits lie along the line | a `blast` through a narrow opening: its rays spread, a push stays narrow |
| `pull` | pieces get closer to a point **and** smaller, tails point away from it | a `blast` played backwards: the thick end of a streak leads |
| `blast` | pieces get further from a point, long axes run through it, fast then slow | the growth of one painted card: then nothing flies |
| `react` | short, at the source, against the main direction, on the picture of the release or one later | smoke that simply hangs there |
| `hit` | a fan at the landing point, open towards the source | the end of the beam itself. A cup that opens **at the muzzle** is the blast of the shot |
| `spread` | a flat ring or band that hugs a surface and gets wider | a ring facing the camera: compare its height with other things on the floor |
| `weight` | paths bend downwards, faster and faster | slowing down on a straight line, that is only drag |
| `lift` | soft shapes drift up, slower and wider with height | the camera moving down |
| `swirl` | pieces move across the line to the centre, all the same way round | a texture that turns on a disc: then the outline stays |

A streak is thick where it is going when something flies, and thick where it comes from when it grows out of a root. The next picture tells which.

## Who really moves

`does` decides later whether something moves in space or only in the texture. The wrong answer costs most here, because it looks right on the arrows.

| `does` | On the picture | Who does it later |
|---|---|---|
| `move` | the whole shape changes place | quad or mesh |
| `grow` | the whole drawing gets larger or smaller around one point | quad or mesh |
| `turn` | the whole drawing turns | quad or mesh |
| `scroll` | the outline stays, the pattern runs along inside | texture offset |
| `sweep` | one end stays, the other advances: the shape is uncovered | texture offset or mask, once |
| `erode` | holes, tears, thinning on the spot | dissolve |
| `flash` | there and gone within one or two pictures | brightness |
| `fly` | each mark has its own path | particles |
| `follow` | it keeps its place on something that moves | attached |
| `still` | nothing changes | nothing |

- **A slash, a beam body, a ring, a whirl: the mesh stands still**, `scroll` or `sweep`, and the arrow is the direction of the slide.
- **A star flash grows, its rays do not fly**: `grow`, then `erode`.
- **A shock ring grows on its anchor**, even when only half of it is visible.
- **Smoke mostly changes on the spot**: `grow` and `erode`, with a slow `move` along lift or wind.
- **Sparks and stones fly**, with weight on the heavy ones.

`carrier` of the Part step fits: `sheet` with `scroll`, `sweep`, `erode`; `card` with `grow`, `turn`, `flash`, `erode`; `grains` with `fly`.

## What a flat picture cannot say

Write it down instead of guessing, `vfx-3d` has the tools to find it.

- **Depth.** Something that flies towards the camera only grows.
- **Length along the view.** A short arrow can be a long way seen from the end.
- **Which way a ring lies.** A flat ellipse is a ring on the floor or a ring leaning back.
- **Speed in metres**, and with loose pictures any speed at all.

## Keys

| Key | Rule |
|---|---|
| `fps` | pictures per second when known, with where it comes from in `notes`. Leave it out for loose pictures |
| `camera` | one line: stands still, shakes, travels, how it was measured |
| `shift` | optional, one `[x, y]` per picture: how far the scenery had moved, in pixels |
| `points` | `{"TIP": [410, 300], "TARGET": [900, 320]}`, where forces start and land. `vfx-3d` turns each into an anchor of the same name |
| `forces[]` | `id`, `kind`, `name`, `why`, `strength` 0..10 (the main one is 10), `time` `[first, last]`, `peak`. First the main one with `"main": 1` |
| `at`, `to` | named points. `push` needs both. `react`, `hit`, `spread` take their place from `of` |
| `of`, `on` | the force that is answered, and the body it comes off |
| `dir`, `reach` | optional: an angle when the direction is not the line between the points, and how far it is felt in pixels |
| `unseen`, `lands`, `noreact` | why no part shows the force, where a push goes when it hits nothing, why nothing is thrown back |
| `bodies[]` | `id`, `name`, `what` (`floor`, `wall`, `person`, `weapon`, `block`, `shield`), `at`, `matter` (`hard`, `brittle`, `soft`), `hold` (`fixed`, `heavy`, `held`, `loose`), `gives` (`recoil`, `splash`, `spread`, `bounce`, `knock`, `stop`, `crack`), `why`. Optional `box`, and `from`, `to` for a weapon |
| `nobody` | only when nothing solid is anywhere near: say so |
| `laws` | one entry per part: `does`, `force`, `why`. Optional `way` in degrees, `with` (the part it rides on), `curve` in words |
| `against` | on a law or a force: what the measurement got wrong, seen on the picture |

## Example

```json
{"fps": 30, "camera": "stands still, steady.py finds less than 0.3 px",
 "points": {"STAFF": [330, 280], "TARGET": [905, 300]},
 "forces": [
  {"id": "F0", "main": 1, "kind": "push", "name": "Beam shot at the target", "at": "STAFF", "to": "TARGET", "time": [12, 40], "peak": 16, "strength": 10, "why": "The beam body gets longer from the staff tip, the other end reaches the target on pictures 12–15"},
  {"id": "F1", "kind": "pull", "name": "Gathering", "at": "STAFF", "time": [1, 12], "peak": 11, "strength": 4, "why": "Bright streaks close in on the staff tip, thick end inwards"},
  {"id": "F2", "kind": "react", "name": "Smoke thrown back", "of": "F0", "on": "CASTER", "time": [12, 18], "peak": 13, "strength": 3, "why": "A ring of smoke jumps behind the staff on the picture of the release"},
  {"id": "F3", "kind": "hit", "name": "Chips off the target", "of": "F0", "on": "BODY", "time": [15, 42], "peak": 17, "strength": 7, "why": "A fan of rays open towards the staff"}],
 "bodies": [
  {"id": "CASTER", "name": "Mage with the staff", "what": "person", "at": "STAFF", "matter": "soft", "hold": "heavy", "gives": ["recoil"], "why": "Fires the beam"},
  {"id": "BODY", "name": "Body that is hit", "what": "person", "at": "TARGET", "matter": "soft", "hold": "heavy", "gives": ["splash", "knock"], "why": "The beam stops here"}],
 "laws": {
  "BEAM1": {"does": ["sweep", "scroll"], "force": "F0", "why": "Uncovered to the right on the first three pictures, then the outline stands still and the pattern runs"},
  "HIT2": {"does": "fly", "force": "F3", "why": "Twelve chips, each on its own path, bending down from picture 20", "curve": "fast, then braked"}}}
```
