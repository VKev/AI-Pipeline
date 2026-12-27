# Mass families: smoke, ice, plates, water, props

**Kind:** Knowledge.

Read this when describing large soft or solid shapes in `families`. What a viewer remembers is the smoke, the ice, the plate on the floor, not dot number 212. "Pale smoke, dissolving edge" builds a cotton ball. Give every large soft or solid shape a family with one of these kinds, enlarge it four times, and answer each piece from the picture. `none` is an answer, an empty piece is not.

| kind | Pieces |
|---|---|
| `plume` a wisp with its own silhouette | root, body, twist, holes, tip, films, grain |
| `haze` a formless veil | extent, density, edge, grain |
| `spray` water, foam, mud, blood torn off a body | root, sheet, film, strands, holes, necks, tip, bits |
| `swirl` a turning shape with countable arms | arms, pitch, body, centre, tip, gaps |
| `shell` a coat on a body | outline, cells, rim, joint, window, thick, bare |
| `crystal` a block with faces | outline, facets, edge, root, tip |
| `hang` icicles, drips | clusters, lengths, root, body, tip, gaps |
| `plate` a layer on the ground | outline, ridges, branch, grain, rim, join |
| `dust` specks that belong together | grain, density, layers, carrier |
| `prop` an object the effect hangs on | outline, hold, glow |

Contents: [What each piece asks](#what-each-piece-asks) · [Three more keys for every mass](#three-more-keys-for-every-mass) · [One look per box](#one-look-per-box)

## What each piece asks

The same list is what the renderer checks.

**`plume`**: one wisp of smoke, steam or cold air with its own silhouette.

- `root`: where it leaves its source, thick or thin
- `body`: width along the way, where it swells
- `twist`: S bends, curls, folds
- `holes`: gaps and tears inside
- `tip`: forked, torn, dissolving
- `films`: how many translucent films overlap, which one is crisp
- `grain`: dust, flakes or sparks inside

**`haze`**: formless veil of air or light around something.

- `extent`: from where to where
- `density`: where it is thickest
- `edge`: how it ends
- `grain`: anything floating in it

**`spray`**: water, foam, mud, blood or lava torn off a body: every piece has its own ragged outline and tears further while it flies.

- `root`: which edge it leaves, at which moment, still joined or already free
- `sheet`: the solid patch: where it is, how large a share of the piece
- `film`: see-through skin between the ribs, or none
- `strands`: thinnest and usual strand in SOURCE pixels (life.py scale), which way they run
- `holes`: number and shape, along the flight or across
- `necks`: where it is about to snap
- `tip`: leading end: needle, claw, blunt
- `bits`: crumbs around it: number, distance, size

**`swirl`**: a turning shape with countable arms.

- `arms`: how many large arms, how many thin followers
- `pitch`: how far one arm turns, which way
- `body`: width from outside to centre
- `centre`: what the arms run into
- `tip`: outer end
- `gaps`: empty space between arms

**`shell`**: a coat on a body: ice, stone, armour, slime.

- `outline`: silhouette against the body
- `cells`: number, size, shape of the panes
- `rim`: line between panes: thickness, colours, order from outside in
- `joint`: what happens where three panes meet
- `window`: inside of a pane: clear, frosted from one side, dust
- `thick`: where it is thick, lips, shelves, overhangs
- `bare`: share of the body that stays visible, from top to bottom

**`crystal`**: a solid block with faces.

- `outline`: silhouette, straight and broken edges
- `facets`: how many faces, light and dark side
- `edge`: bright edges and their width
- `root`: what it grows from, how it is joined
- `tip`: pointed, cut, split

**`hang`**: something that hangs or drips: icicles, drips, roots.

- `clusters`: how many groups and where
- `lengths`: shortest and longest, their order
- `root`: what joins them at the top
- `body`: thick to thin, straight or bent
- `tip`: needle, drop, broken
- `gaps`: where there are none

**`plate`**: a layer on the ground: frost, scorch, puddle, dust.

- `outline`: edge shape and how far it reaches on each side
- `ridges`: large lines from the centre: number, width at the root
- `branch`: how they divide and thin out
- `grain`: texture between the ridges
- `rim`: how it ends
- `join`: how it meets what stands on it

**`dust`**: many small specks that belong together: snow, powder, glitter.

- `grain`: sizes and shapes
- `density`: where dense, where thin
- `layers`: near and far layer
- `carrier`: what they drift with

**`prop`**: an object the effect hangs on: staff head, hand, weapon tip, crystal holder.

- `outline`: silhouette
- `hold`: how it holds or touches the effect
- `glow`: light it receives or gives

## Three more keys for every mass

- `count`: separate shapes in the picture. Later steps are compared with this number, so count, do not guess.
- `rhythm`: how sizes, lengths and gaps are spread, and where there is **nothing**. "3 groups, 40 to 130 px, bare on the left" is a rhythm. "Many icicles" is not.
- `joins`: `[{"to": "shell-ice", "how": "root melts into the rim, no gap"}]`. Parts that are separated later must still meet here. `[]` when it floats free.

Water, foam or another thrown liquid in the picture: read [experience/water.md](experience/water.md) as well.

## One look per box

Wisps, panes, arms and plates are told apart by silhouette, so every box in such a family has its own `look`. Five wisps with five shapes are five boxes and five looks. Copying one line to nineteen cracks describes none of them.

Example of a whole mass entry: [manifest.md](manifest.md).
