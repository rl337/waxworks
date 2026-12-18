# Reed Bed

Production 002 · Richard Lee · 228 seconds at 24 fps · picture in review

A single camera follows a scarlet pimpernel through rain, germination,
pollination and seed return. The [public timing reference](timing.json)
covers frames 0 through 5471. The charged storm has 22 lightning events.
Use its thunder frames directly. The 29-event study predates this shot.

## Inspect the project

From the Waxworks root, run these checks without starting a render.

    waxworks projects validate reed-bed
    waxworks projects status reed-bed

The timeline binding selects scripts/reed_timeline.py. The cycle renderer
in scripts/reed_production.py uses absolute frames. The diagnostic board
ends before seed return. Use the cycle for the full film. The independent
weather.py sketch is historical. See [botany](BOTANY.md), [soil](SOIL.md),
[form](FORM.md) and the [continuity review](PASS-4.1.md).

Background rendering is off in the public edition. The current preview
adapter requires an explicitly selected SSH host in WAXWORKS_SPARK_HOST,
the generated exposure plan and the opening storm plate. Generate these
in the production workspace before enabling idle previews. No credentials,
remote address, movie, private exchange or Submediant mix is distributed here.
The timing reference is informational and cannot replace the signed-off
private handoff for downstream edition tracking.

Original software MIT. Original creative assets CC BY 4.0, Richard Lee /
Waxworks. Third-party references remain with their respective owners.

## Shot design and portrait review

[Shot framing](shot-framing.json) names the subject of each of the 19
sections in [the picture clock](timing.json). Edit the subject and crop
together when staging a shot. For example, the worker enters from the left
at frame 3108, so its centre key is 0.17 of the landscape width. The crop
uses the full height and eases between keys across section boundaries.

    python scripts/reed_idle.py assemble 2880 --stop 3840 --target instagram

TikTok uses the same track. Review the silent crop against cached picture
before accepting it. Later beats without verified picture have provisional
keys. The score handoff and original landscape camera remain unchanged.
