# Small strokes and masses: a clock for each family

**Kind:** Knowledge. The ranges in the tables are the limits the checker works with.

Read this in step 2 when writing `small` in `space`: one entry per stroke family and per mass family of the BBox step.

```json
"small": {
  "bolt-blue": {"where": "Back hand and shell of the beam, always in front of what it hangs on", "force": "F2", "grow": 0.02, "life": [0.16, 0.28], "hold": "redraw", "die": "thin",
                "every": "another one flashes elsewhere after 0.1–0.2 s", "branch": "Out on the same frame as the trunk, gone one step earlier"},
  "hairline":  {"where": "Behind the magic circle", "force": "F3", "grow": 0.02, "life": [0.16, 0.34], "hold": "redraw", "die": "fade", "after": "bolt-blue", "lag": 0.05}
}
```

| Key | Meaning |
|---|---|
| `where` | what the root hangs on, in front of it or behind |
| `force` | the vector it answers |
| `grow`, `life`, `hold` | seconds to full size, seconds alive, what it does meanwhile |
| `die` | `thin`, `tip`, `gap`, `cool`, `open`, `shrink`, `fade`, `break` |
| `every` | how the births are spread. Uneven gaps, a cluster of two to four on the strong beats |
| `branch` | required when the anatomy has branches: they come with the trunk and die one step earlier |
| `after`, `lag` | small answers big: the trunk first, hairlines a few hundredths later |
| `change`, `vary` | required for `plume`, `haze`, `swirl`: at least three outlines from birth to death, and how two neighbours differ |

## Strokes

| kind | grow (s) | life (s) | `hold` | Never |
|---|---|---|---|---|
| `bolt`, `thread` | up to 0.035, whole in one or two frames | 0.08–0.45 | `redraw`: one flash, one weaker, then thinner. The next has another shape and place | grow slowly from the root, slide sideways, scroll a texture |
| `bend` | up to 0.06 | 0.1–0.5 | `redraw`, or `crawl` along its carrier | pulse in width as a whole |
| `fork` | up to 0.08 | 0.14–0.5, up to 1.1 when `change` lists shut, open, thin, broken | `cool`: white to rim colour, the width closes | fly off its root |
| `thorn` | up to 0.08 | 0.12–0.8 | `stab` out, then shrink to the root | rotate around the source |
| `ray` | 0.05–0.5 | 0.35–3.5 | `breathe`, `drift`, `open`; neighbours overlap by half | pop in or out |
| `silk` | 0.05–1.5 | 0.3–6 | `flow` along the curve | stand still for more than 3 frames |
| `spindle` | up to 0.05 | 0.1–2.5 | `fly` and brake, `fall` | constant speed |
| `mark` | up to 0.6 | 0.1–6 | `ride` or `turn` with its carrier | contradict the carrier |

Five bolts on one frame are one bolt. More than two strokes at once on a character hide the pose.

**Sparks from a video: read the law, not the pictures.** Link each speck to the nearest one on the next picture that fits its last step, drop tracks shorter than three pictures, then fit **one** law to all of them: start speed, drag, gravity, life. Tracks of one burst differ only in direction and size. Count births per picture, not specks per picture. A needle is a spark stretched along its own step: its length is the distance it moves in one picture.

A glow that belongs to a body (arrow head, orb) uses **the path and the clock of that body**, never a path of its own.

## Masses

| kind | grow (s) | life (s) | `hold` | Never |
|---|---|---|---|---|
| `plume` | 0.1–1.5 | 0.6–8 | `curl`, `seep`, `drift` | keep one outline all its life, leave at the speed of its neighbour, be a ball |
| `haze` | 0.2–3 | 0.8–10 | `drift`, `seep`, `breathe` | show an edge |
| `spray` | up to 0.15 | 0.04–1.2 | `fly`, `fall`, `drift`; foam still on the band `ride`s | keep one outline, leave in one size, fade as a whole |
| `swirl` | 0.05–1 | 0.3–4 | `wind` | lose or gain arms, turn both ways |
| `shell`, `plate` | 0.1–6 | up to 12 | `creep` until the push ends, then `still` | appear everywhere at once |
| `hang` | 0.1–3 | up to 12 | `creep`: longer from the root | all grow together, all end at one length |
| `crystal` | 0.02–1.5 | up to 12 | `stab`, then `still`, or `fly` | swell like a balloon |
| `dust` | up to 1 | 0.4–8 | `drift`, `fall` | move against the mass that carries it |
| `prop` | – | whole scene | `still`, `ride` | appear with the effect |

**A wisp has a biography.** Write it in `change` as outlines, the build makes them one after another:

1. *Birth*: a thick short root on the surface, bright, one crisp side.
2. *Curl*: the end runs ahead and rolls over, the body narrows behind it, a second film slides past the first.
3. *Tear*: holes open where the body is thinnest, the tip splits into fingers.
4. *Dissolve*: the root lets go, the remains spread, sink (cold) or climb (hot) and fade over at least a third of the life.

Two neighbours never go through it in step: `vary` names side of the curl, speed, life, size, moment of tearing. A row of wisps sliding outwards at one speed with one frozen drawing is a sheet of stickers, the most common reason why smoke looks flat.
