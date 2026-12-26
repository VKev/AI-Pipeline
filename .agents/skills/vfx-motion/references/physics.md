# Forces, impact and curves

Read this before writing components or emitters. A viewer does not see a law or a number, they see a force: something pulls, something pushes back, something lands. The order never changes:

**overall force vector → the hard things it meets → the forces that answer it → which component each force drives → path, curve and timing of the particles.**

Going the other way, from particles to a story about them, gives motion that moves but pushes nothing. When a motion looks wrong, the force is usually missing, reversed, or on the wrong frame.

All numbers here need `"clock": "seconds"` in `space`, so `time` and `life` are seconds as shown on the page.

## 1. Draw the overall vectors first

Do this before naming components, on the picture itself.

1. **Find the main vector.** Ask what the attack does in one sentence: "the staff pushes a beam into the chest of the monster". That gives a start, an end, a direction and a peak. Evidence in the picture, in this order: the longest straight mass, the line between the source and what was hit, the lean of the character, the side the streaks thin out toward, the side of the target that is lit. If two readings are possible, write both and say which one was chosen.
2. **Find what feeds it.** Something has to gather, wind up or load. Where does that energy go in? It is the same point where the main vector starts.
3. **Find what answers it.** At the start: recoil against it. At the end: splash back from the surface. Around both: pressure in all directions.
4. **Add what always acts.** Weight on heavy pieces, lift on hot gas.
5. **Rank them.** The main vector is 10. Everything else is lower. Recoil about half of it, a peak impact 7–8, pressure 3, weight and lift 1–2.

Write them as `vectors`, the main one first:

```json
"vectors": [
  {"id": "F0", "main": 1, "kind": "push", "name": "Beam từ gậy tới ngực quái", "at": "MUZ", "to": "HIT", "time": [2.5, 5.5], "peaks": [2.5, 4.42], "strength": 10, "why": "Cả ba ảnh đều dồn về trục này."},
  {"id": "F1", "kind": "pull",   "name": "Hút năng lượng về gậy", "at": "MUZ", "of": "F0", "time": [0.08, 2.42], "strength": 4, "why": "Nạp cho lực chính, tâm hút là đầu gậy."},
  {"id": "F2", "kind": "react",  "name": "Giật ngược ra sau gậy", "of": "F0", "strength": 5, "why": "Beam đẩy tới thì gậy bị đẩy lui."},
  {"id": "F3", "kind": "hit",    "name": "Dội lại từ ngực quái", "of": "F0", "time": [2.67, 5.67], "peaks": [2.67, 4.58], "strength": 8, "why": "Thân cứng, vật chất dội về phía người bắn."},
  {"id": "F7", "kind": "weight", "name": "Trọng lực kéo đá", "at": "FOOT", "of": "F3", "time": [2.67, 7.17], "strength": 2, "why": "Đá nặng."}]
```

| kind | Direction | Motion it produces | Curve |
|---|---|---|---|
| `push` | `at` → `to` | `along` | constant |
| `pull` | all sides into `at` | `converge` | slow, then faster and faster |
| `react` | against `of`, at its start | `recoil`, hollow cone | full at once, then braked |
| `hit` | off the solid named in `on`, mirrored on its surface. Straight back when no solid is given | `burst` in a wide cone | full at once, then braked |
| `spread` | along the surface of the solid named in `on`, away from the contact | `burst` in a flat ring, `floor: "none"` | full at once, then braked |
| `blast` | out of `at`, all sides | `burst` | full at once, then braked |
| `weight` | down | `burst` with gravity 9.8, bounce | falls |
| `lift` | up | `rise` | climbs, slowing |

`react` takes its time and peaks from the vector it answers. `peaks` are the seconds where the force is strongest. Each peak of a `push` needs a `fire` event and each peak of a `hit` an `impact` event in `forces`.

**Then go down to detail.** Give every component the forces that move it, `"force": ["F2", "F4"]`, the first one is its own force. Give an emitter `"force": "F4"` when it obeys another one. An emitter that names a force may leave out `law`, `aim`, `drag`, `cone` and `time`: they are read off the vector, and `"peak": 0` puts its births on the first peak. Whatever is written wins.

