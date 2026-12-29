# Forces, impact and curves

**Kind:** Knowledge. Metres, degrees and seconds quoted for a 7 m beam are Experience (EXP) from one effect: keep the relation, scale the number.

Read this in step 2, before writing `vectors`, `solids`, components or emitters. It decides **which** force acts, what it hits, what answers and which curve follows. The JSON keys are in [space.md](space.md).

Contents: [1 vectors](#1-the-overall-vectors) · [2 hard things](#2-the-hard-things) · [3 chain of events](#3-the-chain-of-events) · [4 gathering](#4-gathering) · [5 release and recoil](#5-release-and-recoil) · [6 impact](#6-impact) · [7 gravity, drag, bounce](#7-gravity-drag-bounce) · [8 curves](#8-curves) · [9 declared events](#9-declared-events)

A viewer does not see a law or a number, they see a force: something pulls, something pushes back, something lands. The order never changes:

**overall force → the hard things it meets → the forces that answer → which component each force drives → path, curve and timing of the particles.**

The other way round, from particles to a story about them, gives motion that moves but pushes nothing. When a motion looks wrong, the force is usually missing, reversed, or on the wrong frame. All seconds here need `"clock": "seconds"` in `space`.

## 1. The overall vectors

The Motion step has named the forces on the picture. Here they get depth, an order and a strength.

1. **Main vector**, in one sentence: "the staff pushes a beam into the chest". Start, end, direction, peak. Evidence, in this order: the longest straight mass, the line from source to target, the lean of the character, the side the streaks thin out toward, the lit side of the target.
2. **What feeds it**: a gathering at the point where the main vector starts.
3. **What answers it**: recoil at the start, splash off the surface at the end, pressure around both.
4. **What always acts**: weight on heavy pieces, lift on hot gas.
5. **Rank them.** Main 10, recoil about half of it, a peak impact 7–8, pressure 3, weight and lift 1–2.

A camera that rushes in is a force of the shot, not of the effect: it makes everything grow and slide outwards. Subtract it before measuring any speed, note it, and hand its path to the creator step (`../vfx-bbox/scripts/steady.py --effect`).

| kind | Direction | Motion it produces | Curve |
|---|---|---|---|
| `push` | `at` → `to` | `along` | constant |
| `pull` | all sides into `at` | `converge` | slow, then faster and faster |
| `react` | against `of`, at its start | `recoil`, hollow cone | full at once, then braked |
| `hit` | off the solid in `on`, mirrored on its surface. No solid: straight back | `burst` in a wide cone | full at once, then braked |
| `spread` | along the surface of the solid in `on`, away from the contact | `burst` in a flat ring, `floor: "none"` | full at once, then braked |
| `blast` | out of `at`, all sides | `burst` | full at once, then braked |
| `swirl` | round the axis through `at`, one way. `wind` names an entry of `space.winds` | `cyclone` | faster towards the axis and when it tightens |
| `weight` | down | `burst` with gravity 9.8, bounce | falls |
| `lift` | up | `rise` | climbs, slowing |

- `peaks` are the seconds where a force is strongest. `react` takes time and peaks from the vector it answers. Each peak of a `push` needs a `fire` event, each peak of a `hit` an `impact` event ([section 9](#9-declared-events)).
- Every component lists the forces that move it, `"force": ["F2", "F4"]`, its own first. An emitter that names a force may leave out `law`, `aim`, `drag`, `cone` and `time`: they are read off the vector. `"peak": 0` puts its births on the first peak. What is written wins.
- A component that no force moves does not belong in the effect. A force that moves nothing was seen by nobody.
- A push whose source is never in the picture (meteor, laser from orbit) gets `"offscreen": 1`: no source solid and no `react` are asked for.

`check` compares every particle with its vector: the angle for `push`, `react`, `hit`, `lift`, in or out for `pull` and `blast`, the acceleration for `weight`, and births outside the time of the force. The page draws the vectors over the picture and in 3D, so the reading can be judged before any particle.

## 2. The hard things

Would a thrown stone bounce off it or stop in it? Floor, wall, rock, the body that is hit, the caster, the weapon that fires, a shield while it blocks, a wall of ice from the second it stands: solid. Light, smoke, fire, a magic circle, the beam and the trail: not solid. Two streams that meet: a `blast` at the meeting point.

| `gives` | The thing | What must exist for it |
|---|---|---|
| `recoil` | whatever fires: staff, barrel, hand | a `react` vector with `on` |
| `splash` | hard surface facing the push | a `hit` vector with `on` |
| `spread` | large surface, or a push at a slant | a `spread` vector with `on` |
| `bounce` | floor, wall | an emitter with `floor: "bounce"` |
| `knock` | light or loose body | `jolt` on the solid, one entry per hit |
| `crack` | brittle thing, floor under a strong blow | `shows`: the component that draws the marks |
| `stop` | everything opaque | nothing goes through, measured on every particle |

| `matter` | Example | Splash back | Loose pieces |
|---|---|---|---|
| `hard` | stone, metal, armour, ice | strong, up to the size of the push | bounce |
| `brittle` | glass, thin ice, clay | medium, plus its own shards | bounce low |
| `soft` | flesh, cloth, mud, snow | weak, under half of the push. It dents and is pushed instead | stop dead |

`hold`: `fixed` never moves, `heavy` a few centimetres, `held` kicks and returns with the arm, `loose` flies off.

Tie each reaction to its body: `{"id": "F3", "kind": "hit", "of": "F0", "on": "BODY", …}`. **The angle of the hit decides how it splits**, `check` prints it for every push:

| Angle to the surface normal | Reads as | Reactions |
|---|---|---|
| under 30° | head-on | strong `hit`, strong `knock`, a round flash |
| 30–60° | slanted | `hit` to the mirrored side plus `spread` ahead |
| over 60° | glancing | mostly `spread` ahead and sparks along the surface, hardly any `knock` |

`"field": {"radius": 1.8}` on a vector says how far it is felt; a `blast` presses on every solid within it. A `solid` line with BAD means: a push lands and nothing answers, the source is not pushed back, a declared reaction has no vector, pieces fly through the body, or the main force meets nothing. Fix the plan. `"through": ["BODY"]` is only for something that really passes: frost growing inside, a piercing shot.

## 3. The chain of events

One line per event, in order, each with a place and a second: what pushes, on what, which way, and what pushes back.

| # | Force | Where | What the viewer must see |
|---|---|---|---|
| 1 | **Pull** | staff, hand, core | everything travels **into** the sink, faster and faster |
| 2 | **Hold still** | sink | 1–3 frames with almost nothing. The quiet makes the release strong |
| 3 | **Release** | muzzle | the shot leaves on one exact frame |
| 4 | **Recoil** | muzzle, backwards | on that same frame matter and weapon jump **against** the shot |
| 5 | **Travel** | muzzle → target | constant speed for a beam or bolt |
| 6 | **Impact** | target | on the frame the front arrives, never before. Splash comes back toward the shooter |
| 7 | **Sustain** | muzzle, target | while the push lasts, a weaker recoil and a weaker splash last too |
| 8 | **Peak** | muzzle, then target | a last surge, second kick, then the strongest impact |
| 9 | **Linger** | target | the peak stays readable while the beam is on, 0.5–1 s |
| 10 | **Stop** | muzzle first | the source closes, the tail runs out to the target. No new impact after this |
| 11 | **Settle** | everywhere | stones land, sparks die, hot smoke climbs, cold vapour sinks and creeps |

Not every effect has all eleven. None may be out of order.

**Nothing orbits a character unless a force holds it there** (shield, aura, summon). During a gathering a circle says "idle", during a shot it hides the recoil. Bands round the body in the picture are the path into the sink or the backwash of the shot.

## 4. Gathering

- Law `converge`, or `fly` with `kind: "pull"` for measured particles. The sink is the thing that will release the energy, not the body of the character.
- Curve `u^p`, p 2.1–2.6: the last third covers more ground than the first two. Constant speed is a conveyor belt.
- **Look for arms first.** A few broad bands that wind into the sink are law `vortex`: `arms` as counted, `turn` 150–260°, `depth` 0.3–0.6 of the radius. A spiral reads as pull as long as every point comes closer all the time.
- Without structure (motes, chips) `turn` 25–60° bends the path. Over about 120° a loose piece seems to orbit.
- **Ribbons are stream lines of one field**: the same sense of twist, neighbours nearly parallel. Vary length, width, start and speed. A random bend for each is tangled wire.
- Two or three layers of different reach, some from behind the character (`aim: "away"`).
- Close with a squeeze, short and all at once, then the quiet beat. Nothing is still outside when the shot leaves.

## 5. Release and recoil

The shot carries momentum forward, so the same instant carries momentum backward. Without it the beam looks switched on.

- Matter: law `recoil`. `hollow` 18–26° leaves room for the character, `cone` 55–65°. A burst at the release and at the last surge, a thin stream while the beam is on. Its ribbons follow one field too.
- Weapon: `kick` on what is mounted there. Full distance after 1/24 s, comes back damped. `hold` 0.3–0.4 keeps it back while the thrust lasts.
- One pressure ring backwards per kick: law `along`, `aim: "away"`, `reach` 1.8–2. Sparks round the muzzle lean back too: `recoil`, `cone` 100–115.
- Size it below the shot, 1.6–2.4 m for a 7 m beam (EXP). If it covers the character, widen `hollow` before cutting the count.

## 6. Impact

The **contact frame** is release + distance / speed. A 7 m beam that takes 0.17 s contacts 2 frames after release at 12 fps. Put births at `[contact - 0.02, contact - 0.002]` so that the burst is visible on that frame. One frame later feels late.

| Layer, all born on the contact frame | Law | Life | Notes |
|---|---|---|---|
| Core flash | `ball` | largest on the contact frame | never fades in |
| Spikes | `burst`, ribbon | 0.17–0.45 s | longest reach, gone first |
| Shock ring | `ring` | 0.3–0.4 s | faces the shot, not the camera |
| Splash back | `burst`, cone 110–125 toward the shooter | 0.3–0.6 s | 80 % of the sparks |
| Punch through | `burst`, `aim: "away"`, cone about 55 | 0.2–0.35 s | 15–20 % |
| Second sparks | `burst`, `floor: "bounce"` | 0.6–1.7 s | these make the impact stay |
| Ground dust | `burst` from the foot, `cone` 84 on `up`, `swell` | 0.6–1.5 s | `fade_in` about 0.1 |
| Stones | `burst`, `gravity: 9.8`, `floor: "bounce"` | 0.9–2 s | from the ground, not from the flash |
| Hot smoke | `rise` | 1–1.6 s | starts when the flash is over |
| Cold vapour | `burst` for 0.2 s, then `seep` | 1.5–4 s | slides down the body and along the floor |

- The anchor lies on the surface. Pieces born inside are first drawn through the skin.
- **Several impacts need a ranking.** First contact clear, the ones between small, the peak at least twice the others.
- **While a beam pushes, the target keeps splashing**, less matter, same directions. The last impact lands while the beam is still on and stays 0.5–1 s. At the moment of closing it reads as a separate event.
- **A state the hit slowly causes** (freezing, burning, petrifying) belongs to the push that feeds it. It starts small at the contact, its edge advances as long as the push lasts, the last gap closes when the push ends, and after that nothing of it grows. That goes for the layer on the body (`coat`), the patch on the floor, cracks and spikes.

## 7. Gravity, drag, bounce

| Matter | gravity m/s² | drag | floor | Reason |
|---|---|---|---|---|
| Spikes, streaks | 0–4 | 3–4 | die | gone before they fall |
| Sparks | 3–7 | 3–5 | die, or bounce for 1 in 3 | air brakes them first |
| Stones, metal | 9.8 | 0–1.6 | bounce | a clean arc. Strong drag turns them into foam |
| Ground dust | 0 | 3 | – | rides the pressure, stops, spreads |
| Hot smoke | upward, law `rise` | – | – | slows as it mixes |
| Cold vapour | down 0.1–0.5 m/s, law `seep` | 2 | creeps | heavier than air, hugs the body, torn at its rim |

- Something thrown to a known place: `scripts/curve.py throw`. Do not tune a random `burst` until it happens to hit.
- A fall takes `sqrt(2h/9.8)`: 0.45 s from 1 m, 0.62 s from 1.9 m.
- `bounce` 0.3 gives 9 % of the height on the first rebound: one visible hop, then rest. `slip` 0.5–0.6 is what is left of the sideways speed after a contact.
- Lower gravity only to make the whole scene slow, never for one stone.

## 8. Curves

`u` is the age from 0 to 1, the value is the share of the way.

| Curve | Formula | u = .1 / .25 / .5 / .75 | Force | Use |
|---|---|---|---|---|
| `drag` k 3 | `(1-e^(-ku))/(1-e^(-k))` | .27 / .56 / .82 / .94 | thrown, braked by air | sparks, dust, recoil (k 4) |
| `pull` p 2.4 | `u^p` | .00 / .04 / .19 / .50 | attraction | gathering, implosion |
| `blast` | `1-(1-u)^3` | .27 / .58 / .88 / .98 | pressure front | shock ring, swelling |
| `plume` | `u^.75` | .18 / .35 / .59 / .81 | hot gas | smoke, embers |
| `thrust` | full at 1/24 s, damped return | in seconds: .04 → 1, .1 → .48, .2 → -.06, .4 → 0 | recoil of a mass | weapon, circle, camera |
| constant | `u` | .10 / .25 / .50 / .75 | nothing | beam flow, projectiles |
| fall | `v·t - g·t²/2` | – | weight | stones |

Three questions settle a curve: **where is the force largest** (the motion is fastest just after it), **does anything stop it** (drag gives a long tail, the floor a corner, nothing a straight line), **what is it made of** (light brakes, heavy falls, hot climbs). Exact keys, paths and throws: [curves.md](curves.md).

Wrong choices: ease-in-out on a burst, linear on sparks, overshoot on something that is pulled, ease-out on a gathering, one life for all particles.

**Opacity is a curve too.** Only what is born inside a flash starts at full opacity. Everything else grows for 0.05–0.15 s, and nothing jumps by more than about 45 % in 1/60 s.

## 9. Declared events

`vectors` say which way and how strong, `forces` say what must happen at which second. `check` measures the built motion against them, one OK or BAD line per event.

```json
"forces": [
  {"id": "GATHER", "kind": "gather", "name": "Drawn into the staff", "at": "MUZ", "comp": ["CHG"], "time": [0.08, 2.42]},
  {"id": "FIRE",   "kind": "fire",   "name": "Release and kick", "at": "MUZ", "toward": "HIT", "comp": ["BEM"], "recoil": ["REC"], "time": 2.5},
  {"id": "TOUCH",  "kind": "impact", "name": "First contact", "at": "HIT", "comp": ["HIT", "GND"], "time": 2.667, "while": "BEM", "linger": 0.3},
  {"id": "SURGE",  "kind": "fire",   "name": "Last surge", "at": "MUZ", "toward": "HIT", "comp": ["BEM"], "recoil": ["REC"], "time": 4.417, "again": 1},
  {"id": "LAST",   "kind": "impact", "name": "Last impact", "at": "HIT", "comp": ["HIT", "GND"], "time": 4.583, "while": "BEM", "linger": 0.7, "strongest": 1},
  {"id": "OFF",    "kind": "stop",   "name": "Beam closes", "at": "MUZ", "comp": ["BEM"], "time": 5.5, "residue": ["pebble"]},
  {"id": "FALL",   "kind": "fall",   "name": "Stones fall", "at": "FOOT", "comp": ["GND"], "match": ["DB*", "pebble"], "time": [2.5, 7.2], "g": 9.8}]
```

| kind | Passes when |
|---|---|
| `gather` | 93 % of the way goes inward, the last third is over 1.4 times faster than the first, under 3 % is still outside at the end, nothing uses `orbit` |
| `fire` | the shot starts within one frame of `time`. The recoil starts there too, points backwards (mean cosine under -0.5) and is over 2.5 times faster early than late. With `again` the shot is already on and carries over 1.6 times the usual matter |
| `spin` | at least 95 % of what `comp` shows goes round the same way all the `time`, never thins below 60 % of its mean, is over 1.15 times faster at the end than in the middle, and 0.6 s later under 35 % is left |
| `impact` | more than twice the usual births on that frame, over 2.5 times faster early than late. With `while` the shot is at the target on that frame and still on for `linger` seconds. `strongest` compares it with the other impacts |
| `stop` | under 30 % of the shot is left after `within` (0.3 s), not counting `residue`. No impact comes later |
| `fall` | the median acceleration is within 30 % of `g`, nothing goes through the floor |

A BAD line names the broken force. Change the emitter, not the threshold.
