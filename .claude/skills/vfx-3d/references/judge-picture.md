# Judge the picture: keep the look, decide about the motion

**Kind:** Method.

Read this when choosing `ref` or `remake` for a component. The 2D boxes say where something was on the screen. They never say how far away it was, and a drawn or generated picture can also be wrong about direction. So the 3D motion is designed, using the picture as evidence.

## What the picture decides

| Keep from the picture | Free to change |
|---|---|
| Which components exist and what each one means | Depth, always. It is never in the picture |
| Silhouette, line quality, colour, texture character | Direction and path of travel |
| Relative size and where each component is attached | Which way a ring or disc faces |
| Which moment is the strongest | How many particles, their timing and spacing |

The effect must still look like the picture. Its motion does not have to copy it. Change the motion when it makes the effect better in 3D, and write down what changed and why.

## Judge every component before using its motion

Ask these for each component. A "yes" says **what** to rebuild, not that everything may go. Prefer the smallest change that answers it: add depth, change the timing, turn the plane. Use `remake` when the path itself is wrong, and write in `keep` which structure of the picture survives it.

1. **Flat?** All of it lies on one plane facing the camera, or everything comes from one side, although the event happens in a volume. First ask whether the flatness **is** the shape: a spiral, a magic circle, a shock ring and a frost plate are dishes. They get depth (a funnel, a bowl, a second layer), they are not blown up into a sphere.
2. **Contradicts its meaning?** A gathering whose particles move outward, an impact whose sparks fall back in, a ring that does not surround the thing it belongs to.
3. **Impossible from another side?** A ring drawn as a perfect circle although the shot travels sideways, a glow that sits beside the muzzle once the view turns.
4. **Too little evidence?** Two or three pictures with nothing matched between them. A measured path from that is noise.
5. **Dull?** Everything moves the same way at the same time, with no curve, lead or follow-through.

Example. A mage gathers energy at the staff. The picture shows three broad spiral arms that wind into the tip, like a galaxy. Copied flat, they collapse to a line at 90°. Replaced by ribbons from every direction on a sphere, the depth is right and the picture is gone: thirty thin arcs at random tilts read as a tangle of wire. Right: law `vortex` with `arms: 3`, the same direction of turn, the same thick and thin, opened into a funnel along the shot, with a few loose motes on other paths. Rule: **what the eye can count or trace in the picture (arms, wisps, panes, points of a star) keeps its number, direction and proportion. Depth is added to it, never in place of it.** Scattered pieces without structure (sparks, motes) may fill a sphere.

`render` prints hints when a component leaves a large part of the circle empty or hardly moves between pictures. The hint is a question, not a verdict.