```json
{"id": "giat", "force": "F2", "peak": 0, "count": 34, "radius": 2, "shape": "ribbon", "size": 0.05, "life": [0.35, 0.6]}
```

A component that no force moves does not belong in the effect. A force that moves nothing was not seen by anyone.

`render` measures the direction of every particle and compares it with its vector: the angle for `push`, `react`, `hit` and `lift`, in or out for `pull` and `blast`, the acceleration for `weight`, and births outside the time of the force. The page draws the vectors over the picture and in 3D (button "Vector lực"), so the reading of the force can be judged before any particle.

## 2. Name the hard things

A force only shows its size when something stands in its way. Before writing the reactions, list what is solid in `solids`. Every reaction then has a body it comes off, a point and a direction, instead of a guess.

**Is it solid?** Ask: would a thrown stone bounce off it or stop in it?

| Solid | Not solid |
|---|---|
| floor, wall, rock, pillar | light, glow, halo |
| the body that is hit, the caster, a shield held in front | smoke, mist, fire, dust |
| weapon, staff, barrel, launcher | magic circle, aura, telegraph on the floor |
| a wall of ice or stone the skill creates, from the second it is there | the beam, the slash, the projectile's trail |

An energy shield counts as solid while it blocks. A stream of matter that hits another one is no solid: use a `blast` at the meeting point.

**What does it give back?** This is the part that makes the hit. Pick from what the thing is and how it stands:

| `gives` | The thing | What must exist for it |
|---|---|---|
| `recoil` | whatever fires: staff, barrel, hand, body | a `react` vector with `on` |
| `splash` | hard surface facing the push | a `hit` vector with `on` |
| `spread` | large surface, or a push that lands at a slant | a `spread` vector with `on` |
| `bounce` | floor, wall | an emitter with `floor: "bounce"` |
| `knock` | light or loose body | `jolt` on the solid, one entry per hit |
| `crack` | brittle thing, or a floor under a strong blow | `shows`: the component that draws the marks |
| `stop` | everything opaque | nothing goes through, measured on every particle |

| `matter` | Example | Splash back | Loose pieces |
|---|---|---|---|
| `hard` | stone, metal, armour, ice | strong, up to the size of the push | bounce |
| `brittle` | glass, thin ice, clay | medium, plus its own shards | bounce low |
| `soft` | flesh, cloth, mud, snow | weak, under half of the push. The thing dents and is pushed instead | stop dead |

`hold` says why it moves or not: `fixed` never, `heavy` a few centimetres, `held` kicks and returns with the arm, `loose` flies off.

```json
"solids": [
  {"id": "SAN",  "name": "Sàn đá",    "shape": "plane",   "at": "FOOT", "matter": "hard", "hold": "fixed", "gives": ["stop", "bounce", "spread"], "why": "Mảng băng nằm phẳng trên sàn."},
  {"id": "QUAI", "name": "Thân quái", "shape": "capsule", "at": "FOOT", "height": 2.5, "radius": 0.55, "matter": "hard", "hold": "heavy", "gives": ["stop", "splash", "knock"], "jolt": [{"time": 2.67, "dist": 0.03}, {"time": 4.58, "dist": 0.07}], "why": "Gai băng đều dội ngược từ đây."},
  {"id": "GAY",  "name": "Gậy",       "shape": "capsule", "from": "MUZ", "to": [-2.3, 0.1, 1.9], "radius": 0.04, "matter": "hard", "hold": "held", "gives": ["recoil"], "why": "Tia ra từ đầu gậy."}]
```

Then tie each reaction to its body: `{"id": "F3", "kind": "hit", "of": "F0", "on": "QUAI", …}`. The direction now comes from the surface: a push that lands at a slant leaves at the mirrored slant, a round body scatters it.

**The angle of the hit decides how it splits.** `render` prints it for every push.

| Angle to the surface normal | Reads as | Reactions |
|---|---|---|
| under 30° | head-on | strong `hit`, strong `knock`, a round flash |
| 30–60° | slanted | `hit` to the mirrored side plus `spread` ahead |
| over 60° | glancing | mostly `spread` ahead and sparks along the surface, hardly any `knock` |

