# Grass parameters

Local art-directed plant families, not botanical growth simulation. Sources: grasses.py, with mixed scene placement in environment.py.

- `family`: `GrassFamily.FINE_MEADOW`, `TUFTED`, or `REEDLIKE`. Controls mature height, blade width and blades per tuft.
- `maturity`: finite 0–1, independent of health. Controls height and width. Above 0.7, some stems have tapered seed spikes.
- `vitality`: finite 0–1. Zero is dead straw, one is live green; intermediate values give drying/yellowing. Lower vitality increases droop and roughness. A young dead plant remains small and lacks seed heads.
- `seed`: deterministic variation in blade angles, size and bend.

`GrassPatch(GrassSpec(...)).build(name, positions)` produces a typed GrassMesh. Positions are base xyz coordinates in metres, Z up. The appearance resolver obtains colour from the mesh's spec rather than encoding parameters in its name.

Scene mixes 90 deterministic patches across three families, young/mature plants and fully dead/partially dry/live plants. Growth and death are static parameters, not animated transitions. Grass is confined to the backdrop bank; the established party footpath stays clear.

Validation covers all three families at maturity and vitality 0, 0.5 and 1, finite geometry, deterministic generation and rejection of invalid maturity.

Foreground understory: deterministic young tufts are placed in gaps beside pebble clusters. An artistic scaffold/seating shade mask reduces maturity further. Walkways, standing areas, vessel bases and stone footprints are excluded. `tuft_radius_m` controls root spread (0.012 m for these compact tufts).

## Particle motion prototype

`PlantParticles(plants, wind)` owns one pinned-root/moving-tip pair per tuft. `NoiseWind` is injected and samples continuous 3D value noise, advected over time. Patch scale (metres), advection speed and force strength are configurable. Nearby tufts share coherent wind but have individual spring state. Vitality changes stiffness and damping.

Simulation uses fixed 60 Hz integration; wind forces update at 10 Hz. A 12 Hz, two-channel quantized angular cache is interpolated during playback. The 216-second scene has 6,075 root/tip pairs, 2,593 cached frames, and approximately 30 MiB of motion data. Scrubbing reads the cache, independent of playback history. Grass meshes retain root/particle bindings; the vertex shader bends blades and adjusts normals, with roots fixed. The rest of the scene is unaffected by the deformation.

Rain uses the existing free-rain event stream as a second particle source. Vertical drop paths are tested against a small tuft canopy proxy. The earliest eligible canopy intercept adds a lateral impulse to that tuft; the visible rain event ends there. There are 79 intercepted free-rain events in this build. Scored vessel impacts are excluded. Contact tests use rest-pose canopy height, not animated per-blade collision, and impulse size is art-directed rather than derived from measured drop mass. Rain does not yet accumulate water mass on leaves.

Limitations: reduced two-point dynamics rather than a full stem chain; no plant-to-plant collision or breakage; shadows are still generated from rest geometry, while visible/depth/refraction passes use deformed geometry. The cache and deformation are currently wired to the WebGL preview, not the Metal renderer. These are the first local particle-motion assets, not a completed general physics engine.

Validation: `check_plant_motion.py` checks wind coherence, independent rain response, deterministic replay, bounded displacement and scored-event exclusion. Browser playback completed without reported shader errors.
