# Dace produces a reusable scene look

| Field | Value |
|-------|--------|
| id | `foundry_operator_produces_scene_look` |
| persona | `dace_tsutsuma` — Dace Tsutsuma |
| role | Look-development artist |
| title | Build a scene from reusable textures, shaders, lights, a camera, and a world |

## Narrative

As Dace Tsutsuma, I want to compose reusable surfaces, lights, a camera, and a world, so I can change the mood of a scene without rebuilding its geometry.

I produce the office look from its authored defaults, then adjust a light and a material through their documented parameters. I inspect the resulting scene document and confirm that the placements and unrelated settings remain intact. I reuse the look and expect the same inputs to produce the same document. A misspelled parameter must fail rather than silently leave the old look in place. This story ends at a look document; it does not claim a rendered image.

## Acceptance criteria

- D-01: A look contains typed textures, shaders, lights, exactly one camera, and one world.
- D-02: Overrides change only their intended targets; placements remain intact.
- D-03: Anchored camera/light locations resolve to world metres; unknown groups, IDs, parameters, and missing anchors fail.
- D-04: Repeated equivalent inputs produce identical documents; defaults and knobs are demonstrated by doctests.

## Implementation

- `src/waxworks/assets/meta_object.py` — `Texture`, `Shader`, `Light`, `Camera`, `World`, `SceneLook.produce`
- `src/waxworks/assets/minimalist_office_look.py` — curated office instances
- `produce_minimalist_office()` — produces a renderer-independent scene document
- Requirements PFA-09–PFA-12
- Schema [scene objects](../../reference/scene-objects.md)

## Validation

- Doctests on the objects, run by `tests/test_scene_objects_doctests.py`
- `./run_checks.sh`

Persona: [Waxworks cast](../../personas.md).

Implementation and verification status: [story plan](../../story-implementation-plan.md).