**A force has a reach.** `"field": {"radius": 1.8}` on a vector says how far from its axis or centre it is felt. `blast` presses on every solid within that radius. Without it the page shows the reach measured on the particles. Pieces that start or travel far outside a declared field are reported.

`render` prints one `solid` line each. BAD means: a push lands and nothing answers, the source fires and is not pushed back, a declared reaction has no vector, pieces fly through the body, or the main force meets nothing at all. Fix the plan. Use `"through": ["QUAI"]` on an emitter only for something that really passes, for example frost that grows inside the body or a piercing shot.

## 3. Write the chain of events

One line per event, in order, each with a place and a second. Every line answers: what pushes, on what, which way, and what pushes back.

| # | Force | Where | What the viewer must see |
|---|---|---|---|
| 1 | **Pull** | sink (staff, hand, core) | everything travels **into** the sink, faster and faster, along the arms the picture shows if it shows any |
| 2 | **Hold still** | sink | 1–3 frames with almost nothing. The quiet makes the release read as strong |
| 3 | **Release** | muzzle | the shot leaves on one exact frame |
| 4 | **Recoil** | muzzle, backwards | on that same frame, matter and the weapon jump **against** the shot |
| 5 | **Travel** | muzzle → target | constant speed for a beam or bolt. Nothing eases on the way |
| 6 | **Impact** | target | on the frame the front arrives, never before. Splash comes back toward the shooter |
| 7 | **Sustain** | muzzle and target | while the push lasts, a weaker recoil and a weaker splash last too |
| 8 | **Peak** | muzzle, then target | a last surge: more matter, second kick, then the strongest impact when the surge arrives |
| 9 | **Linger** | target | the peak stays readable while the beam is still on, 0.5–1 s |
| 10 | **Stop** | muzzle first | the source closes first, the tail runs out to the target. No new impact after this |
| 11 | **Settle** | everywhere | gravity, drag and heat finish the job: stones land, sparks die, hot smoke climbs, cold vapour sinks and creeps |

Not every effect has all eleven. None of them may be out of order.

**Nothing orbits a character unless a force holds it there** (a shield, an aura, a summon). During a gathering, a circle says "idle" while the viewer waits for "pull". During a shot, a circle hides the recoil. If the picture shows bands around the body, read them as the path into the sink or as the backwash of the shot, and rebuild them that way.

## 4. Pull: gathering

- Law `converge`, or `fly` with `kind: "pull"` for measured particles. The sink is the thing that will release the energy, not the body of the character.
- Curve `u^p`, p 2.1–2.6. The last third covers more ground than the first two thirds. Constant speed looks like a conveyor belt.
- **Look for arms first.** If the picture shows a few broad bands that wind into the sink, use law `vortex`: `arms` as counted, `turn` 150–260°, `depth` 0.3–0.6 of the radius. A spiral reads as pull as long as every point comes closer all the time and speeds up. It reads as idle orbiting only when the radius stays the same.
- `converge` is for what has no structure: motes, chips, a few loose strands. There `turn` 25–60° bends the path. Over about 120° a loose piece reads as orbiting. A tight spiral with more turn is fine only inside 0.5 m of the sink. The turning speeds up near the sink by itself, like a skater pulling the arms in.
- Two or three layers with different reach: far ribbons, near ribbons, motes. Some must come from behind the character (`aim: "away"`).
- Close with a squeeze: short, close, all at once, then the quiet beat. Every birth ends early enough that nothing is still outside when the shot leaves.

## 5. Release and recoil

Action and reaction: the shot carries momentum forward, so the same instant carries momentum backward. Without it the beam looks switched on.

- Matter: law `recoil`, a cone opening backwards. `hollow` 18–26° leaves room for the character to stand in it, `cone` 55–65°. Two bursts of it, at the release and at the last surge, plus a thin stream while the beam is on.
- Weapon: `kick` on what is mounted there (magic circle, muzzle flash). It is at full distance after 1/24 s and comes back damped. `hold` 0.3–0.4 keeps it pushed back while the thrust lasts, until `until`.
- One pressure ring backwards per kick: law `along`, `aim: "away"`, `reach` 1.8–2.
- Sparks around the muzzle lean backwards too: law `recoil`, `cone` 100–115.
- Size the recoil below the shot. About 1.6–2.4 m for a 7 m beam. If it covers the character, widen `hollow` before cutting the count.

