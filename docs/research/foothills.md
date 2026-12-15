# Reed Bed landscape reference

## Upper Bidwell Park, Chico, California

Look across a fictional open bench toward the foothills around Big Chico
Creek. Frame the low saddle between two stepped ridges. Keep oak silhouettes
at the sides, clear of the zoom into the hollow. Use a worn stone just right
of centre to recognise the same ground across the three seasons.

- [City of Chico, park overview](https://chicoca.gov/Our-Community/Parks-Recreation-and-Experience-the-Outdoors/Bidwell-Park/About-Bidwell-Park/)
  gives the terrain context. [Bidwell Park Wildflowers](https://bidwellparkwildflowers.com/)
  provides local colour and shape references.
- [Friends of Bidwell Park, vascular plant inventory](https://friendsofbidwellpark.org/issues/vegetation/vascular-plant-species-in-bidwell-park/)
  lists 49 Anagallis arvensis (scarlet pimpernel), 272 Draba verna,
  683 Poa annua and 29 Aira caryophyllea in Upper North and Upper South.
  These are area records, not proof of co-flowering in one patch. Use
  silver hairgrass as the local reference. The [continuous study](meadow-grasses.md) now uses Aira caryophyllea. The older Aira praecox mesh remains
  a related stand-in pending review.
- [UC ANR, Annual Range Forage Production](https://ucanr.edu/sites/default/files/2018-10/293487.pdf)
  informs the seasonal sequence. Autumn rain triggers emergence, cooler
  winter slows growth, spring warmth brings a surge, then soil dries.
  Use several light cycles to span that gap. Open with three passing cells
  at the beginning of the rainy season.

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

### Backlit storm and supercell references

Use `python scripts/storm_study.py --sun --timelapse` for the 15-second
backlight test. Use `--sun` alone for stills, or `--sun --movie` for
the ten-second real-time comparison. The three supplied photographs from
[Scientific American](https://www.scientificamerican.com/article/see-ominous-supercell-storm-clouds-as-they-barrel-across-the-u-s1/)
guide the dark shelf, curved bands and light through rain. They are not
a record of weather at the Chico location.

Physical interpretation and implications for further animation

- [Purdue's moist lapse rate](https://web.ics.purdue.edu/~dchavas/teaching/interactive/moist-adiabatic.html)
  and [NWS storm ingredients](https://www.weather.gov/spotterguide/ingredients)
  explain why lifted saturated air can stay warmer than its surroundings.
  Condensation offsets some expansion cooling. Depth depends on the
  temperature and moisture profiles along the ascent. Treat the base as
  a changing saturation boundary through which air moves.
- [Airborne Doppler observations](https://journals.ametsoc.org/view/journals/atsc/63/5/jas3701.1.xml)
  resolve individual rising thermals. Animate successive billows rising
  through an enduring tower. Mix in dry ambient air at the margins and
  let small wisps evaporate as the core continues to grow.
- [UCLA's supercell notes](https://thalia.atmos.ucla.edu/research/weather/C227/Documents/Supercell_Structure.pdf)
  and [Utah's review](https://www.inscc.utah.edu/~krueger/5230/Supercell_review.pdf)
  describe shear, tilting and stretching of vorticity, and dynamic pressure
  forces. Persistent deep rotation defines the supercell. A sheared anvil
  alone cannot establish rotation. The [NWS advanced guide](https://www.weather.gov/media/oun/spottertraining/advancedspotterguide.pdf)
  distinguishes spiral markings on the tower from bands around it.
- [NWS storm structure](https://www.weather.gov/media/oun/spottertraining/basicspotterguide.pdf)
  describes the spreading anvil and overshooting domes. Depict the high
  outflow separately from the low edge over the rain. A setting sun
  backlights thin margins while the thick core remains in shadow.
  [Wisconsin cloud optics](https://wxguys.ssec.wisc.edu/2011/08/29/why-are-some-clouds-whiter-than-others/)
  explains scattering through the droplet column.

The test adds a tilted tower with rotating detail and a flattened outflow
to the earlier cluster. The anvil height is compressed to about 4 km for
composition. A projected rain layer follows the downwind cloud cover.
The same solar direction drives attenuation in the cloud, light through
haze, and shadows on a proxy ground plane. The landscape is still a plate.
No atmospheric sounding, prognostic wind field, droplet transport, or
multiple scattering is solved. A future physical study should evolve
heat, moisture and rising parcels before deriving visible cloud density.

### Reproducing a storm

The four initial StormCell presets are sunlight, shelf, striated and anvil.
From an installed checkout, render a preset at a physical second, then
copy the generated JSON to an editable file and replay it.

```sh
python scripts/storm_study.py --preset striated --at 30
cp build/productions/reed-bed/foothills/storm-volume/striated.json my-cloud.json
python scripts/storm_study.py --recipe my-cloud.json --at 30
python scripts/storm_study.py --recipe my-cloud.json --timelapse
```

Keep the seed and time fixed while matching a photograph. Start with
distance_km, center_km, base_km, depth_km, radius_km and tilt (horizontal
displacement per vertical kilometre). Set shelf_km for the lower lip,
anvil_km for the upper half-span and flare_km for its downwind offset.
Bands and band_spacing_km shape the twisting sidewall. Billows controls
secondary turrets. Texture controls roughness. Background scales the
surrounding cloud bank. Opacity scales the density of the whole volume.

Drift and rise use m/s. Rotation uses rad/s. The latter two animate detail
around the axis. Rain controls the curtain strength and rain_offset_km its
lateral displacement. Sun_x and sun_z are projected direction slopes along
the view, with positive X right and Z up. Sun_strength controls the direct
glare and rim light. Haze controls the scattered shafts. Reproduce a frame
with the same code version, recipe, time, resolution and sample settings.
Still images and movies use different sample counts. These are visual
controls, not measured winds or a reconstruction of a particular storm.

## Approaching cell and cloud base

The [WMO Cloud Atlas](https://cloudatlas.wmo.int/observation-of-clouds-from-aircraft-descriptions-cumulonimbus.html)
places the usual cumulonimbus base below 2 km. Rising air expands and cools
until it reaches saturation. Similar temperature and moisture across the
inflow give a roughly level base. Use the [Purdue parcel estimate](https://web.ics.purdue.edu/~dchavas/teaching/interactive/cloud-formation.html)
of 125 m above ground per degree Celsius of temperature minus dew point.

[Chico airport observations](https://mesonet.agron.iastate.edu/cgi-bin/request/asos.py?station=CIC&network=CA_ASOS&data=metar&year1=2024&month1=9&day1=16&year2=2024&month2=9&day2=17&tz=Etc%2FUTC&format=onlycomma&report_type=3)
on 16 September 2024 at 20:58 UTC give 22/09 and BKN046. That yields a
1.625 km estimate alongside a reported broken layer at 4,600 ft (1.40 km).
This single report sets a local scale without establishing a storm type.

Run `python scripts/storm_study.py --approach` for five-minute intervals
and append `--timelapse` for 15 seconds at 60×. The camera stays put.
At an assumed closing speed of 18 m/s the tower travels from 23 to 6.8 km
in 900 seconds. The nominal anvil starts at 10.225 km. The axis base row
measured from the top is `0.72 - base_km / (0.91125 * distance_km)`,
moving from 64% to 46%. The near lip appears higher. Ridge relief is
compressed to 42% for this composition. The ridge is assigned an
approximate depth for rain, shadows and mist.

### Particle paths and rain sources

For the isolated approach (background zero), 2,240 seeded particle slots
feed a density grid. Three winding inflow paths define the lower bands.
Other particles climb twisted updrafts of different heights, spread
downwind at the anvil or drift across the flanks. The paths have no
rendered surface. Each cycle selects its own birth and death positions,
with smooth opacity ramps at both ends. Some particles travel the full
path. Camera and shadow rays sample the same accumulated density.

The first 64 slots are low cloud patches that also shed rain. For each
height below the base, the renderer samples these same patches at the
earlier emission time assuming 8 m/s descent, with patch-specific crosswind
displacement. A streak can remain below a gap in the cloud. The calculation
uses storm-relative coordinates and assumes precipitation shares the
storm's forward motion. It does not solve individual droplet trajectories.

The grid has seven samples per km and 24 precipitation slices. It is sized
for the approach study. Extreme custom recipes can extend past the grid.
The background-enabled studies retain their original analytic clouds.

### Particle lighting comparison

Keep the seed, camera, weather time and particle density fixed. Compare
the approach at 0, 600 and 900 seconds against the first particle study
(commit 15b0d62). In the revised study, short rays probe the overhead
sky and the sunward flank at three distances each. Sheltered particles
receive less cool skylight. A forward scattering approximation uses the
angle between view and sun, with a softer term for indirect light.
Distance blends the cloud colour towards the sky. These are lighting
approximations in the preview renderer, without a full multiple scattering
solve. No extra moving noise is added to particle brightness.

### Developing updrafts and landscape light

Run `python scripts/storm_study.py --approach --timelapse` for this
combined study. Compare against commit 8418d71 for the earlier lighting.
The camera and closing speed stay fixed. Moving the sun to the upper left
and letting the storm drift left brings the bench from sunlight into
shadow. The farther ridge can brighten again as the storm passes over it.

Three groups of rising particles begin 215 weather seconds apart and
overlap in time. They rise on either flank and converge on the main
column as older particles fade. These are pulses within one cell.
The opening study below stages the overlapping cells.

Two nearby samples estimate sunlight scattered towards each visible puff.
The estimate attenuates each contribution through the intervening density.
This is a limited second bounce with two fixed directions. The existing
skylight and soft rim remain. For the ground, march from an estimated
point on the landscape towards the sun through the same particle field.
Blend warm direct light and cool shade by transmitted sunlight. Depth
comes from the screen row of the painted landscape, so the moving shadow
is a blocking test pending the 3D terrain.

### Rain occlusion and crepuscular rays

Use the landscape silhouette to clip individual atmospheric samples.
The ridge is staged at roughly 13 km and the ground recedes towards it
from the camera. A cell starting at 23 km rains behind the hills. As it
approaches 6.8 km the advancing curtain gradually veils the ridge.

Haze controls an envelope of suspended droplets moving with the cell,
a denser fringe 5 km ahead of the core and a low spray zone around the
rain track. Trace towards the sun from samples in those zones and reduce
their contribution through cloud and intervening mist. Compare with
haze set to zero to isolate the shafts. These authored zones approximate
droplet concentration without solving a humidity field.

### Stronger shafts in the approach

Compare with commit cdc1b43 at the same seed, sun, camera and cloud
motion. Inspect the left ridge at 390, 450 and 510 weather seconds
(6.5, 7.5 and 8.5 seconds on screen). A low aerosol layer peaks 6.8 km
ahead of the cell. Its density is an artistic proxy for suspended dust
ahead of rain. Shorter integration steps and stronger extinction through
clouds keep the light directional. The preview boosts positive local
contrast in the shaft pass before compositing. This can make narrow
beams appear spotlike at the painted terrain boundary.

Keep these distances and gains local to Reed Bed. For a future shared
renderer, separate the solar direction and radiance, spatial aerosol
density, absorption, scattering and angular response from the final
contrast grade. Compare dust, mist and clear air under identical light
before choosing reusable defaults.

### Proposed air volumes after production

Treat the world atmosphere as a participating medium. Bounded shapes
supply local changes in composition with feathered edges. A particle
field, animated path or static volume can supply concentration. A clear
region can replace a dusty region. Add independent constituent densities
where they coexist, counting the background air only once.

Separate the thermodynamic state from what interacts with light. An
artist can specify suspended water, ice or dust directly. A later weather
model could derive condensate from temperature, pressure and water content.
Keep the cloud particles as one source of droplet density.

At each sample integrate absorption and scattering along the view ray.
Evaluate each light through the same medium with its own direction,
distance, falloff and occlusion. Bound the light path at the emitter
for local lights. Weight incoming radiance by each constituent’s phase
function. A gap between occluders then produces a bright shaft in mist
without requiring a separate beam shape.

For acceptance, move a spotlight behind a slatted screen in a dusty room,
then repeat with low sun over the bench. Check zero density, doubling
optical depth, overlapping volumes, a light inside a volume and a moving
occluder. Keep the same medium when swapping light types. This is a
design proposal. The current study still uses the sun and a dedicated
shaft pass.

Sample temperature in kelvin, pressure in pascals, wind velocity and
water mixing ratios at each position and time. Derive relative humidity
and dew point from the local state. For a first equilibrium test, hold
pressure and total water fixed over the wet hollow. Cool through saturation
overnight, transfer excess vapour to droplets and reverse the transfer
as the air warms at dawn. Verify water conservation and keep dust unchanged.
Only the condensed fraction contributes to visible mist in this test.
See [NWS dew point](https://www.weather.gov/arx/why_dewpoint_vs_humidity).

### Three cells moving together

Use `python scripts/storm_study.py --cluster wide --timelapse` or
`--cluster tight --timelapse`. Omit the last flag for review stills.
Keep `--approach` as the single-cell control. Both clusters retain the
same central storm, exposure, air, sun and camera. Additional particle
streams share the density and precipitation grids, with separate ages,
sizes, lateral velocities and paths. All cells contribute to light
occlusion and terrain shadows.

The tight arrangement closes the left gap early. The wide arrangement
moves the left cell closer to camera, farther left and more slowly
towards the centre. Its size increases slightly. Look for light reaching
the left ridge between 7.5 and 8.5 seconds. This compares simultaneous
cells at full development.

### Clear sky to wet bench

Run `python scripts/storm_study.py --opening --timelapse` for 912 frames
at 24 fps. Omit the last flag for ten stills including the exact endpoint.
The 38-second study holds the camera fixed as the sun descends. Each second advances
40 seconds of weather. The central tower builds from low particles first.
Two flanks follow, with staggered onset and erosion. The last fragments
drift right and clear before the camera moves. Rain samples earlier
emission times so falling drops can outlive their sources.

The foreground accumulates local precipitation at ground height from the
same falling rain field as the visible curtains. A central band advances
over the bench. Terrain depth and the relief mask are approximations.
Shallow depressions reflect the current sky as the ground darkens. The
reflection is a screen-space preview. This pass does not simulate runoff
or include litter, night or the macro zoom. Preserve the final
wet mask and clear sky when blocking the next stage.

### Lightning in the opening

[NOAA NSSL](https://www.nssl.noaa.gov/education/svrwx101/lightning/types/)
describes roughly five to ten cloud flashes per ground flash, with
substantial storm variability. [Medici et al.](https://repository.library.noaa.gov/view/noaa/43950/noaa_43950_DS1.pdf)
report an intracloud fraction of 0.81 for coastal California. This is a
regional comparison only. Chico is inland. A [mapped intracloud flash](https://doi.org/10.1029/2021GL096846)
had multiple branches. A luminous patch can hide a complex channel.

The [STERAO-A study](https://doi.org/10.1029/2010JD014405) reports
10–30 flashes per minute during one storm's multicell and transition
stages. At 40× that would yield roughly 7–20 events per screen second.
Select 27 cloud illuminations and two exposed channels for this camera.
These are visible story beats, not a census of all discharges. Keep
frequent glows local, subdued and irregular, leaving gaps at either end.
At peak activity the 11-frame cloud envelopes nearly touch. An exposed
fork holds its shape for a weaker second pulse. These stretched pulses
are artistic timing. Sources are authored, with local scattering through
rendered density and a projected channel and spill over the terrain.

[Thunder](https://www.weather.gov/safety/lightning-science-thunder)
comes from the rapid expansion of air heated along the discharge.
Use the [cue frames](../reed-bed-lightning.csv) at 24 fps. Delay the
onset by the estimated path length divided by 343 m/s and the 40×
weather rate. Pan runs from −1 on the left to +1 on the right. Merge
most arrivals into a rolling texture with distinct accents for the two
ground flashes. Sound is a separate Submediant deliverable.

Run `python scripts/storm_study.py --opening --timelapse` for the silent
opening-lightning preview. It contains intermittent lightning flashes.

### Charged particle study

Run `python scripts/storm_study.py --charged --timelapse` for the
38-second opening with procedural internal lightning. The silent preview
contains flashes. Use the generated charged-cues.csv for this variant.
The earlier cue sheet remains paired with the authored opening. The
discharges.json report records cell, slot, life cycle, signed strengths
and world-space channel nodes for each internal event.

The native path sampler can emit charge records instead of density.
Only a seeded subset participates. Relative height sets the polarity,
with a weaker positive pocket near the base. Charge strength follows
the particle's lifetime and cell development. Each cell accumulates a
reserve limited by its weaker polarity. A deterministic prepass considers
visible pairs every two frames and ranks them by opposite charge product,
separation and camera depth. The selected pair enters a recovery period
and the cell loses most of its reserve. In charged mode, low negative particles
compete for ground strikes using a local induced positive surface response.
Threshold and recovery control the timing. The baseline keeps authored cues.
Minimum exposure spacing is an editorial constraint. The model uses dimensionless
weights, without solving an electric field or coupling adjacent cells.

Freeze endpoints at ignition. Progressively illuminate eight points
along the perturbed channel. At each cloud sample estimate attenuation
toward each active point, then weight scattered light by remaining
transmission toward the lens. Neutral cloud particles participate in
both paths. No foreground glow is composited for internal lightning.


### Solar motion and viewing rhythm

The opening assumes a west-facing view at 39.8 degrees north. The initial
art-directed sun direction fixes the seasonal angle. Rotate it once per
86,400 weather seconds. The storm advances 1,520 seconds, so its light
moves through 6.33 degrees of hour angle. Use the full direction for
future plant shadows. The storm shader projects only forward sunlight.

Run `python scripts/storm_study.py --cycle` for a silent 24-second loop
over the final wet bench. Hold storm geometry and accumulated water fixed
while advancing the sun. Diffuse twilight fades across a wider interval
than direct sun, with a blue night exposure floor. Noon uses a colour
correction on the painted landscape. This study excludes lightning.

Use the biological clock for solar motion. Keep roughly seven cycles
readable through the first leaf stages and two more through the wide pan.
Average daylight over the shutter during faster seasonal travel. Ease back
to individual cycles before flowering and real time for pollinators.

The cycle now writes `full-moon-cycle.mp4`. Assume full phase for this
single day and reverse the solar direction. Elevation weights the cool
night fill with a residual sky contribution. The clear-sky disc is about
twice apparent size for readability. Five shutter samples soften motion
before the ridge mask and wet-ground reflection. This approximation omits
orbital drift, lunar phases and directional moon shadows.

### Foreground rain contacts

Use `python scripts/storm_study.py --charged --timelapse` for
`rain-contacts.mp4` and `python scripts/storm_study.py --contacts` for
`rain-detail.mp4`, the lower 240 rows at 960 pixels wide from 24 to 34
seconds. The detail study resamples the terrain at higher resolution.

Plan sparse visible drops by sampling local arrival mass at the impact
frame. Trace short wind-slanted streaks backwards from those contacts.
Distant rain stays volumetric. The same relief and water mask that drive
reflections select soil ejecta or a water splash. Rings fade over 18 frames
and are masked to standing water. A dry patch can still receive a drop
as it begins to rain. Retained water alone never initiates an impact.

This wide-shot approximation uses projected distance and presentation
time for legibility during accelerated weather. It does not solve a fluid
surface or track individual drops from the cloud to the macro camera.

## Third bloom for the second landing

Use California poppy (*Eschscholzia californica*) in drifts above the
shorter species. The [Upper Bidwell Park inventory, page 37](https://chico.ca.us/documents/Community/Maps%20and%20Docs/Park%20Dept.%20Docs%20page/Bidwell%20Park%20Documents%20and%20Information/upperbidwellparkresourceinventory.pdf#page=37)
records it locally. [Oregon State](https://extension.oregonstate.edu/catalog/em-9491-eschscholzia-californica-california-poppy)
describes four petals, blue-green divided leaves, spring flowering and
bumblebee visits. Use bright daylight so the cups are open. The
[California Department of Fish and Wildlife](https://wildlife.ca.gov/Conservation/Plants/California-Poppy)
gives additional native range context.

Stage late March to early April provisionally. Compare
[California scarlet pimpernel observations](https://lloydwphoto.com/wildflowers/species/scarlet-pimpernel/california/)
and [spring draba phenology](https://weedid.cals.vt.edu/profile/641/).
These are regional or broader windows. No simultaneous census at the
fictional bench or measured poppy stiffness is implied. Keep the bee's
weight over the central stamens. The board uses a roughly 46 mm open cup
with 4.6 mm settled displacement, compared with about 49 mm on the first
visit. Check foot placement against the detailed anthers in the next pass.
