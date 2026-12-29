# Measure screen effects and repair the pictures

**Kind:** Method.

Read this when running `measure.py`, when a sign looks absurd, when `screen.py compare` differs from the reference, and when pictures have to be cleaned.

Contents: [measure the video](#measure-the-video) · [columns](#read-the-columns) · [numbers to parameters](#from-numbers-to-parameters) · [local bending](#local-bending-at-one-hit) · [soft and glow](#the-two-questions-of-look) · [false alarms](#false-alarms) · [pictures to trust](#which-pictures-can-be-trusted)

## Measure the video

A negative or a flash lives one frame, and a chosen set of reference pictures misses it. With the video at hand measure every frame:

```sh
python scripts/measure.py INPUT_DIR SCRATCH/m.json --video CLIP.mp4 --first 13    # the video frame that is picture 1
```

The other pictures are found by the numbers in their file names. `--range` measures a stretch only, `--centre` sets the centre of a colour shift that is not in the middle of the frame.

## Read the columns

| Column | Is | Tells |
|---|---|---|
| `lum%` | brightness of the frame | one frame up and back: flash or negative |
| `corner%` | brightness of the four corners | an effect rarely reaches them, so a change is mostly a screen effect |
| `sat%` | saturation | falls over the whole frame: grading |
| `white%`, `mid%` | share of near white, share of mid tones | hardly any mid tones and much white: two tones |
| `blue − red` | how far blue sits outside red at three distances, in % of the frame height | grows outward: colour shift from a centre |
| `rim` | how much red and blue patches vary at the rim | several times the value at rest: rim noise |
| `alike` | likeness to the frame before, 1 is the same | one deep drop: another picture altogether |
| `shift%` | how far the background at the rim moved | shake |

`–` means **not measurable**, not zero.

## From numbers to parameters

- Colour shift: `amount` is the shift of **each** channel at the corner. Blue against red at radius r (1 is the corner) is `2 × amount × r^power`. Two rings that could be measured give `power` too.
- Rim noise: tune `ink` until the colour noise at the rim equals the reference, then `scale`, `polar`, `split` by eye.
- Red and blue grain of one shape side by side: `apart` 0, `split` is their distance. Two different grains: `split` 0, `apart` above 0.
- `compare` puts clean picture, sample and reference next to each other. Their content differs, so compare the **rim**, the colours, the direction of the grain. Good: rim noise, corner brightness and blue − red of the sample lie between 0.7 and 1.4 times the reference.

## Local bending at one hit

`measure.py` gives one number for the frame, 95% of the tiles stand still, so a bend at one hit drowns. `bend.py scan` looks everywhere. For one known hit, or to tune the build against the reference:

```sh
python scripts/bend.py read FRAMES_DIR SCRATCH/bend.json SCRATCH/bend.png
```

| Prints | Means | Set |
|---|---|---|
| `Every place its own way` | noise that bends, hot air | `warp`: `radius` where the numbers return to 0, `amount` from the inner rings |
| `All outward` | a ring that grows | `shock` |
| `NOT TO BE TRUSTED` | the camera turned, or debris flew past | a nearer clean frame, or the eye |

The innermost ring is often empty because fire covers the background. A number there is fire that runs.

## The two questions of `look`

`check` prints the width of the edges and the share of haze at the height of the effect. No single part answers for them:

- `soft`: does the softness come from soft textures, from motion or from a screen effect? Parallel streaks on every particle: `smear`, its angle from `python ../vfx-texture/scripts/detail.py smear FRAMES_DIR`. A drawing lifted from a smeared frame is smeared already, do not add it twice.
- `glow`: how much of the haze is bloom, how much is a layer, which part? Bloom hugs very bright places. A wide veil is always a layer.

**Strength of bloom:** one frame cannot decide it. Raise it step by step (.1, .14, .18, .22, .25) and count over **all** pictures how many lack glow and how many have too much. Stop where the first number stops falling or the second starts to rise. `python ../vfx-creator/scripts/halo.py` measures the added light by distance from the edge: one curve for every hit is bloom, then one common number is right. *(Experience: fire arrow, .11 to .25: 42 to 21 of 100 frames lacked glow, 2 had too much both times.)*

## False alarms

| Sign | Because | How to know |
|---|---|---|
| `edge` | a ray or smoke of the effect reaches the rim | does it hang on a thing? |
| `chroma` in the inner ring | the drawing has coloured rims | three rings nearly equal, not growing |
| `radial` | a frame with soft glow only | its neighbours are soft too |
| `shake` | grain at the rim drifts | rim noise runs at the same time |
| `flash` | a bright dome fills the frame | `corner%` does not rise |

In strongly compressed pictures a shift below 0.2% of the frame height is noise of the compression.

## Which pictures can be trusted

`check`, `render` and `python scripts/clean.py list INPUT_DIR` print it. Texture and Animation read the same table and avoid the rest.

| State | Effects | The later steps |
|---|---|---|
| `clean` | none, or shake only | lift shapes directly |
| `undo` | ring, colour shift, zoom, weak flash, grading, dark corners | calculated back by `clean.py`, `warp.py` of `vfx-texture` does it by itself |
| `centre only` | rim noise, speed lines | only inside the printed radius |
| `avoid` | negative, two tones, white flash, blur, a steep ring | take the shape from another picture, or draw it and say so |

Look at the repaired pictures: `python scripts/clean.py out INPUT_DIR SCRATCH/clean --at 3,8`. Straight lines of the background have to be straight again and edges without colour rims. Still bent: `amount`, `width`, `radius` or the centre is wrong. This is the strictest test of the numbers.