## 6. Impact

The **contact frame** is the frame the front arrives: release + distance / speed. A 7 m beam that takes 0.17 s contacts 2 frames after release at 12 fps. Put the births at `[contact - 0.02, contact - 0.002]`, so the burst is already visible on that frame. A burst that starts on the frame after feels late.

Build it in layers, all born on the contact frame unless a delay is given:

| Layer | Law | Life | Notes |
|---|---|---|---|
| Core flash | `ball` | largest on the contact frame, then smaller | never fades in |
| Spikes | `burst`, ribbon | 0.17–0.45 s | longest reach, gone first |
| Shock ring | `ring` | 0.3–0.4 s | faces the direction of the shot, not the camera |
| Splash back | `burst`, cone 110–125 toward the shooter | 0.3–0.6 s | 80 % of the sparks |
| Punch through | `burst`, `aim: "away"`, cone about 55 | 0.2–0.35 s | 15–20 % |
| Second sparks | `burst`, `floor: "bounce"` | 0.6–1.7 s | these make the impact stay |
| Ground dust | `burst` from the foot, `cone` 84 on `up`, `swell` | 0.6–1.5 s | contact to +0.05 s, `fade_in` about 0.1 |
| Stones | `burst` with `gravity: 9.8`, `floor: "bounce"` | 0.9–2 s | from the ground, not from the flash |
| Hot smoke | `rise` | 1–1.6 s | starts when the flash is over |
| Cold vapour | `burst` for 0.2 s, then `seep` | 1.5–4 s | torn off by the blow, then slides down the body and along the floor |

- Declare the body as a solid and put it in `on` of the `hit` vector: matter then leaves as the mirror of the way it came in, for a floor, a wall and a round body alike. Pieces thrown by `burst` and `recoil` collide with it, streams made by `along` end on it.
- Put the anchor on the surface, not inside the body. Pieces born inside are first drawn through the skin.
- **Several impacts need a ranking.** First contact is clear, the ones in between are small, the peak is at least twice the others. If they are equal, none of them is an impact.
- **While a beam pushes, the target keeps splashing.** Less matter, same directions.
- **The last impact lands while the beam is still on**, stays 0.5–1 s, and only then does the beam close. An impact at the moment of closing reads as a separate event, one after it has no cause.

**A state that the hit slowly causes** (freezing, burning, petrifying) belongs to the push that feeds it, not to the first contact. It starts small at the contact, its edge advances for as long as the push lasts, and the last gap closes when the push ends. A longer beam therefore means a slower edge, never a finished target with the beam still pouring on it. After the end nothing of it grows. Spread every piece over that time: the layer on the body (law `coat`), the patch on the floor, cracks, spikes. The strongest impact may push the edge forward, but it must leave something to close. The `vector` line prints when the layer closes next to the end of its push.

## 7. Gravity, drag, bounce

| Matter | gravity m/s² | drag | floor | Reason |
|---|---|---|---|---|
| Spikes, streaks | 0–4 | 3–4 | die | light and gone before they fall |
| Sparks | 3–7 | 3–5 | die, or bounce for 1 in 3 | light, air brakes them first |
| Stones, metal | 9.8 | 0–1.6 | bounce | heavy: a clean arc. Strong drag turns them into foam |
| Ground dust | 0 | 3 | – | rides the pressure, then stops and spreads |
| Hot smoke, steam of fire | upward, law `rise` | – | – | hot, slows as it mixes |
| Cold vapour: ice, dry ice, night fog | downward 0.1–0.5 m/s, law `seep` | 2 | creeps | heavier than air. It hugs the cold body, rolls over the edge, spreads on the floor and is torn at the rim |

- A fall takes `sqrt(2h/9.8)`: 0.45 s from 1 m, 0.62 s from 1.9 m. Check a landing against this.
- `bounce` 0.3 gives 9 % of the height on the first rebound and under 1 % on the second. One visible hop, then rest. `slip` 0.5–0.6 is what is left of the sideways speed after each contact.
- Lower gravity only to make the whole scene slow. Never for one stone.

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

Three questions settle a curve:

