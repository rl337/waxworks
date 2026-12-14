# Reed Bed landscape reference

## Upper Bidwell Park, Chico, California

Look across a fictional open bench toward the foothills around Big Chico
Creek. Frame the low saddle between two stepped ridges. Keep oak silhouettes
at the sides, away from the descending drop. Use a worn stone just right
of centre to recognise the same ground across the three seasons.

- [City of Chico, park overview](https://chicoca.gov/Our-Community/Parks-Recreation-and-Experience-the-Outdoors/Bidwell-Park/About-Bidwell-Park/)
  gives the terrain context. [Bidwell Park Wildflowers](https://bidwellparkwildflowers.com/)
  provides local colour and shape references.
- [Friends of Bidwell Park, vascular plant inventory](https://friendsofbidwellpark.org/issues/vegetation/vascular-plant-species-in-bidwell-park/)
  lists 49 Anagallis arvensis (scarlet pimpernel), 272 Draba verna,
  683 Poa annua and 29 Aira caryophyllea in Upper North and Upper South.
  These are area records, not proof of co-flowering in one patch. Use
  silver hairgrass as the local reference. Our Aira praecox mesh remains
  a related stand-in pending review.
- [UC ANR, Annual Range Forage Production](https://ucanr.edu/sites/default/files/2018-10/293487.pdf)
  informs the seasonal sequence. Autumn rain triggers emergence, cooler
  winter slows growth, spring warmth brings a surge, then soil dries.
  Use several light cycles to span that gap. Keep the single storm as
  the dramatic beginning of the rainy season.

The ridge profiles, field density, lightning and extent of exposed clay
are artistic choices. Confine deep cracks to a fine-sediment foreground
hollow in the 3D pass. Add basalt fragments and old litter farther out.
No surveyed camera position or measured species abundance is implied.

## Blocking review

Run `python scripts/foothill_study.py` from the project root. The three
1600 × 900 colour keys and comparison are under
`build/productions/reed-bed/foothills/`. These deterministic 2D sketches
test horizon placement and seasonal contrast only. The next test needs
real terrain geometry, camera parallax and instanced plants.

## Riverbed Resonance handoff

See [the drip tests](../../productions/rain_cave/drips/STUDY.md) and
[weather preview](../../productions/rain_cave/WEATHER_PREVIEW.md).
Carry forward impact timestamps, off-axis spreading, recoil, uneven
secondary drops and shared wetness history. The 64 × 64 grid covers
12 metres per side, so each cell spans 187.5 mm. Use it for distant
coverage only. Resolve individual splash marks locally, displace loose
grains and let water soak in. Compare dry crust and already damp soil
under identical impacts before integrating the camera descent.

## Storm sky motion study

Run `python scripts/storm_study.py` for matched stills ten seconds apart,
or add `--movie` for the 240-frame 720p preview. The script uses Clang,
NumPy, Pillow and imageio-ffmpeg. Outputs stay under
`build/productions/reed-bed/foothills/storm-volume/`. The view gives the
sky more room by shifting the existing ridge plate down 22% of the frame.

The [UIUC cloud catalogue](https://www.meteor.iastate.edu/~mt206/scout_pres/clouds/more_fair_cumulus.html)
describes the lifting condensation level. The [WMO cumulus description](https://cloudatlas.wmo.int/en/definition-cumulus-cu.html)
guides the sunlit towers. Compare the [storm base](https://cloudatlas.wmo.int/en/observation-of-clouds-from-aircraft-descriptions-cumulonimbus.html)
with the distant, flatter deck.

The CPU study traces a three-dimensional density field. A nominal 1 km
condensation level softens over a shallow layer. The same altitude appears
at different screen heights with distance. Unequal towers share that base.
The field advects right and towards the viewer with faster flow aloft.
Fine detail rises through the envelope and the principal tower grows.
Lighting probes towards the sun approximate self-shadowing. The heights
and velocities are artistic parameters. This is a procedural model, not
a forecast or fluid simulation. Terrain shading remains fixed. Rain shafts,
lightning and moving shadows on the ground are separate integration work.

### Accelerated cloud development

Run `python scripts/storm_study.py --timelapse` for a 15-second study
at 24 fps. Each frame samples another half second of atmospheric time
(12× playback, three simulated minutes). Use the same seed and camera
as the normal-speed clip. The first ten simulated seconds share its
motion. Later, the low shelf erodes as the wind carries it across the
view. Two rising cells behind it join the main deck and then dissipate.
The growth and dissipation envelopes are art-directed. Keep the terrain
and sun fixed here to judge the motion of the volume in isolation.

Use the multi-cell cluster in [NOAA JetStream, Types of Thunderstorms](https://www.noaa.gov/jetstream/tstrmtypes)
as the motion reference. The older towers drift right while a younger
one rises on the upwind left. The overlap lets the bank persist over the
same ground as the individual towers move through. This is accelerated
staging, not a claim that a thunderstorm completes its life in three minutes.
Bound the accumulated vertical shear of the noise coordinates while the
bulk translation continues. Otherwise the vertical texture gradient can
collapse and turn billows into streaks.
