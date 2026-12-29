---
name: vfx-parts
description: Finds the parts of a VFX from pictures or video. One part is one emitter or one mesh with one material, so a burst of forty sparks can be one billboard, one mesh or one emitter and is still ONE part. Also tells apart what is not drawn at all, light cast on a floor, wall or body, reflections and the material of that surface, invisible warp parts that bend or blur what is behind them, and screen effects (camera shake, blur, chromatic aberration, flash, negative frame, shock ring, hitstop, bloom), and says which reference pictures they damaged. Use to split a VFX into parts, layers or emitters, to decide whether many marks are one card, a sliding texture or particles, to find what is reused, for post processing, impact frames, heat haze, distortion, reflections, when an effect has the right shapes but no weight, or as the pipeline step after vfx-bbox and before vfx-motion. Analysis only. Geometry and UV are vfx-3d, drawing is vfx-texture, building is vfx-creator.
compatibility: Python 3.10+ with Pillow, numpy and opencv-python. Only `screen.py compare` needs playwright and Chrome or Edge. The sibling vfx-* skill folders must sit next to this one.
---

# VFX Parts

Answers one question: **what is the smallest number of emitters and meshes that draws this effect, what does each one carry in its texture, and what in the picture is not drawn at all but light, reflection, bending or a screen effect?**

This is the heart of the pipeline. Every part gets its own forces, 3D shape, drawing, shader, clock and review in the steps that follow, so one wrong split is paid for six times.

| | |
|---|---|
| Reads | step BBox of `INPUT_DIR/.output/vfx-pipeline-visualization.html`, gate passed. Missing: run `vfx-bbox` first |
| Writes | steps Part and Screen of the same page. No other HTML, never the earlier steps |
| Working files | `SCRATCH/parts.json` and `SCRATCH/screen.json`, outside `.output` |
| Gate | `python ../vfx-pipeline-visualization/scripts/gate.py parts INPUT_DIR --save`. `vfx-motion` cannot write before it passes |
| Next | `vfx-motion`, under the component and part IDs settled here. `vfx-3d` places the lights, surfaces and warps found here |

Paths are relative to this skill. Write names, reasons and notes in the user's language: they are shown on the page.

## The rule

**One part is one emitter or one mesh with one material.** Everything its texture, mask and shader can draw belongs to it. Forty sparks that burst from one point are **one part** in each of these cases:

| Built as | `carrier` | `copies` |
|---|---|---|
| one quad with forty sparks painted on it | `card` | 1 |
| five quads with a bunch of eight each | `cluster` | 5 |
| forty particles | `grains` | 40 |

`carrier` says what one quad or mesh already carries, `copies` how many of them are alive together. Neither is ever the number of bbox IDs. Parts are collected in **components**: what a player can name and what hangs on one place.

**Not everything visible is drawn.** Four things get another `carrier` and never a texture of their own:

| Seen | `carrier` | Says |
|---|---|---|
| halo, light on a floor or a body, image in a wet floor | `light` | which part shines, on which surface, `glow`, `cast` or `mirror` |
| background bends, blurs or splits and nothing is there | `warp` | an invisible `object` in the scene, or a screen effect at one `spot` |
| the whole frame changes | `screen`, when a box marks it | which screen effect runs it |
| how shiny floor, wall, person, weapon are | an entry in `materials`, no part | the finish, for the steps that light and shade them |

- **Start every component at one part. Every further part has to earn its place.** Many marks, several colours, several sizes, gaps, several stroke families: none of these is a reason to split.
- **Lose nothing.** Every bbox ID ends in exactly one home. What has no home here is missing in the build.
- **Say what was seen, what was measured and what is assumed.** The result is an expected build, not a recovered project file.
- **Effects already built in this project are old and may be wrong.** Analyse the pictures at hand, never copy parts or numbers from another effect's page and never cite one as evidence. The **Kind** line on top of a reference says how far to trust it: *Knowledge* and *Method* hold for every effect, *Experience* comes from one effect or one game and is measured again before use.

## Workflow

Copy the list and tick it off:

- [ ] 1. Plan drafted, or recovered from the page
- [ ] 2. Components settled, the main one first
- [ ] 3. Per component: inventory on enlarged pictures, `one.py` run
- [ ] 4. Everything one texture can hold merged into one part, then split only where it cannot
- [ ] 5. Light, reflections, surfaces and invisible warps found and measured
- [ ] 6. Every ID has a home; `carrier`, `copies`, `holds`, `style`, `order` and heroes written
- [ ] 7. Parts compared in pairs for reuse
- [ ] 8. `check` without BAD, every doubt looked at on the picture
- [ ] 9. Rendered, every big part looked at row by row, gate passed
- [ ] 10. Screen effects measured, declared, compared, rendered; damaged pictures known
- [ ] 11. Reported

### 1. Draft

```sh
python scripts/parts.py init INPUT_DIR SCRATCH/parts.json    # new analysis. Also writes parts.tsv: size, step, tone and colour of every ID
python scripts/parts.py plan INPUT_DIR SCRATCH/parts.json    # revision: recover the plan of the page and edit that
```

The draft groups by type and size, so it **splits too much**. Read its measurement first: the lines `one card? 33 IDs move as one drawing` and the `MEASURED:` note on every part. It has no reasons yet and will not render. The keys: [references/plan-format.md](references/plan-format.md).

### 2. Components first

Two places, or two jobs at one place, are two components. Three to seven are normal. Read [references/components.md](references/components.md), finish one component before the next, and start with the one that carries the main idea. Is a component an earlier one at another place? Then it needs a placement, not a second analysis (step 7).

### 3. Inventory and measure

Enlarge each dense region four times and list what is **visible**: flash and core, glow and light, main body, dark shell or smoke, attached spikes, rings, loose particles, solid debris, ground marks, residue. Judge the look, not the type or the ID of the box. Then measure who travels together:

```sh
python scripts/one.py find  INPUT_DIR                                                # IDs that move as one drawing
python scripts/one.py test  INPUT_DIR SCRATCH/parts.json                             # verdict per part
python scripts/one.py sheet INPUT_DIR SCRATCH/one.jpg V05,V09 SCRATCH/parts.json     # look at it
python scripts/one.py scroll INPUT_DIR 437,421 826,247 --out SCRATCH/k.png           # texture sliding along a beam: speed, repeat
```

Look at two neighbouring pictures yourself and answer in this order:

1. The outline stays and marks run inside it → `sheet`. The case that is missed most: it looks like dozens of flying strokes.
2. The marks keep their arrangement and each mark grows with it → `card`.
3. The same small bunch comes back at other angles → `cluster`.
4. Every mark goes its own way → `grains`.


### 4. Merge, then split

**Read [references/one-part.md](references/one-part.md) every time**: what a texture can hold, the carriers, the reasons that hold.

- **Merge** a pair when one texture with a mask, a colour ramp, erosion and a scroll could draw both.
- **Split** when it could not: another clock, another motion law, another surface, another anchor, covering against adding light, in front of **and** behind something, a deliberate copy. Name the part it is separated from. When all you have is look, size or hue, write `apart`: what one texture could not do.
- **A picture that changes completely on every frame**, or a shape with a second rim running through it: several layers on different clocks. Read [references/layers.md](references/layers.md), then use `scripts/peel.py` and `scripts/cover.py`.
- **One ID may change nature**, a hot spike that cools into a grey wisp: give image ranges, `T01@1-3` and `T01@4`.

### 5. Light, surfaces, invisible warps

Nobody boxes these reliably, so go looking for them, comparing with a picture without the effect:

```sh
python scripts/surface.py read INPUT_DIR --on GD1 --from HN1 --out SCRATCH/floor.png            # cast, mirror, glow, or a mark? how shiny?
python scripts/bend.py scan INPUT_DIR --clean 1 --json SCRATCH/bend.json --sheet SCRATCH/bend.png  # what bends although nothing is drawn there
```

1. Name every surface near the effect in `materials` with its finish, also the dark ones.
2. Go round each surface: is it brighter than before the effect? Which part shines on it? One light on floor and person is two parts.
3. Below every strong source on a floor: is there a streak or an upside down image? That is a part of its own, `mirror`.
4. At every shot, hit and explosion follow one row of tiles or one straight edge: does it bend? Then add a `warp` part with the boxes of the scan.

What it looks like, what decides, what to write: [references/light-and-surfaces.md](references/light-and-surfaces.md) and [references/screen-and-warp.md](references/screen-and-warp.md). Parts without an ID get explicit `boxes` and a `note`.

