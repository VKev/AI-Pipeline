# Families: tell strokes and masses apart

**Kind:** Knowledge.

Read this in step 4, when sorting strokes and describing masses in `families`. "Lightning" or "smoke" is not one thing. In one picture there may be a thick blue bolt, a hairline behind the ring and a hot fork with a coral rim, each drawn, moved and built differently. One shared name turns all of them into the same flat zigzag, and "pale smoke, dissolving edge" builds a cotton ball.

Enlarge each shape four to six times and sort by what you see, not by what it is called. Answer every piece from the picture. `none` is an answer, an empty piece is one nobody looked at, and the renderer refuses it. `python scripts/families.py KIND` prints what each piece asks. Complete entries of both sorts: [manifest.md](manifest.md).

## Strokes

| `kind` | Tell it by |
|---|---|
| `bolt` | sharp bends, long and short pieces mixed, filled webs at bends, spurs that overshoot, thin side branches |
| `bend` | long curves with a few sharp bends, hooked branches |
| `thread` | one or two pixels wide, straight pieces, no glow |
| `fork` | two or three thin roots that join, swollen tip, coloured rim |
| `thorn` | one spike, wide root, needle tip |
| `ray` | a film that opens out, no crisp edge, a few bright strands inside |
| `silk` | long curve, thick and thin, one crisp edge, loose strands |
| `spindle` | detached, bright core, one blunt end, one long tail, the same outline all its life |
| `mark` | glyphs, gems, ticks, engraved lines |

Six pieces for each: `root` (what it hangs on), `body` (thick to thin, straight or curved), `kink` (what a bend looks like), `branch` (where side strokes leave, how thick), `tip` (how it ends), `halo` (glow and its width).

Two strokes share a family only when kind, width, colours, root and tip all agree.

## Masses

What a viewer remembers is the smoke, the ice, the plate on the floor, not dot number 212.

| `kind` | It is | Pieces |
|---|---|---|
| `plume` | a wisp of smoke, steam or cold air with its own silhouette | root, body, twist, holes, tip, films, grain |
| `haze` | a formless veil of air or light | extent, density, edge, grain |
| `spray` | water, foam, mud, blood, lava torn off a body. It tears further while it flies | root, sheet, film, strands, holes, necks, tip, bits |
| `swirl` | a turning shape with countable arms | arms, pitch, body, centre, tip, gaps |
| `shell` | a coat on a body: ice, stone, armour | outline, cells, rim, joint, window, thick, bare |
| `crystal` | a block with faces | outline, facets, edge, root, tip |
| `hang` | icicles, drips, roots | clusters, lengths, root, body, tip, gaps |
| `plate` | a layer on the ground: frost, scorch, puddle | outline, ridges, branch, grain, rim, join |
| `dust` | specks that belong together: snow, powder | grain, density, layers, carrier |
| `prop` | an object the effect hangs on: staff head, hand | outline, hold, glow |

Three more keys for every mass:

- `count`: separate shapes in the picture. Later steps are compared with this number, so count, do not guess.
- `rhythm`: how sizes, lengths and gaps are spread, and where there is **nothing**. "3 groups, 40 to 130 px, bare on the left", not "many icicles".
- `joins`: `[{"to": "shell-ice", "how": "root melts into the rim, no gap"}]`, where parts that are separated later must still meet. `[]` when it floats free.

**One look per box.** Wisps, panes, arms and plates are told apart by silhouette: five wisps are five boxes and five looks. One line copied to nineteen cracks describes none of them.
