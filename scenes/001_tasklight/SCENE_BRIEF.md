# Scene 001 — Tasklight

**First official Waxworks production scene.** A real-product-led modelling and
optics study: a drawer-equipped industrial desk, an articulated task lamp and an
liquid-filled hollow amber bottle, with lamp and bottle standing on the desktop.
The drawer desk direction was selected by Richard on 2026-12-11.

## Creative frame

A quiet, workmanlike desk at dusk. A dark task lamp reaches towards an amber bottle;
its warm pool of light reveals the bottle wall and produces a concentrated coloured
caustic on the gray desktop. A low masthead camera shows the folded lamp, Issues-labelled bottle and removed
screw cap near the desk edge. The documentation overlays the Waxworks logo on
the right. Liquid, label and cap are included; no people or imported legacy assets.

## Product references

| Object | Reference | Published dimensions used | Estimated details |
| --- | --- | --- | --- |
| Industrial desk | [ULINE H-9730](https://www.uline.com/Product/Detail/H-9730/Office-Desks/Industrial-Steel-Desk-66-x-30) | Actual 66⅛ × 29½ × 29½ inches; 1-inch top | Panel layout, drawer travel, pulls, feet |
| Task lamp | [Anglepoise Type 75](https://www.anglepoise.com/product/type-75-desk-lamp-jet-black/) | 195 mm round base; 145 mm shade diameter; 192 mm shade height | Arm lengths, pivots, limits, spring linkage, shade profile |
| Hollow bottle | [ULINE S-15651 / S-25843 technical drawing](https://www.uline.com/PDF/RS-15651-SPFR.pdf) | 6.64-inch height; 2.94-inch diameter; 28-400 finish | 2 mm wall, 4 mm bottom, inner profile, threads, optical absorption |

Reference records are dated, use SI conversions, and distinguish published facts
from estimates. The Type 75 EU V5 drawing gives 71 cm horizontal and 90 cm vertical reach.
Only independently authored geometry/materials are created. No manufacturer CAD or logos are bundled. Manufacturer photographs are kept
separately as attributed local study references, not textures or release assets. Product rights are not relicensed by our asset
license; there is no exact-replica or engineering certification claim.

## Authored sources and build

Maintained creative source: `local-assets/productions/001_tasklight/`.
Generated review package: `build/scenes/001_tasklight/`.
Source files include `reference_products.json`, `tasklight_scene.py`,
`build_scene.py`, `preview.html`, `test_tasklight_scene.py` and pinned local
`requirements.txt`. Existing gallery/catalog definitions are preserved.

From the repository root:

```bash
.venv/bin/python local-assets/productions/001_tasklight/build_scene.py
.venv/bin/python -m pytest -q local-assets/productions/001_tasklight/test_tasklight_scene.py
```

The browser review package includes the complete scene and individual static GLBs,
OBJ, authored look, original baked roughness textures, source hashes, pose tracks,
five motion GIFs and a static reference frame. These model-review images explicitly
use the Python reference; WebGL serves browser inspection. Native final rendering
must use the Metal path and may not discard the lamp/textures to pretend completion.

## Production gates

| Gate | Current evidence | Remaining acceptance |
| --- | --- | --- |
| Reference | Three real products; dimension/assumption ledger | Refine unknown dimensions when useful |
| Mesh | First explicit meshes; five open-top drawers; hollow bottle; articulated lamp | Bevels, locks, grommets, threads, accurate shade/linkage, full 2.5 m cable length, silhouette review |
| Material | Typed look, original roughness grain and portable PBR export | Optical absorption, polished glass review, finish refinement |
| Rig | Telescoping drawer rails; connected lamp base/shoulder/elbow/shade/switch; Bézier cord edge anchors and tail controls; bottle root lift | Joint/collision review; no claimed spring dynamics; glTF animation export pending |
| Light | Emitter follows lamp rig and aims at bottle | Native authored-light rendering, shadows |
| Glass | Closed glass material volume around an open cavity | Refraction across both walls; Fresnel; absorption along interior path |
| Caustics | Acceptance target specified | Photon/light transport implementation and receiving-surface image evidence |
| Final | Not complete | Reviewed Metal hero still, closeups and motion; repeatable bounded render |

No stage is approved by attractive preview output alone. The optical final requires
three matching views: lamp off, lamp on with caustics disabled, and lamp on with
caustics enabled, using the same camera, exposure and seed. The caustic must move
with the lamp/bottle and disappear with the lamp off or bottle removed. Surface
roughness should broaden it; thicker amber paths should absorb more light.

Initial budgets for the future optical implementation: 512×512 inspection <=10 s
warm; 1024×1024 hero <=120 s warm; memory <=2 GiB; cancellation checkpoint <=1 s,
excluding already submitted bounded GPU work. These are targets, not measured
performance promises. Freeze quality/sample settings before timing comparisons.


## Mechanical rig revision

The lamp pedestal now bridges the base and shoulder hinge. Each drawer owns paired
three-stage telescoping rails: fixed cabinet mount, half-travel carrier and full
350 mm drawer travel; the centre drawer has hangers attached beneath the desktop.
All five drawer controls are exercised together in the review clip.

The cord uses four cubic Bézier spans from the base socket across the desktop and
over its left edge. Base yaw moves the socket anchor; the desk-edge anchor stays
fixed. `CordPose.sway_m` and `curl_m` deform the hanging tail. This is an authored
curve rig, without gravity, collision solving or constant-length constraints;
the full product's 2.5 m cord and plug remain future modelling work. The browser's
“Bézier cord flex” clip exercises these controls independently of the lamp.


## Type 75 reference fit and paint

Type 75 replaces the Original 1227. Manufacturer full-view, spring-detail and
scale drawings are kept as local reference images with their own attribution,
separate from original creative asset licensing. `reference-fit.html` compares
those references and records published dimensions versus manual fitting estimates.
The mesh has a circular low base, flat links and a deeper sampled bell shade.
Spring eye pins connect to a yoke and long tie rod driven by the upper arm;
coil pitch deforms with anchor separation, including when only the elbow moves.
This is a geometric approximation; exact force balance and ventilation slots
remain pending. `springs-rig.gif` isolates the deformation for review.

`LampFinish.color` accepts sRGB `#RRGGBB`; `scene_look(lamp_color=...)` converts it
to linear material values. Build with `--lamp-color '#365f80'` to apply that colour
to exported base, arms and outer shade. The live colour picker affects preview
only; chrome, cable, reflector and other objects retain their own materials.


## Caustic receiving surface

The lamp model is accepted for this scene. The desktop now has a dedicated warm
neutral matte laminate material: linear base RGB (0.48, 0.465, 0.44), metallic 0,
roughness 0.76 modulated by an original fine grain tile (400 cycles/metre).
The shared preview/export roughness map keeps effective roughness above 0.59;
no light patterns or caustics are painted into it. Native authored-light transport
and glass optics remain pending. The current bake represents roughness variation,
not geometric displacement. Subsequent visual work concentrates on the glass.

## Temporary browser optical prototype

Authorized temporary WebGL optical work lives in the local scene sources:
`build_optical_preview.py`, `optical.js`, `optical.html` and
`check_optical_math.py`. Build with the first script to produce `optical.html`
and the self-contained `optical-standalone.html` under the scene build directory.
The bottle mesh's radial cross-section drives analytic conical/ring intersections,
Snell refraction, total internal reflection and Beer–Lambert absorption. A bounded
96×96 forward light-path pass in JavaScript deposits transmitted energy into a
128×128 map, sampled by the WebGL camera-ray shader. Eight interfaces per path;
point emitter at the scene lamp position; no remote execution or silent fallback.

This is an optical closeup over a desk plane, not the complete scene renderer.
Caustic density is approximate and brightness uncalibrated; reflected environment
uses an approximation. Rough-glass scattering, area-light sampling and dispersion
are absent. Native Metal remains unchanged. JavaScriptCore checks cover wall
intersection, Snell law, nonzero caustic deposits, lamp-off removal and absorption
changes. Browser shader compilation and visual isolation checks remain pending:
this session cannot bind the local HTTP server and browser policy rejects file URLs.
Do not count this prototype as optical-final acceptance.
