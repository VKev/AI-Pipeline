# Small strokes and masses: a clock for each family

**Kind:** Knowledge. The ranges in the tables are the limits the checker works with.

Read this when writing `small` in `space`: one entry per stroke family and per mass family of the BBox step.

Keys of an entry: `where`, `force`, `grow`, `life`, `hold`, `die`, optional `every`, `branch`, `after` with `lag`. `plume`, `haze` and `swirl` also need `change`, at least three outlines from birth to death, and `vary`, how two neighbours differ.

## Strokes: lightning, rays, thorns, sparks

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
| `fork` | up to 0.08 | 0.14–0.5, up to 1.1 when `change` lists three outlines (shut, open, thin, broken) | `cool`: white to rim colour, the width closes | fly off its root |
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

## Sparks from a video: read the law, not the pictures

When the reference is a video, do not guess speed and spread. Track first:

1. Find the bright specks on every picture, link each one to the nearest speck on the next picture that fits its last step, and drop tracks shorter than three pictures.
2. Fit one law to all tracks together: start speed, drag, gravity, life. Tracks from one burst share a law and differ only in direction and size.
3. Count births per picture, not specks per picture: a long life looks like a high count.
4. A needle is a spark that is stretched along its own step. Take its length from the distance it moves in one picture.

A helper that belongs to a body (the glow at an arrow head, the light under an orb) uses **the path and the clock of that body**. Give it a path of its own and it drifts away as soon as the body is tuned again.

## Masses: smoke, ice, plates

| kind | grow (s) | life (s) | While visible (`hold`) | Never |
|---|---|---|---|---|
| `plume` | 0.1–1.5 | 0.6–8 | `curl`, `seep`, `drift` | keep one outline for its whole life, leave at the same speed as its neighbour, be a ball |
| `haze` | 0.2–3 | 0.8–10 | `drift`, `seep`, `breathe` | show an edge |
| `spray` | up to 0.15 | 0.04–1.2 | `fly`, `fall`, `drift`; foam that still sits on the band `ride`s | keep one outline, leave in one size, fade as a whole |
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

Thrown water goes through the same four stages much faster: [experience/water.md](experience/water.md).

Two neighbours never go through it in step. `vary` says how they differ: side of the curl, speed, life, size, moment of tearing. A row of wisps that all slide outwards at one speed with one frozen drawing is a sheet of stickers, and it is the most common reason why smoke looks flat.
