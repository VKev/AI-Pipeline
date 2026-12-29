# Electric shot, wind up then release

**Kind:** Experience.
**Source:** one energy arrow, video 1280 × 714, 30 frames per second, one still camera during the wind up, a jerk at the shot.
**Read when:** sparks of a shot look longer and softer than before it, or the effect rests during a wind up and then bursts.

- Wind up, 57 frames: the frame is completely clean, no shake, no blur. The flare across the core sticks to the core, so it is a part in the scene and no screen effect.
- The shot, five frames in a row, each smeared along **its own angle**. All sparks of one frame are parallel although they fly different ways: 3° 15 px, 61° 17.5 px, 3° 12.5 px, 13° 10 px, −7° 10 px. In the sixth frame only a third of the sparks are long: the smear has ended. The camera jerked during the exposure, `smear` together with `shake`, no tails of single particles.
- `detail.py smear` of `vfx-texture` found four of the five. It missed 61° because beam and petals run another way. When 80% of the sparks in a frame are long but not parallel, look at the far sparks alone.
- A drawing lifted from those frames **carries the smear**. Building with it, leave `smear` off.
- The flash of the shot does not cover the frame: the far corners rise by 1–2 of 255. It swallows the grey of the scene instead of only adding light: red falls below the background. Built with a dark `alpha` layer **under** the additive one. On top it eats the light as well.
