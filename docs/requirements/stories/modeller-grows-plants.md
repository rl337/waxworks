# Modeller grows plants

- ID: `modeller_grows_plants`
- Persona: `harlan_jessop` — botanical modeller

As Harlan, I want to grow a patch from individual seeds without swapping visible meshes.

## Acceptance

- LIVE-03 — Keep root anchors and organ IDs stable through emergence, branching, flowering, fruit and drying. Distinguish species evidence from inferred transitions.
- Test four growth habits, staggered neighbours, wind and an isolated plant. Compare fixed and moving views. Check that the same flower bears the final fruit and no attachment slides.

See [the exploration plan](../../living-environments.md) for evidence and open work.

### First animated mesh

Sample an anchored stem and two folding leaves at frame and shutter times.
Ensure names, material roles and triangle indices survive a seek. Reject
incompatible topology before interpolation. Compare the exact vertices
offered to inspection and ray geometry before attempting GPU acceleration.
