# Harlan Jessop: prop modeller workflow

- ID: `modeller_builds_optical_meshes`
- Persona: `harlan_jessop` — Harlan Jessop
- Role: Prop modeller

## Narrative

As Harlan, I build a hollow bottle from a smooth profile, vary its dimensions,
and reuse the same optical material across clear, amber and green versions. I want
the geometry and normals to remain continuous without pretending smooth shading
fixes a faceted silhouette. I inspect topology and optical calculations before
asking for a rendered comparison.

## Acceptance

- MESH-STORY-1: Construct semantic mesh objects with typed dimensions, owned parts, explicit topology and unit conventions; reject invalid dimensions.
- MESH-STORY-2: Lathe a continuous profile with derivative-based normals and preserve a hollow shell and open mouth; inspect seams and boundary cases.
- MESH-STORY-4: As Harlan, I can sweep varying elliptical sections along a rod and thicken a directed shell from an anchored triangle surface. Both deliver closed, consistently wound meshes in metres and reject invalid inputs (MESH-09).
- MESH-STORY-3: Reuse parameterized dielectric optics; verify refraction, Fresnel and absorption numerically without claiming multi-bottle rendered fidelity.

## Implementation

- `src/waxworks/mesh_preview`
- `src/waxworks/models`
- `src/waxworks/rendering/dielectric.py`
- `src/waxworks/assets`

## Evidence and limits

- `tests/test_model_hierarchy.py`
- `tests/test_rod_shell.py`
- `tests/test_lathe_profile.py`
- `tests/test_dielectric.py`
- `tests/test_container_mesh.py`

Numerical components are tested. Full semantic hierarchy migration and rendered optical/visual acceptance remain partial; production-local results are not general renderer support.

Use temporary fixture outputs or ignored build/ for checks; retain authored sources.
