# Read forces off a flat picture

**Kind:** Knowledge for the signs and the chain of forces, Method for the keys of the plan.

Read this before writing `points`, `forces`, `bodies` and `laws`. Everything here is on the picture: pixels, picture numbers from 1, angles with 0 right and 90 up. What lies behind the picture is found by `vfx-3d`.

Contents: [the chain](#the-chain) · [nine forces](#nine-forces-and-how-they-show) · [what a part does](#what-a-part-does) · [who really moves](#who-really-moves) · [what a flat picture cannot say](#what-a-flat-picture-cannot-say) · [keys](#keys) · [example](#example)

## The chain

Ask in this order, and write nothing about parts before the first three are answered.

1. **Where does the strongest force start and where does it go?** Cover the small pieces with your hand. The long axis, the bright end and the side where matter piles up tell it. One force is the main one, all others feed it or answer it.
2. **What does it meet?** Everything a thrown stone would bounce off: floor, body, weapon, wall, shield. Light, smoke, magic circles and the beam itself stop nothing.
3. **What comes back?** The thing that fires is pushed the other way (`react`). At the far end matter comes off the surface (`hit`) and runs along it (`spread`).
4. **What feeds it before, what is left after?** A gathering (`pull`), then weight on the heavy pieces and lift on the hot ones.
5. **When is each at its strongest?** In picture numbers: birth, peak, end. The peak of an answer never comes before the peak of what it answers.

Three to seven forces are enough for a rich effect. More usually means that parts were counted instead of forces.

## Nine forces and how they show

| `kind` | On the picture | Do not confuse with |
|---|---|---|
| `push` | long shapes share one axis, one end advances, bits lie along the line | a `blast` seen through a narrow opening: its rays spread, a push stays narrow |
| `pull` | pieces get closer to a point **and** smaller, tails point away from it | a `blast` played backwards: look at which end of the streak is thick. The thick end leads |
| `blast` | pieces get further from a point, long axes run through it, fast then slow | the growth of one painted card: then nothing flies, the card grows |
| `react` | short, at the source, against the main direction, on the same picture as the release or one later | smoke that simply hangs there |
| `react` or blast | a cup or disc that opens **at the muzzle** around the shot is the blast of the shot itself, not a hit | the same cup at the target, which is `hit` or `spread` |
| `hit` | a fan at the landing point, open towards the source | the end of the beam itself |
| `spread` | a flat ring or band that hugs a surface and gets wider | a ring facing the camera: compare its height with other things on the floor |
| `weight` | paths bend downwards, pieces fall faster and faster | slowing down on a straight line, that is only drag |
| `lift` | soft shapes drift up, slower and wider with height | the camera moving down |
| `swirl` | pieces move across the line to the centre, all the same way round | a texture that turns on a disc: then the outline stays |

**Thick end first.** A streak is thick where it is going when something flies, and thick where it comes from when it grows out of a root. Which of the two it is shows in the next picture.

## What a part does

`does` says how the picture of a part changes, in one to four words. It decides later whether something moves in space or only in the texture.

| `does` | On the picture | Who does it later |
|---|---|---|
| `move` | the whole shape changes place | the quad or mesh |
| `grow` | the whole drawing gets larger or smaller around one point | the quad or mesh |
| `turn` | the whole drawing turns | the quad or mesh |
| `scroll` | the outline stays, the pattern runs along inside it | texture offset |
| `sweep` | one end stays, the other advances: the shape is uncovered | texture offset or mask, once |
| `erode` | holes, tears, thinning on the spot | dissolve |
| `flash` | there and gone within one or two pictures | brightness |
| `fly` | each mark has its own path | particles |
| `follow` | it keeps its place on something that moves | attached |
| `still` | nothing changes | nothing |

## Who really moves

This is the mistake that costs most, because the wrong answer looks right on the arrows:

- **A slash, a beam body, a ring, a whirl: the mesh stands still.** Strokes race along it because the texture slides, or because a mask uncovers it. `does` is `scroll` or `sweep`, and the arrow is the direction of the slide. The part does not `move`.
- **A star flash grows, its rays do not fly.** `grow`, then `erode`.
- **A shock ring grows on its anchor.** Its centre does not move, even when only half of it is visible.
- **Smoke mostly changes on the spot.** `grow` + `erode`, with a slow `move` along lift or wind.
- **Sparks and stones fly.** `fly`, with weight on the heavy ones.

`carrier` of the Part step already measured half of it: `sheet` goes with `scroll`, `sweep`, `erode`; `card` with `grow`, `turn`, `flash`, `erode`; `grains` with `fly`.

## What a flat picture cannot say

Write it down instead of guessing. `vfx-3d` has the tools to find it.

- **Depth.** Something that flies towards the camera only grows. A piece that grows without leaving its place may be coming closer.
- **Length along the view.** A short arrow can be a long way seen from the end.
- **Which way a ring lies.** A flat ellipse is a ring on the floor or a ring leaning back.
- **Speed in metres**, and with loose pictures any speed at all.
- **The camera.** Measure it first. Shake and travel look like forces. Put the shift per picture into `shift` and it is taken out of every measurement.

## Keys

| Key | Rule |
|---|---|
| `fps` | pictures per second when known, with where it comes from in `notes`. Leave it out for loose pictures |
| `camera` | one line: stands still, shakes, travels, how it was measured |
| `shift` | optional, one `[x, y]` per picture: how far the scenery had moved, in pixels |
| `points` | `{"TAY": [410, 300], "DICH": [900, 320]}`: the spots where forces start and land. `vfx-3d` turns each into an anchor of the same name |
| `forces[]` | `id`, `kind`, `name`, `why`, `strength` 0..10 (the main one is 10), `time` `[first, last]`, `peak`. First the main one with `"main": 1` |
| `at`, `to` | named points. `push` needs both. `react`, `hit`, `spread` take their place from `of` |
| `of`, `on` | the force that is answered, and the body it comes off |
| `dir` | optional angle, when the direction is not the straight line between the points |
| `reach` | optional, how far it is felt, in pixels |
| `unseen`, `lands`, `noreact` | why no part shows it, where a push goes when it hits nothing, why nothing is thrown back. `vfx-3d` reads `noreact` too, so it is said once |
| `bodies[]` | `id`, `name`, `what` (`floor`, `wall`, `person`, `weapon`, `block`, `shield`), `at`, `matter` (`hard`, `brittle`, `soft`), `hold` (`fixed`, `heavy`, `held`, `loose`), `gives` (`recoil`, `splash`, `spread`, `bounce`, `knock`, `stop`, `crack`), `why`. Optional `box` on the picture, and `from`, `to` for a weapon |
| `nobody` | only when nothing solid is anywhere near: say so |
| `laws` | one entry per part: `does` (one to four), `force` (an id or `none`), `why`. Optional `way` in degrees, `with` (the part it rides on), `curve` in words (fast then slow, held, two beats) |
| `against` | on a law or a force: what the measurement got wrong, seen on the picture |

## Example

```json
{"fps": 30, "camera": "đứng yên, steady.py lệch dưới 0,3 px",
 "points": {"GAY": [330, 280], "DICH": [905, 300]},
 "forces": [
  {"id": "F0", "main": 1, "kind": "push", "name": "Beam phóng tới đích", "at": "GAY", "to": "DICH", "time": [12, 40], "peak": 16, "strength": 10, "why": "Thân beam dài ra từ đầu gậy, đầu kia tiến tới đích ở ảnh 12–15"},
  {"id": "F1", "kind": "pull", "name": "Tụ lực", "at": "GAY", "time": [1, 12], "peak": 11, "strength": 4, "why": "Vệt sáng chụm về đầu gậy, đầu to hướng vào trong"},
  {"id": "F2", "kind": "react", "name": "Khói giật lại", "of": "F0", "on": "TOAN", "time": [12, 18], "peak": 13, "strength": 3, "why": "Vòng khói bật về sau gậy đúng ảnh beam ra"},
  {"id": "F3", "kind": "hit", "name": "Mảnh dội từ đích", "of": "F0", "on": "THAN", "time": [15, 42], "peak": 17, "strength": 7, "why": "Quạt tia mở về phía gậy"}],
 "bodies": [
  {"id": "TOAN", "name": "Pháp sư cầm gậy", "what": "person", "at": "GAY", "matter": "soft", "hold": "heavy", "gives": ["recoil"], "why": "Thứ phóng ra lực"},
  {"id": "THAN", "name": "Thân bị trúng", "what": "person", "at": "DICH", "matter": "soft", "hold": "heavy", "gives": ["splash", "knock"], "why": "Beam dừng ở đây"}],
 "laws": {
  "BEAM1": {"does": ["sweep", "scroll"], "force": "F0", "why": "Lộ dần sang phải ba ảnh đầu, sau đó đường bao đứng yên, vân chạy"},
  "HIT2": {"does": "fly", "force": "F3", "why": "Mười hai mảnh, mỗi mảnh một đường, cong xuống từ ảnh 20", "curve": "bật nhanh rồi hãm"}}}
```