1. **Where is the force largest?** The motion is fastest just after it. Explosion: at the start. Attraction: at the end.
2. **Does anything stop it?** Drag gives a long tail, the floor gives a corner, nothing gives a straight line.
3. **What is it made of?** Light things brake, heavy things fall, hot things climb.

Common wrong choices: ease-in-out on a burst (takes the hit away), linear on sparks (no air), overshoot on something that is pulled (it cannot pass the sink), ease-out on a gathering (it dies before the release), the same life for all particles (they stop together, as a shell).

**Opacity is a curve too.** Only things born inside a flash start at full opacity. Everything else grows for 0.05–0.15 s, and nothing jumps by more than about 45 % in 1/60 s. Lightning lives 0.12–0.2 s and fades over most of it. At 0.05 s it is a flicker.

## 9. Declare the events and let the script check them

`vectors` say which way and how strong, `forces` say what must happen at which second.

```json
"forces": [
  {"id": "GOM",  "kind": "gather", "name": "Lực thu về gậy", "at": "MUZ", "comp": ["CHG"], "time": [0.08, 2.42]},
  {"id": "BAN",  "kind": "fire",   "name": "Bắn, giật ngược", "at": "MUZ", "toward": "HIT", "comp": ["BEM"], "recoil": ["REC"], "time": 2.5},
  {"id": "CHAM", "kind": "impact", "name": "Chạm lần đầu", "at": "HIT", "comp": ["HIT", "GND"], "time": 2.667, "while": "BEM", "linger": 0.3},
  {"id": "DON",  "kind": "fire",   "name": "Dồn lực cuối", "at": "MUZ", "toward": "HIT", "comp": ["BEM"], "recoil": ["REC"], "time": 4.417, "again": 1},
  {"id": "CUOI", "kind": "impact", "name": "Impact cuối", "at": "HIT", "comp": ["HIT", "GND"], "time": 4.583, "while": "BEM", "linger": 0.7, "strongest": 1},
  {"id": "TAT",  "kind": "stop",   "name": "Beam tắt", "at": "MUZ", "comp": ["BEM"], "time": 5.5, "residue": ["soi"]},
  {"id": "ROI",  "kind": "fall",   "name": "Đá rơi", "at": "FOOT", "comp": ["GND"], "match": ["DB*", "soi"], "time": [2.5, 7.2], "g": 9.8}]
```

`render` measures the built motion and prints one OK or BAD line per force. The page shows the same table with the curves.

| kind | Passes when |
|---|---|
| `gather` | 93 % of the way goes inward, the last third is over 1.4 times faster than the first, under 3 % is still outside at the end, nothing uses `orbit` |
| `fire` | the shot starts within one frame of `time`. The recoil starts there too, points backwards (mean cosine under -0.5) and is over 2.5 times faster early than late. With `again` the shot is already on and must carry over 1.6 times the usual matter |
| `impact` | more than twice the usual births on that frame, over 2.5 times faster early than late. With `while` the shot is at the target on that frame and still on for `linger` seconds. `strongest` compares it with the other impacts |
| `stop` | under 30 % of the shot is left after `within` (0.3 s), not counting `residue`. No impact comes later |
| `fall` | the median acceleration is within 30 % of `g`, nothing goes through the floor |

A BAD line names the force that is broken. Change the emitter, not the threshold. A green table does not prove that the motion is beautiful: play it at full speed and at quarter speed.

## 10. Small strokes: lightning, rays, thorns, sparks

The big components carry the force, the small strokes show that it is electric, hot or soft. They need their own timing. Read the families from the bbox report and write one entry each:

```json
"small": {
  "bolt-blue": {"where": "Tay sau và vỏ beam, luôn nằm trước thứ nó bám", "force": "F2", "grow": 0.02, "life": [0.16, 0.28], "hold": "redraw", "die": "thin",
                "every": "tia khác bật sau 0,1–0,2 s ở chỗ khác", "branch": "Ra cùng khung với thân, tắt trước một nhịp"},
  "hairline":  {"where": "Mặt sau vòng phép", "force": "F3", "grow": 0.02, "life": [0.16, 0.34], "hold": "redraw", "die": "fade", "after": "bolt-blue", "lag": 0.05}
}
```

