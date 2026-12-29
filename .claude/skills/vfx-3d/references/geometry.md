# Geometry techniques, one by one

**Kind:** Knowledge. Engine names were checked against the official documentation at the end of 2026.

Read this in step 3 for the parameters of a form, in step 5 when a part disappears at some angle, and when a technique has to be named in Unity, Niagara, Bevy or an engine of your own. Which kind to choose: [SKILL.md](../SKILL.md#seven-kinds-of-geometry) and [choose-form.md](choose-form.md).

Contents: [forms and parameters](#forms-and-parameters) · [from five sides](#from-five-sides) · [whole components](#whole-components) · [deforming a mesh](#deforming-a-mesh) · [engine names](#engine-names) · [sources](#sources)

## Forms and parameters

`size` holds two numbers in metres. `map` is explained in [uv.md](uv.md).

| Form | For | `size`, further keys | `map` | Trap |
|---|---|---|---|---|
| **camera facing** | | | | |
| `sprite` | glow, flash, round puff, dot | width, height | `card`, `grid` | one large card alone is the same picture from everywhere: three to five smaller ones, scattered |
| `card` | structured cluster round a point | width, height, `count` 2–3, `bias` each | `card`, `grid` | perspective or a tail painted into the cell |
| `bulge` | shining ball, bubble with a thick rim | width, depth of the belly | `card`, `polar`, `wrap` | somebody can walk behind it: then `dome` |
| **axis locked** | | | | |
| `streak` | spark, drop, chip stretched along its velocity | length, width | `card`, `grid`, `along` | flying at the eye it is a dot |
| `spike` | thorn, bolt, tongue growing from a point | length, width at the root | `card`, `grid`, `along` | the pivot is at the root, not in the middle |
| `upright` | standing flame, thin pillar, rising heat | width, height | `card`, `grid`, `along` | from above a standing card: add something on the floor |
| `plume` | stream of smoke with its root on the source | length, width | `card`, `grid`, `along` | loose from its root it is cotton |
| `strip` | beam, energy wire, soft trail along a curve | length, width, `to`, `bend`, `around` | `along`, `card`, `grid` | wider than 15 % of the bend it splays: `band` |
| `trail` | tail of something that flies | length, width | `along` | folds where the mover turns sharply |
| **flat, fixed** | | | | |
| `ring` | shock wave round an axis, magic circle | diameter, width of the rim, `axis` | `polar`, `spiral`, `along`, `card` | a line from the side: add a standing `wall`, or two rings shifted along the axis |
| `disc` | portal, front of a jet, pattern across an axis | diameter twice, `axis` | `card`, `polar`, `spiral` | same as `ring` |
| `ground` | scorch, crack, puddle of light, circle at the feet | diameter, width of the rim, `foot` | `polar`, `card`, `spiral`, `planar` | flat from low down is **right** |
| `arc` | flat slash | diameter, width, `from`, `sweep`, `axis` | `along`, `polar`, `card` | a thin line on edge: tilt the whole plane, or a second arc 10–20° off |
| **crossed planes** | | | | |
| `cross` | flame spike, thick ray seen from around | length, width; two or three planes **that contain the axis** | `card`, `grid`, `along` | an X along the axis |
| `flower` | muzzle fire, directed burst | length, width; one front plane **across** the axis and 3–6 side planes | `card`, `grid` | front and sides are two different drawings: round in front, root and tip at the side |
| **stretched along an axis** | | | | |
| `tube` | thick beam body, pillar of light, spout | length, diameter, `to` | `wrap`, `along` | open mouth: fade both ends or cover them |
| `cone` | fire cone, wind funnel, lamp beam | length, diameter of the wide end | `wrap`, `along` | straight edges show: fade along the length, disturb the rim with noise |
| `wall` | wave or wind standing round the feet | diameter, height | `wrap` | a thin ring from above: add `ground` |
| `dome` | shield, covering dome | diameter, height, `proof` | `wrap`, `polar`, `spiral` | pattern crowded at the pole: hide or fade it |
| `shell` | ice or energy armour on a body | height, diameter | `wrap`, `atlas` | a smooth tube looks like plastic |
| `helix` | strip wound round a beam or body | length, diameter | `along` | a plain circle along the axis |
| `band` | roll of dust, wide wind, leaning wall | diameter it wraps, width, `lean`, `curl` | `along` | one `lean` for all: at one angle all of them are thin |
| `vortex` | whirl with countable arms, gathering funnel | diameter, depth, `arms` | `along`, `spiral` | wrong number of arms is a wrong shape |
| **solid** | | | | |
| `solid`, `prop` | rock, ice, chips; things with a name | length, thickness | `atlas`, `planar` | writes depth, takes light |

Crossed planes that add light are twice as bright where they meet, so take some away near the axis. Shift `u` or take another cell per plane, or they mirror each other. Fade a plane that is nearly parallel to the view (multiply by |N·V|).

## From five sides

What always happens, so that you know in advance where a part needs support:

| Kind | From the side | Along the axis | From above | At floor level | Support |
|---|---|---|---|---|---|
| `cam` | full | full | full, but a card with a base stands up | full | several small cards round the centre; split a flat base off as `ground` |
| `axis` | full | a dot | thin when the axis stands | full | a `disc` or `sprite` at the root that fades in when the eye is in line |
| `flat`, axis upright | | | full | **a line** | a low `wall`, dust `sprite` on the rim. A real ground mark: `thin` |
| `flat`, axis level | **a line** | full | a line | varies | two rings shifted along the axis, or a `band` on the same path |
| `cross` | full | **an X** | an X when the axis stands | full | `flower`, or a `disc` across the axis |
| `flower` | full | full, front plane | full | full | |
| `tube`, `cone` | full | the inside | the inside when upright | full | fade both ends, a bright core inside |
| `dome` | full | full | full | full | fade the lower rim |
| `band`, `helix`, `vortex` | varies | a ring | a ring | varies | each band its own `lean` |

What has to survive is **the whole component**, not every part. A wave may vanish at floor level as long as its dust and its wall still tell that there is one. A part of **another** component may give the support when it sits at an end of this one: along a beam the glow at the target covers the X. A lens streak has no place in space: `screen`, not `strip`.

## Whole components

Combinations that stand from every angle. A frame to think with, not a list to fill in: what the reference does not show is not added.

| Component | Carries the side view | Carries the axis and the top | Joins both |
|---|---|---|---|
| beam | `strip` or `tube` body, a core inside | `disc` at both ends, `ring` round the axis | `helix` |
| muzzle fire | side planes of a `flower`, `cone` | front plane of the `flower` | `streak` sparks |
| explosion | `card` or scattered `sprite` | the same cluster, it has no axis | `ring` wave, `solid` debris, `ground` scorch |
| wave on the floor | low `wall`, dust `sprite` on the rim | `ground` | `streak` chips thrown up |
| slash | tilted `arc`, a second one 10–20° off | `arc` | bright `strip` along the edge, `streak` chips |
| shield | `dome` with a bright rim | `dome` | `ground` at its foot, `sprite` flash where it is hit |
| tornado, funnel | dark `cone` as body | `vortex`, or a whirl on the `ground` | `band`, each its own `lean` |
| portal | `disc` with a spiral, `ring` as rim | `disc` | a shallow `dome` behind it for depth |
| gathering | `vortex` with the counted arms | `vortex` | `streak` drawn in, `sprite` core |

## Deforming a mesh

These change the outline without adding a part:

- **Vertex offset by noise** along the normals: the rim of a cone or tube is no longer straight. Needs 24 segments around and 6 along.
- **Twist, taper**: a tube becomes a funnel or a drill.
- **Vertex colour**: alpha 0 at open ends, 1 in the middle. The cheapest way to hide a cut, for any texture.
- **Fresnel, N·V**: shells bright at the rim. Flat planes the other way round: fade them when seen on edge.
- **Soft particles**: fade where a surface cuts into the floor or a body.

## Engine names

| Kind | Unity Particle System | Unity VFX Graph | Unreal Niagara | Bevy (`bevy_hanabi`) | Own engine |
|---|---|---|---|---|---|
| `cam` | Render Mode **Billboard**, Alignment **View** or **Facing** | Output Particle Quad + Orient **Face Camera Plane** or **Face Camera Position** | Sprite Renderer, Facing Mode **Face Camera** or **Face Camera Plane** | `OrientModifier` with `ParallelCameraDepthPlane` or `FaceCameraPosition` | vertex = centre + right·x + up·y, both from the view matrix |
| `axis` | **Stretched Billboard**, **Vertical Billboard** | Orient **Along Velocity** or **Fixed Axis** | Sprite Renderer, Alignment **Velocity Aligned** or **Custom Alignment** | `AlongVelocity` | long = axis, across = normalize(cross(axis, eye − centre)) |
| `strip`, `trail` | module **Trails**, Trail Renderer, Line Renderer | Output **ParticleStrip** Quad | Ribbon Renderer, Facing Mode **Screen** | particles with one ribbon id | triangle strip, across computed at every point |
| `flat` | **Horizontal Billboard** for the floor, else Render Mode **Mesh**, Alignment **World** or **Local** | Output Particle Mesh, or Quad + Orient **Advanced** | Mesh Renderer, or Sprite with **Custom Facing Vector** | `EffectAsset::mesh` without `OrientModifier` | model matrix, no culling |
| mark on terrain | Decal Projector | Output Particle Decal | Decal Renderer | `ForwardDecal` | projected box, reads depth |
| `cross` | Mesh `cross-planes` | Output Particle Mesh | Mesh Renderer; strips: Ribbon Shape **Multi-Plane** | own mesh | two or three quads on one axis in one mesh |
| `stretch` | Render Mode **Mesh** | Output Particle Mesh, Output Mesh | Mesh Renderer; tube on a path: Ribbon Shape **Tube** | `Cylinder` without caps, `ConicalFrustum`, `Sphere` | mesh with its own UV and vertex colour |
| `band` | Mesh, or Line Renderer Alignment **Transform Z** | ParticleStrip + custom orient | Ribbon, Facing Mode **Custom** or **Custom Side Vector** | mesh built along the path | strip whose across comes from the frame of the path, not from the eye |
| `solid` | Mesh + opaque material | Output Particle Lit Mesh | Mesh Renderer | mesh + `StandardMaterial` | opaque pass |

Say in every engine: the **pivot** (in the middle by default, at the root for `spike`, `upright`, `plume`), and the **draw order** (solids first, transparent after, of two nested shells the back side first). Face Camera Plane and Face Camera Position differ only at the rim of the picture and for large cards close to the eye.

## Sources

- [Unity: Renderer module](https://docs.unity3d.com/Manual/PartSysRendererModule.html), [VFX Graph: Orient](https://docs.unity3d.com/Packages/com.unity.visualeffectgraph@17.2/manual/Block-Orient.html), [Output Primitive](https://docs.unity3d.com/Packages/com.unity.visualeffectgraph@17.2/manual/Context-OutputPrimitive.html)
- [Niagara: render modules](https://dev.epicgames.com/documentation/en-us/unreal-engine/render-module-reference-for-niagara-effects-in-unreal-engine), [ribbon properties](https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/NiagaraRibbonRendererProperties)
- [bevy_hanabi: OrientMode](https://docs.rs/bevy_hanabi/latest/bevy_hanabi/modifier/output/enum.OrientMode.html), [EffectAsset](https://docs.rs/bevy_hanabi/latest/bevy_hanabi/struct.EffectAsset.html), [Bevy: ForwardDecal](https://docs.rs/bevy/latest/bevy/pbr/decal/struct.ForwardDecal.html)
- [VFX Apprentice: textures, meshes, shaders](https://www.vfxapprentice.com/blog/textures-meshes-shaders-vfx-basics). Effects taken apart by their makers: [breakdowns.md](../../vfx-parts/references/experience/breakdowns.md)

Not on these pages, general knowledge not checked per version: Sprite Alignment of Niagara, Trails, Line Renderer and Decal Projector of Unity, built-in meshes of Bevy.