### 6. Give every detail a home and describe the parts

| Home | When |
|---|---|
| `painted` on the part that carries it, and named in its `holds` | **the default**: it moves, grows and fades with the carrier or slides inside its outline |
| its own part | a texture on the carrier cannot do what it does |
| `exclude` with the reason | containers, duplicates, background, unresolved marks |

More than a few details without a box: go back to `vfx-bbox`.

Then per part:

- `holds`: what is painted inside **one** quad or mesh, with counts and the code of every stroke family. The drawing step works from this line. As `grains` an emitter places one kind of stroke, so two families that fly separately are two parts.
- `style`: silhouette, thick to thin ratio, tones from dark to light, which edge is crisp and which is lost. `pieces` for stroke families.
- `order` for **every** part, small is behind. Decide each pair on a picture where both are visible, not from habit: a wrong order puts two parts into one texture.
- `hero`, `shapes`, `joins`, `stages` where they apply, `stack` on the group: [references/components.md](references/components.md#heroes-joins-and-stacks).

### 7. Find what is used again

A reference is often a few sources placed many times. Compare the parts in pairs without colour, on the same long axis, mirrored, and at the same **age**: [references/reuse.md](references/reuse.md). Write every find in `reuse`, or say in `reuseNote` which pairs were compared.

### 8. Check, fix, repeat

```sh
python scripts/parts.py check INPUT_DIR SCRATCH/parts.json --sheet SCRATCH/members.png
```

| Output | Do |
|---|---|
| it stops | an ID is unknown, unassigned or assigned twice. Fix the plan |
| `BAD … carrier`, `copies`, `holds` | write it. The number of IDs is not the answer |
| `BAD … light`, `materials`, `warp` | light without source or surface, an image in a matte surface, a warp that says neither object nor spot. Step 5 |
| `BAD … written as … but measured as …` | open `one.py sheet`, then change `carrier`, or write `against`: what the machine got wrong |
| `BAD`, others | a mass that nobody described, or without part, hero or join. Back to `vfx-bbox`. No note silences it |
| `same place, time and blend as …` | merge the two, or write `apart` with the ID of the other one |
| `card` lines, `14 ID → 1 × card` | read them all. Copies equal to the number of IDs is suspect |
| `REVIEW` | look at it on the picture, then fix the plan or explain in `merge` or `note`. Do not regroup only to silence a line |
| `family … NO PART` | small strokes were lost |

Then challenge the result yourself:

1. Point at every visible stroke of the enlarged picture. Which part or `painted` note answers for it?
2. On the member sheet, which two members of a part look least alike? Move the odd one or correct the reason.
3. For every pair of neighbours, say what would go wrong if one texture drew both. Nothing: merge.
4. Compare the count with [finished effects](references/experience/breakdowns.md): slash 2–7 parts, hit 4–9, explosion 11–16. Above that, go through the `split` reasons again.

### 9. Render, look, gate

```sh
python scripts/parts.py render INPUT_DIR SCRATCH/parts.json
G=../vfx-pipeline-visualization/scripts/gate.py
python $G parts INPUT_DIR                     # which part holds two clocks
python $G see   INPUT_DIR SCRATCH/two.png     # where the two clocks sit
python $G eye   INPUT_DIR SCRATCH/eye.png     # every big part, one row, by age
python $G eye   INPUT_DIR SCRATCH/eye.json    # your notes: {"CUT3": "petals of one cut; f235 cream, f241 red, lower petals later"}
python $G parts INPUT_DIR --save
```

On the page select each part and isolate it to see only its pixels. The gate finds the clear mistakes and missed two thirds of the wrong merges in a trial, so the rest is your eye: a note says what is seen in which picture of that part, one thing or two, how it cools, what lies over it.

### 10. Screen effects

What happens to the finished picture belongs to no part, but it damages the pictures that the texture step wants to lift shapes from. So it is settled here, once the parts have passed the gate:

```sh
python scripts/measure.py INPUT_DIR SCRATCH/m.json --video CLIP.mp4 --first 13        # with the video: every frame. A negative or a flash lives one frame only
python scripts/screen.py init    INPUT_DIR SCRATCH/screen.json --measure SCRATCH/m.json  # without the video leave --measure out, --fps 30 when the pictures are consecutive frames
python scripts/screen.py kinds   warp shock smear                                       # what a kind does, when, when not, parameters
python scripts/screen.py check   INPUT_DIR SCRATCH/screen.json
python scripts/screen.py render  INPUT_DIR SCRATCH/screen.json
python scripts/screen.py compare INPUT_DIR SCRATCH/compare.png --only FX1,FX3           # clean picture | sample | reference
```

1. A measured sign is a suspicion. Open that frame with the one before and after, cover the middle, look at the four corners. Too faint: subtract a calm frame and multiply by four.
2. Answer the [five questions](references/screen-and-warp.md#five-questions) per effect. **None at all is a valid answer**, then `note` says why, and every common kind has its reason in `skip`.
3. Times are picture numbers. `at` and `force` stay empty: after `vfx-3d`, `python scripts/screen.py settle INPUT_DIR` turns them into seconds and hangs every effect on an anchor and a force.
4. Read the printed list of clean and damaged pictures, and look at one repaired picture: [references/measure-screen.md](references/measure-screen.md#which-pictures-can-be-trusted).

### 11. Report

Tell the user to reload the page. Report components, parts per component with their carriers, what is used again, the main reasons, inferred layers, which surfaces receive light and how shiny they are, invisible warps, screen effects with the strongest first, uncertain splits, what was left out, and what a game engine has to do by itself (hitstop, slow motion).

## Gotchas

- "There are so many of them" is the most common wrong reason to split. Count bunches that repeat and surfaces they lie on, not marks.
- One box can hold two parts. Claws and thin spikes burst from one point at one time, but the spikes are gone while the claws still curl: another life, two parts. With the same life they are one drawing.
- What looks like two things may be one thing at two ages: a tongue of fire that narrows into a brown streak is one part with a width curve.
- Bright does not mean additive. Fire, flashes and sparks are normally `alpha-hdr`, which keeps crisp edges over dark smoke.
- Embers riding on a moving body look like boiling noise. Follow the body: what keeps its outline and falls behind is a part of its own, in front of it.
- The same drawing at three spots has three clocks. Read each spot alone.
- The same object under two IDs in neighbouring pictures is not reuse. Repair the track in `vfx-bbox`.
- A reflection painted into a floor decal is right from one camera and wrong from all others. `mirror`, never a drawn mark.
- Rim noise, flash or dark corners as a card in the scene: the card shows as soon as the camera turns.
- Red and blue rims on an edge are a colour shift of the frame, not something to paint.
- Part IDs must differ from every bbox ID.

## Files

| Read | When |
|---|---|
| [references/plan-format.md](references/plan-format.md) | step 1, before editing the plan |
| [references/components.md](references/components.md) | step 2, and again for heroes, joins, stacks |
| [references/one-part.md](references/one-part.md) | step 4, every time |
| [references/layers.md](references/layers.md) | something changes completely on every picture, or parts lie over each other |
| [references/light-and-surfaces.md](references/light-and-surfaces.md) | step 5: something soft and bright near a floor, wall, body or weapon |
| [references/screen-and-warp.md](references/screen-and-warp.md) | step 5 for what bends, step 10 for every screen effect, flash safety |
| [references/reuse.md](references/reuse.md) | step 7 |
| [references/measure-screen.md](references/measure-screen.md) | step 10: columns, parameters, false alarms, repaired pictures |
| [references/experience/breakdowns.md](references/experience/breakdowns.md) | step 8, to judge the part count, or when so few parts seem impossible |
| [references/experience/electric.md](references/experience/electric.md) | a wind up, then a shot; sparks that turn into parallel streaks |
| [references/experience/energy.md](references/experience/energy.md) | energy or laser over a dark background, one frame that turns negative |
| [references/experience/water.md](references/experience/water.md) | water band, foam, thrown liquid |

Every script has `--help`; `one.py selftest`, `surface.py test`, `bend.py test` and `clean.py test` check the measurements on made up pictures. What a script prints and the pictures it writes go into this step's record on the page by themselves. `scripts/library.py find | sheet LIB …` shows how effects of a library on disk were built, when the user has one: name what you looked at in `like` and pass it as `render --library LIB`. Without a library leave `like` empty.
