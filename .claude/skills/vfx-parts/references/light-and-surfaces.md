# Light, reflections and the surfaces that show them

**Kind:** Knowledge.

Read this when something soft and bright lies on or near a floor, a wall, a person or a weapon, and before writing `light` or `materials`.

Contents: [five things that look alike](#five-things-that-look-alike) · [measure](#measure) · [read the finish](#read-the-finish-of-a-surface) · [write it down](#write-it-down) · [mistakes](#common-mistakes)

A bright patch on the floor is either a picture that somebody drew, or the answer of the floor to a light. The two are built in different ways, so this step says which one it is, which part shines, and what the surface is made of. The 3D step then places a real light and gives the surface its gloss, the texture step draws nothing for it, the animation step gives it the clock of its source.

## Five things that look alike

| It is | On the picture | Test | Write |
|---|---|---|---|
| **glow** at the source | soft, round, hugs the thing that shines, also over empty air | cover the source: the glow has no edge of its own. It hides the texture behind it a little | `carrier: light`, `light.kind: glow` |
| light **cast** on a surface | a pool below or beside the source, brightest at the nearest point. On a body: the side that faces the source | joints, scratches and folds of the surface stay visible and get brighter **with** it | `light.kind: cast` |
| **mirror** image in a surface | the source again, upside down below the line where it meets the floor, or an upright soft streak | it stands straight below the source on the picture. Turn the camera and it moves over the floor, the pool does not | `light.kind: mirror` |
| a **mark** that glows by itself | rune, scorch, crack, ring on the floor | it has drawn edges, appears later than the light or stays after it | a normal part: `sheet` or `card` |
| light **baked** into a body | smoke that is orange on the side of the fire | it moves with the smoke | nothing new: say it in the `style` of the smoke |

One floor often shows two of them under one source: a wide pool (`cast`) with a narrow streak in its middle (`mirror`). Those are two parts, because only the streak depends on the view.

Facts that decide doubtful cases:

- **Light has no delay and leaves nothing behind.** The patch starts, flickers and ends with its source, to the frame. Later or longer: another source, or a mark.
- **A pool tells the height of its source.** On a flat floor a point of light at height *h* falls to half its brightness at 0.77 *h* from the foot point, a long beam at *h*. A pool that is much smaller than that is a drawn card, or the source sits lower than it looks.
- **A pool seen at an angle is wide and flat.** A bright core that is higher than wide is a reflection, unless the camera looks straight down.
- **The image lies as deep below the surface as the source stands above it.** It touches the source where the source touches the floor. A gap between them is the height of the source.
- **Colour comes from the source, texture from the surface.** A purple light on red cloth is dark red, not purple.
- **Reflections get stronger at a flat view angle**, on every surface, stone and wood included.

## Measure

```sh
python scripts/surface.py read INPUT_DIR --on GD2 --from HT7 --out SCRATCH/floor.png     # IDs of parts or bbox tracks
python scripts/surface.py read INPUT_DIR --on 692,323,261,117 --from HT7 --at 79         # or x,y,w,h
```

`--on` is the bright patch, `--from` the thing that should shine on it.

| Prints | Means |
|---|---|
| `texture 100%` | the light multiplies the surface: `cast` |
| `texture 0%` | something lies over the surface: glow, smoke, or a smooth reflection |
| `texture –` | the surface has no visible texture here: this number decides nothing |
| `follows` below 0.35 | not this source, try another `--from` |
| `stays 3` or more | it outlives the source: a mark |
| `image` above 0.6 | the source is found upside down: `mirror`, gloss |
| core higher than wide, below the source | `mirror`, satin |

`unsure` is common on dark, plain floors. Then look at the difference picture that `--out` writes, use the table above, and set `confidence` to medium.

## Read the finish of a surface

Ask it once per surface near the effect, also for surfaces that stay dark: the build has to know why nothing shows there.

| `finish` | Shows | Typical |
|---|---|---|
| `matte` | pool only, no streak, no image | dry earth, cloth, plaster, rough stone |
| `satin` | pool, and a soft upright streak below strong sources | polished stone, wood, leather, most game floors |
| `gloss` | upside down image with outlines, weak pool | marble, tiles, lacquer, glass |
| `wet` | like gloss, the surface itself is darker, ripples break the image, often only in puddles | rain, water, slime |
| `metal` | image in the colour of the metal, almost no pool. Brushed metal stretches highlights across the brushing | blades, armour |
| `translucent` | light enters and comes out softened: thin places glow on the far side | skin, wax, leaves, ice, thin cloth |

No bright source nearby in any picture: judge from the surface alone, highlights of the scene light, sky in it, and write confidence into `why`.

## Write it down

```json
"parts": [
  {"id": "GD1", "carrier": "light", "light": {"kind": "cast", "from": ["HN1"], "on": "FLOOR", "why": "Flat pool under the hand, joints get brighter with it, gone with the orb in f160"}},
  {"id": "GD2", "carrier": "light", "light": {"kind": "mirror", "from": ["HT1"], "on": "FLOOR", "why": "Upright streak straight below the target, core 1.4 times as high as wide in f79"}},
  {"id": "HN3", "carrier": "light", "light": {"kind": "glow", "why": "Hugs the orb, lies over empty air"}}],
"materials": [
  {"id": "FLOOR", "name": "Stone floor", "what": "floor", "finish": "satin", "why": "Streak without outline in f79, no image"},
  {"id": "MAGE", "name": "Mage", "what": "body", "finish": "matte", "why": "Robe turns purple, no highlight", "unlit": ""}]
```

| Key | Rule |
|---|---|
| `light.kind` | `glow`, `cast` or `mirror`. Required on every part with carrier `light` |
| `light.from` | the drawn parts that shine, not their halo. Required for `cast` and `mirror` |
| `light.on` | ID of a surface in `materials`. Required for `cast` and `mirror`. One light on floor and person: two parts |
| `materials[].what` | `floor`, `wall`, `body`, `weapon`, `water`, `other` |
| `materials[].finish` | one word of the table above, with the picture that shows it in `why` |
| `materials[].box` | optional `[left, top, width, height]` of a place where the surface is well visible |
| `materials[].unlit` | only when `check` asks: why a surface next to bright parts stays dark |
| `materialsNote` | needed when `materials` is `[]`, for example an empty background |

`check` refuses a light part without `light`, a cast or mirror part without source or surface, and an image in a matte surface. It asks back when a light lives longer than its source.

## Common mistakes

- Painting the floor reflection into a decal. It is right from one camera and wrong from all others.
- One big "purple light on everything" part. Split it by surface, or the 3D step cannot tell where the light stands.
- Taking bloom for cast light: bloom also brightens the sky and things far behind.
- Calling a shadow a dark part. A patch that gets darker while a light shines elsewhere is the missing light: write it in `why` of the surface.
- Giving a cast part a `holds` or a drawn texture. The falloff is a formula, the drawing is the floor.
