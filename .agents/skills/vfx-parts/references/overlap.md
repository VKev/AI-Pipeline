# Parts that lie on top of each other

**Kind:** Method. Lines marked (EXP) are Experience from one stylized fire effect rebuilt from video.

Read this when a component looks complicated, when a shape seems to change on every picture, and before the plan goes to `vfx-texture`.

Contents: [the idea](#the-idea) · [find the overlaps](#find-the-overlaps) · [is it one part or two](#is-it-one-part-or-two) · [who is in front](#who-is-in-front) · [write it down](#write-it-down) · [seen before](#seen-before)

## The idea

A flat picture shows one colour per pixel, the effect has several layers there. **Most detail in a reference is not drawn detail: it is simple parts covering each other.** Two parts that are not separated here end up in one texture. After that neither can move, cool or die on its own, and the build looks wrong although every number is right.

So a component is finished only when, for every patch of the picture, you can say which part it belongs to, what lies in front and what is hidden behind.

## Find the overlaps

```sh
python scripts/cover.py table INPUT_DIR              # after a first render, or on the plan already in the page
python scripts/cover.py sheet INPUT_DIR SCRATCH/cover.jpg HIT4,CUT3
```

| `table` says | Means | Do |
|---|---|---|
| a picture where the part stands alone | its drawing can be read there | note the picture in `note`, the texture step cuts it there |
| covered by X everywhere | X must be cut away first | check the `order` of both, look at the sheet |
| nobody owns this patch | a part is missing | go back to the inventory |

Then look with your own eyes, picture by picture and enlarged:

1. **Posterise.** Reduce the brightness to four or five steps. A step that keeps an outline of its own (a star inside a blob, a spike across a petal) is a layer of its own.
2. **Go one picture on and one back.** Things that move apart, or cool at another moment, were never one part.
3. **Follow the body.** Shift each picture so that the moving body stays in place. What still moves then lies on it or behind it.
4. **Fit a circle to every stroke.** For rings, arcs and swirls fit one circle or ellipse to each stroke on its own. Centres or radii that clearly differ mean several rings lying on each other, however much it looks like one mottled ring.
5. **Subtract a clean picture** of the same camera and multiply by three. Glassy discs, faint rays and thin smoke appear here and nowhere else.
6. **Look for the rim.** In a cluster of one part all pieces melt into one mass with a single rim. A rim that runs through the middle belongs to another part.

## Is it one part or two

| Sign | Verdict |
|---|---|
| same width, colour and life, only turned or scaled | one part, several pieces |
| both burst from one point, one thick and orange, the other thin and yellow | same birth, same death, growing together: **one card** with both drawn on it. One outlives the other or leaves it: two parts |
| same shape, one bright, one dark, the dark one behind | two parts, one source: write it in `reuse` |
| outline kept, place on the body changes on every picture | its own part, it rides on the body or stays in the world |
| outline changes on every picture, size of the blobs stays | one part made of noise. Not frames, not several parts |
| outline stays, strokes run along inside it | one mesh, the texture slides (`sheet`) |
| a dark or dull patch over the fire that keeps its place | a cooled part in front, not a hole |
| the same outline comes back turned, mirrored or scaled in another hit | one drawing used again: count it once in `shapes`, write it in `reuse` |
| an outline that is an older state of another one, thinner or with holes | the same drawing burning away: an age, not a new shape |

## Two clusters of a different age in one box

A cluster of puffs or flames often is **two clusters, one born a few pictures later**, lying side by side. No single picture tells you: it looks like one cluster with a dark half. Lay out the ages before you settle the part:

```sh
python ../vfx-texture/scripts/clump.py ages FRAMES SCRATCH/ages.png --at 560,300,322;690,250,324 --box 260x180 --age 0,2,4,6,8,10,12
```

One row per appearance (`x,y,birth picture`), one column per age. Read along a row: **one half already red while the other half is still cream** means two clusters. Go back to `vfx-bbox`, give each its own box, then write the lag in the part's `motion` and both outlines in `shapes`. Left as one part, the tile comes out half black and no colour table can repair it.

(EXP: fire arrow) Every one of the four explosions was two balls about two pictures apart. Both use the same drawing, so it is one part with two shapes and two clocks.

## The five that are always forgotten

Around every ring, burst and hit, ask for each of these. Write the part, or write why it is not there:

| Part | Where to look |
|---|---|
| dark or dull patches inside the bright body | they hide the background, a hole shows it |
| dark masses **in front of** the fire and between its tongues: charred spikes, maroon smoke, soot on the floor | mark every pixel that is dark and strongly coloured. They are what gives the burst depth |
| rays or a light veil outside the rim | the clean picture subtracted, times three |
| loose sparks, needles, embers | one picture on: they leave the body |
| a glassy disc with a sharp outer edge, often two or three nested | on the floor or behind the body, before the burst |

(EXP: fire arrow) The first build of the fire ring missed three of the four, and the numbers for the ring itself were still fine.

## Check the count and the size

A box per part on every picture is only useful when the build is held to it. After the first build run `python ../vfx-creator/scripts/likeness.py sizes`: every part is drawn alone and compared with its box in size, place, birth and death. When one part is drawn several times at once, its box covers all of them: say so in `note`, or give one box per copy.

## Who is in front

Every part has an `order`, small is behind. Decide each pair on a picture where both are visible: the one whose outline is complete is in front. A usual stack, back to front, for a fire hit (EXP):

glow → dark spikes → petals or claws → mass → ring → star → thin yellow spikes → needles → embers.

Pieces on a moving body (embers, foam, drops) are in front of it. The halo of a cluster is behind the **whole** cluster.

## Write it down

- `order` for every part, `stack` for the component.
- `note`: the picture where the part stands alone, or what always covers it.
- A part that was missed gets explicit `boxes` and a confidence.
- `split`: name the sign from the table above.

## Seen before

| Seen | Why | Do |
|---|---|---|
| (EXP) one part "claws" gave a texture with thin yellow streaks across it | thin yellow spikes lay over the claws, all in one box | two parts, spikes in front |
| (EXP) the body of an arrow looked like boiling noise | hollow embers lay on a smooth body and fell behind while it flew | embers are their own part, in front of the body, fixed in the world |
| (EXP) the embers were listed behind the arrow | order written from habit | look at a picture where both are visible |
| (EXP) a dull red streak over the fire was read as a gap | the arrow had cooled in front of the fire | its own part with explicit `boxes` |
| (EXP) the stream of a dash looked right in length and speed but thin and cut out | a dark red band, wider and two to four pictures longer, lay behind the bright stream and showed only at its rim | look at the pictures after the bright part has gone: what is still there is its own part |
| (EXP) a gathering ring was cut as one texture and never matched | two thin rings with different centres lay on each other | fit a circle to every stroke first |
| (EXP) a part "hollow embers around the orbs" existed, the light that sits in the hand for 38 pictures did not | one box in the hand was named after the family it looked like, and a whole part was built on that single box | a part that rests on one or two boxes: open those pictures, subtract a clean one, and ask whether the box lies where the part is said to be |
| red lines ran through a mass of flames | the halo was given to every piece | one halo behind the whole cluster |