| kind | grow (s) | life (s) | While visible (`hold`) | Never |
|---|---|---|---|---|
| `bolt`, `thread` | up to 0.035, whole in one or two frames | 0.08–0.45 | `redraw`: one flash, one weaker flash, then thinner. The next one has another shape and place | grow slowly from the root, slide sideways, scroll a texture |
| `bend` | up to 0.06 | 0.1–0.5 | `redraw`, or `crawl` along its carrier | pulse in width as a whole |
| `fork` | up to 0.08 | 0.14–0.5 | `cool`: white to rim colour, the width closes | fly off its root |
| `thorn` | up to 0.08 | 0.12–0.8 | `stab` out, then shrink to the root | rotate around the source |
| `ray` | 0.05–0.5 | 0.35–3.5 | `breathe`, `drift`, `open`; neighbours overlap by half | pop in or out |
| `silk` | 0.05–1.5 | 0.3–6 | `flow` along the curve | stand still for more than 3 frames |
| `spindle` | up to 0.05 | 0.1–2.5 | `fly` and brake, `fall` | constant speed |
| `mark` | up to 0.6 | 0.1–6 | `ride` or `turn` with its carrier | a motion of its own that contradicts the carrier |

- `where`: what the root hangs on, and whether the stroke lies in front of it or behind.
- `branch`: branches come out on the same frame as the trunk and die one step earlier because they are thinner. Required when the anatomy has branches.
- `after` and `lag`: small answers big. The trunk first, hairlines a few hundredths later.
- `die`: `thin`, `tip`, `gap`, `cool`, `open`, `shrink`, `fade`, `break`.
- Spread the births. Five bolts on one frame are one bolt. Use uneven gaps and let the strong beats of the main vector carry a cluster of two to four.
- Strokes on a character are few and short. More than two at once on the body hides the pose.

### Masses: smoke, ice, plates

| kind | grow (s) | life (s) | While visible (`hold`) | Never |
|---|---|---|---|---|
| `plume` | 0.1–1.5 | 0.6–8 | `curl`, `seep`, `drift` | keep one outline for its whole life, leave at the same speed as its neighbour, be a ball |
| `haze` | 0.2–3 | 0.8–10 | `drift`, `seep`, `breathe` | show an edge |
| `swirl` | 0.05–1 | 0.3–4 | `wind` | lose or gain arms, turn both ways |
| `shell`, `plate` | 0.1–6 | up to 12 | `creep` until the push ends, then `still` | appear everywhere at once |
| `hang` | 0.1–3 | up to 12 | `creep`: longer from the root | all grow together, all end at one length |
| `crystal` | 0.02–1.5 | up to 12 | `stab`, then `still`, or `fly` | swell like a balloon |
| `dust` | up to 1 | 0.4–8 | `drift`, `fall` | move against the mass that carries it |
| `prop` | – | whole scene | `still`, `ride` | appear with the effect |

**A wisp has a biography.** Write it in `change` as outlines, because the build makes them one after another:

1. *Birth*: a thick short root on the surface, bright, one crisp side.
2. *Curl*: the end runs ahead and rolls over, the body narrows behind it, a second film slides past the first.
3. *Tear*: holes open where the body is thinnest, the tip splits into fingers.
4. *Dissolve*: root lets go, the remains spread, sink (cold) or climb (hot) and fade over at least a third of the life.

Two neighbours never go through it in step. `vary` says how they differ: side of the curl, speed, life, size, moment of tearing. A row of wisps that all slide outwards at one speed with one frozen drawing is a sheet of stickers, and it is the most common reason why smoke looks flat.

## 11. Look for these by eye

- Hide the particles in your mind and look only at the arrows. Do they tell the attack?
- Freeze the contact frame. Can you tell where the blow came from?
- Turn on "Vật cứng". Does every solid that is hit throw something back, and does nothing come out behind it?
- Freeze two frames before the release. Is it quiet?
- Cover the beam with your hand. Does the muzzle still show which way it fired?
- Turn to 90° and to the top. Is the recoil a cone behind the weapon, or a fan facing the camera?
- Follow one stone from birth to rest.
- Follow one wisp from birth to death. Name its outline at a quarter, half and three quarters of its life. Three times the same word is a sticker.
- Cover the picture and count: arms, wisps, points. Then count in the picture.
