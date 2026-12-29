# Weapon swings: one flat circle

**Kind:** Knowledge. Fitting the circle and cutting the mesh are Method.

Read this when a sword or any other held weapon is swung, before writing anchors, `via` points or the `arc` of the band.

Arm and weapon turn around the shoulder, so the tip draws **one circle on one plane**, radius arm plus weapon, 1.6 to 2.4 m for a sword. A cut down that flows into a sweep back is usually the same circle going on.

1. **Fit the circle, never give each point a depth of its own.** Guessed depths fit the picture and kink from everywhere else. List 8 to 20 pixels of the tip path (keys: `scripts/arc.py --help`):

   ```sh
   python scripts/arc.py fit SCRATCH/arc.json
   ```

   It prints the distance to the drawn path, usually under 10 px. The centre must land at the attacker's shoulder, and the blade must lie on a radius when it stops. If one circle does not follow the drawing, fit each cut on its own.
2. **Everything of the swing lies on that circle or starts from it**: anchors, `via` points, dust, residue. `from` and `sweep` of the part come from the fit.
3. **Cut the mesh from the circle.** It is absolutely flat with a constant outer radius. To see its face from the side tilt the whole plane, or lay a second arc 10–20° off. Do not twist it.

   ```sh
   python scripts/arc.py mesh  SCRATCH/arc.json SCRATCH/mesh/band.obj --from 0 --to 6.9 --out -0.5 --in 1.1
   python scripts/arc.py check SCRATCH/mesh/band.obj            # under 4 % out of plane, radius off by less than 6 %
   ```

   u runs with the slash, 0 at its start, 1 at the blade (the other way round than `arc-*` of the stock), v = 1 at the outer edge. A negative `--out` leaves room for strands thrown beyond the tip. The width that is seen comes from the texture. Two cuts in a row are two stretches of one ring, 1–3 m over each other, sorted by `order` and `bias`.
4. **The slash does not end when the band is drawn.** The strokes follow the tip along the arc, and when the sword stops they run on up to the blade, slowing down, until the band is gone. A band that appears and stands still is wrong motion, even when every position is right.
5. **Matter inside the band has its own motion.** From a video write per stretch of the arc when it arrives, when it leaves, and how fast the strands travel in metres per second: follow one hole or one bright strand through two neighbouring pictures. After a first build `../vfx-creator/scripts/closeup.py flow` measures it.
6. Marks thrown off by the hit (hooks, claws, flame blades) change shape in flight: shut when they leave, open at the peak, thin, then broken. Say it in `why`, so that the later steps build stages and not one stamp.
7. The crest may drift outwards by 5 to 20 cm after the blade has passed (EXP, one water slash). Record it as a second shape of the same arc plus one curve.
