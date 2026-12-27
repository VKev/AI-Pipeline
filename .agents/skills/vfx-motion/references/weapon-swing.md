# Weapon swings: one flat circle, and the force keeps sliding up the blade

**Kind:** Knowledge. Fitting the circle and reading a video (points 1 and 5) are Method.

Read this when a sword or any other held weapon is swung, before writing anchors or `via` points for the band.

Arm and weapon turn around the shoulder, so the tip draws **one circle on one plane**, radius arm plus weapon, 1.6 to 2.4 m for a sword. A cut down that flows into a sweep back is usually the same circle going on. The most used slash meshes of the library are flat to 0.1 % with a constant outer radius.

1. Do not give every point of the path a depth of its own. It fits the picture and kinks from everywhere else. List 8 to 20 pixels of the tip path and fit the circle:

   ```sh
   python scripts/arc.py fit SCRATCH/arc.json
   ```

   It prints the distance to the drawn path, usually under 10 px. The centre must land at the attacker's shoulder and the blade must lie on a radius when it stops. Both together are good evidence that the plane is right. If one circle does not follow the drawing, fit each cut on its own.
2. Anchors, `via` points, dust and residue of the swing all lie on that circle or start from it.
3. The slash does not end when the band is drawn. Give the strokes their own path: they follow the tip along the arc, and when the sword stops they **run on up to the blade**, slowing down, until the band is gone. Emitters `along` the arc with staggered births and different speeds show this in the 3D view. A band that appears and stands still is wrong motion, even when every position is right.
4. Marks thrown off by the hit (hooks, claws, flame blades) need a change of shape next to their flight: shut when they leave, open at the peak, thin, then broken. Say it in `why` or `note`, so that the later steps build frames and not one stamp.

5. **Matter inside the band has its own motion.** With a video reference, write three things per stretch of the arc: when it arrives, when it leaves, and how fast the strands inside travel in metres per second. The outline alone gives a sticker that appears and fades. `../vfx-creator/scripts/closeup.py flow` reads arrival, departure and strand speed as soon as a layer with a path exists; before that, unroll two neighbouring pictures by eye and follow one hole or one bright strand.
6. The crest usually drifts outward by 5 to 20 cm after the blade has passed (EXP: water slash). Record it as a second shape of the same arc plus one curve, not as a new depth per point. Fit it in the picture (`closeup.py fit`), never on the plane: where the ring is seen edge on, plane distances explode and the path folds.
