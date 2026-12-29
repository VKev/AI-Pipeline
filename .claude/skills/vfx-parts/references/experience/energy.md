# Energy explosion, laser that locks a target

**Kind:** Experience.
**Source:** one video, 1280 × 678, 30 frames per second: a red laser locks a target on the floor, a purple projectile dives, a purple pink explosion. Hand drawn style with glow, nearly empty dark background.
**Read when:** energy, laser or magic explodes over a dark background.

- Two forces use screen effects: **lock on** and **contact**. While the projectile flies the frame is clean, which is why the contact surprises.
- Lock on: red and blue rings in the outer part of the frame only, red inside, blue outside, 2.9% of the frame height apart. On within three frames, gone in about 1.3 s. The middle stays empty, so the target ring reads. The corners sink to black at the same time.
- Contact: exactly **one** negative frame, one frame after the projectile touches the floor. The black background turns yellow near the centre and pink at the rim. White core and purple rays are **not** inverted.
- After it: a very light colour shift, blue 0.3–0.9% of the frame height outside red, fading with the fire in about 1.5 s.
- The camera stands still. The weight comes from the negative frame and the white dome.
- The chosen reference pictures held exactly one picture of the negative frame. Without the video it reads as a white flash.
- **When building, do not make this frame with `invert`.** Tried: inverting the built scene puts stripes and patches elsewhere, because the picture below the negative is never visible in the video. The version that passed draws that frame as its own shape in the scene. `invert` still fits where no frame has to match.
- Rim grain that has to sit in the same place needs a film in `edge` (`tex`, `grid`, `t0`, `fps`). Noise gives the right kind, not the right place.
