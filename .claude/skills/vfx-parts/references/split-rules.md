# How finished effects are split into parts

**Kind:** Knowledge for the merge test, the split reasons and the cases. Every share, median, quartile and effect name is Experience from the library of one game.

Measured on 367 effects (one Shader Graph copy per effect), 2,437 live parts, 306 of the effects one-shot. Thirty-seven effects of several kinds were also inspected part by part. Numbers describe this library, use them as a guide and not as a law.

Read this when deciding to merge or to split, and to compare the part count of an effect with finished ones.

Contents: [merge test](#merge-test) · [split reasons](#split-reasons) · [usual layers](#usual-layers) · [parts per kind of effect](#parts-per-kind-of-effect) · [cases that are easy to get wrong](#cases-that-are-easy-to-get-wrong) · [lightning, rays, thorns, sparks](#lightning-rays-thorns-sparks) · [detail inside a big shape](#detail-inside-a-big-shape)

## Merge test

Put components in one part when one emitter with random ranges could draw all of them. What one part really contains (427 parts with 5 or more particles, 10th to 90th percentile):

| Property | Median | Three quarters stay under | So |
|---|---|---|---|
| size | 1.4× | 2.4× | moderate size differences are random, not a split |
| speed | 1.7× | 2.9× | same |
| phase of life | 16% | 76% | particles of different age share a part |
| hue | 0 | 0 | colour is almost constant across the particles |

- Count is never a reason to split. One spark part emits 35, 50 or 200 particles.
- Large shapes are the opposite: 1,627 of 2,437 parts draw a single particle. Each big body, ring or decal is normally its own part.
- Different direction inside one radial burst is still one part, **when the pieces share one silhouette** (sparks, chips, dust).
- **Same material is not same shape.** Five wisps of one vapour are five drawings if a viewer can tell them apart. They may share a part, a shader and a motion law only when the part lists every silhouette in `shapes`, and later draws every one of them. "Same smoke, other direction" is how five wisps become one feather pasted fifty times.

Masses follow other rules than sparks:

| Mass | Split | Keep together |
|---|---|---|
| smoke, vapour | rooted wisp / free veil / haze on the floor / snow dust inside: four looks, four clocks | wisps of one root, with their `shapes` |
| ice or stone on a body | silhouette block / pane net with its rim / frost inside panes / things that hang | rim and panes: one drawing, or their lines will not meet |
| ground | plate with its ridges is **one** drawing / blocks that stand on it / vapour above it | ridges and plate. Ridges drawn as separate lines read as lightning |
| thrown water, foam | bursts that start at another moment or place / foam that still sits on the band / single drops | pieces of one burst, whatever their size: sizes only decide the cell of the texture. Foam under the feet is its own burst, it stands in front of the body |
| swirl | arms / loose motes / centre | all arms, their number is the shape |

## Split reasons

Two parts of the same one-shot effect (11,326 pairs) differ in texture 88%, mesh or render mode 78%, size 66%, life 61%, place 58%, hue 52%, start 38%, count 35%, speed 31%, blend 23%. Several differences usually come together. Only 8% of the pairs share both mesh and texture.

| Code | Split when | Why it is done | Seen in |
|---|---|---|---|
| look | silhouette or texture differs: star, puff, dot, chip | one material samples one texture set | nearly everywhere |
| shape | flat on the ground, ring, stretched streak, ribbon, solid, camera facing | needs its own mesh or renderer | ring mesh + billboard + decal in PS_Tetanuchi_ULand_02_SG |
| clock | life differs 2.5× or more, or birth is clearly later | flash 0.03–0.2 s, body 0.2–0.7 s, residue over 0.7 s are tuned apart. 184 of 209 effects with 4+ parts have such a gap | PS_Kaisachi_Ultimate_02_SG: fire 0.47 s, smoke 1.47 s. PS_Hanuman_ULand_02_SG: embers from 0.47 s |
| motion | flies out, falls, rises, expands, spins or stays | one velocity law per emitter | sparks against smoke against ring |
| colour | emits against covers, hot against dark, additive against alpha | blend is per material, and colour is animated per part | see Blend below |
| size | beyond the merge range and looks like another class | separate count, speed and drag | in 12 of 30 spark pairs size differs, in 15 life |
| anchor | muzzle, projectile, impact, ground, weapon, body | separate prefab with its own trigger. 136 of 278 skills have a separate hit prefab | muzzle and hit cues |
| layer | same place and silhouette, other role: core, body, rim, outline, glow | recolour and fade each alone | 53 of 306 effects stack two parts with the same mesh and texture and different colour. PS_Hanuman_UJump_02_SG 07/08 |
| copy | same asset placed by hand at chosen angles or points | the layout is designed, not random | 80 of 306 effects. PS_Vika_Ultimate_03_SG 02/03, claws, crossed arcs |

Blend: bright does not mean additive. Additive share is 46% of glow parts, 22% of rings, 10% of smoke and trails, 9% of flashes, 3% of fire, 2% of sparks. Fire, flashes and sparks are normally alpha with an HDR colour, which keeps crisp cartoon edges over dark smoke. Use additive for soft halos and light on surfaces.

Do not use `copy` for a random radial spray. Use it when each instance has a deliberate place, tilt or start. Every part split for `copy` has its source in `reuse`, see [reuse.md](reuse.md).

## Usual layers

Share of one-shot effects that have the family, parts per effect when present, median start and life. Families were guessed from texture names, so treat them as approximate.

| Family | Effects | Parts | Start s | Life s | Notes |
|---|---|---|---|---|---|
| smoke | 54% | 2.8 | 0 | 0.57 | body, ground dust and wisps are separate parts |
| glow | 50% | 2.0 | 0 | 0.47 | soft billboard, plus a flat one for light on the ground |
| hit, flash | 47% | 2.1 | 0 | 0.27 | shortest layer, star or spikes |
| trail | 44% | 2.6 | 0 | 0.43 | one ribbon part per moving head |
| ring | 39% | 1.6 | 0 | 0.40 | own mesh, two rings when width or speed differ |
| spark | 30% | 2.1 | 0 | 0.52 | fastest layer, 25 of 81 effects with sprayed sparks use two or more parts |
| fire | 11% | 2.4 | 0.03 | 0.83 | |
| debris | 7% | 2.1 | 0 | 0.47 | drawn in front, solid rocks use a mesh (PS_Yeoul_Ultimate_hit_01_SG 16) |
| crack, scorch | 1% | | 0 | 1.25 | flat on the ground, outlives the rest, can be stacked: crack, hot glow, dark mark |

## Parts per kind of effect

Quartiles of the part count: explosion 11 / 12 / 16 (max 35), ground area 8 / 15 / 19, hit 4 / 7 / 9, muzzle 5 / 6 / 7, slash and normal attack 3 / 5 / 7, aura and weapon loop 3 / 6 / 7, dodge and jump 2 / 4 / 7, projectile 2 / 3 / 5. These are per prefab. A reference that shows muzzle, projectile and impact together holds several prefabs.

Explosions: smoke in 83%, glow 79%, flash 75%, ring 66%, spark 50%, trail 33%, fire 16%. Median life: ring 0.30 s, flash 0.33 s, glow 0.57 s, smoke 0.70 s, spark 0.97 s, crack 2.2 s. Close references: PS_Yeoul_Ultimate_hit_01_SG (star flash, spikes, glow, fire cloud, ring, ribbons, smoke, rocks), PS_Yeoul_RAtk_Bullet_Exp_01_SG, PS_Yuan_Auxi_Exp_SG, PS_Kaisachi_Ultimate_02_SG, PS_Tetanuchi_ULand_02_SG.

## Cases that are easy to get wrong

- Slash bands. Body, bright edge, dark inner edge and loose strands are parts on **one** flat arc. Add one part the picture cannot show: thin strokes that run along the band up to the blade, faster than the body. Without it the band stands still once the sword stops.
- Water bands, foam and splashes: see [experience/water.md](experience/water.md).
- Marks of the hit (hooks, claws, flame blades, stars). List their outlines over time in `shapes` or `motion`: shut, open, thin, broken. "Grows, turns, fades" describes a stamp.

- Fire and smoke in a cartoon explosion. Usually two parts, because fire dies first and smoke stays (PS_Kaisachi_Ultimate_02_SG 13/16). PS_Yeoul_RAtk_Bullet_Exp_01_SG 03 draws both in one toon cloud mesh. Choose two when the smoke outlives the fire, and mention the other option.
- A spark with a smoke tail is two parts: the head belongs to the sparks, the tail is a trail.
- A track that turns from glowing to grey changes part when the blend has to change.
- Concentric rings share a part only if width, speed and fade match.
- Late embers that drift are not the burst sparks, even if they look alike. The clock and the motion differ.
- Light on the floor and halo in the air are two layers: one is flat on the surface, the other faces the camera.
- Still images cannot show UV scroll, distortion or exact blend. State these as assumptions.

## Lightning, rays, thorns, sparks

They look alike at arm's length and share nothing in the build.

| Family kind | Texture | Placement | Clock | Do not merge with |
|---|---|---|---|---|
| `bolt` | whole bolt, 8 shapes, webs and branches painted | quad from point to point | 0.15–0.3 s, redrawn | `thread`: a third of the width, no glow |
| `bend` | whole stroke, long curves, hooks | same | 0.18–0.3 s | `bolt`: straight pieces, webs |
| `thread` | hairline, straight pieces | same, often behind the main shape | 0.15–0.35 s | `bolt` |
| `fork` | split root, swollen tip, coloured rim | root in the source | 0.2–0.35 s, cools | `thorn`: one smooth taper |
| `thorn` | wide root that fades, needle tip | root in the source | 0.3–0.5 s, pulls back | `ray`: no tip, no edge |
| `ray` | soft film with strands | root in the source, behind thorns | 0.5–1.3 s, overlapping | the flash: hard and short |
| `spindle` | bright core, soft outer tone | along velocity | 0.25–0.9 s, braked | `thorn`: stays on its root |

A muzzle or an impact in a painted reference usually holds four to six of these at once. One or two is a sign that the picture was not enlarged far enough.

## Detail inside a big shape

A beam, a ring or a flash in a stylized picture is not one gradient. (EXP: painted beam) In a measured beam of 540×260 px about sixty separate strokes sat inside the outer box: edge bands, colour masses, dark gaps, bright knots, tongues of electricity, curls, soft networks, flecks. The first split had thirteen beam parts, all of them containers, and the build came out flat.

Usual inner parts of an energy body, each with its own reason to exist:

| Part | Drawn as | Why apart |
|---|---|---|
| body with colour masses and dark gaps | painted texture on the tube | carrier of everything that only slides |
| edge bands | painted texture, second tube slightly larger | brightest at the rim, flows faster |
| core | painted texture, narrow tube or camera facing strip | hottest, shakes on its own |
| crossing strokes | wide painted ribbons that spiral across the core | make the X shapes and knots |
| light nodes | few irregular star shapes | stay in place while the body flows |
| tongues | small painted sprites with hooks and splits | jump and die quickly |
| soft network | thin webs with uneven cells | flickers |
| curls near the ends | thread paths | hide the joint of tube and muzzle |
| flecks | dashes and glyph-like ticks | give scale and speed |

Rings follow the same rule: one fat band, darker flanks, two to four loose strands with gaps, and broken arcs with hooked ends are different parts or at least different strokes of the texture.
