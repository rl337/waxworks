# Reed Bed lighting study

The comparison runs 18.75 seconds at 24 fps. A uses the current float renderer.
B changes only the strike spill or the solar exposure. Both sides use the
same finishing transform. The storm plays at quarter speed and the growth
footage plays at production speed. Frame numbers refer to the original take.

| Review time | Source frames inclusive | Subject |
| --- | --- | --- |
| 0–3.33 s | 390–409 | Ground strike near centre |
| 3.33–6.67 s | 558–577 | Ground strike on right |
| 6.67–13.54 s | 1780–1944 | Seedling through sunset, night and dawn |
| 13.54–18.75 s | 2036–2160 | Ridge crossing and sunrise |

## Storm

Use the charged discharge plan from storm_study, which places ground peaks
at 397 and 565. The uncharged fallback schedule has different timings.
The CPU sunset kernel retained peak linear Rec.709 luminance of 16.75 and
13.85 relative to scene white at 1. The HLG transform maps white to 0.25
before its shoulder. The cores are already deep into roll-off.

B adds local reflected light before decoding the painted weather key.
For normalised coordinates x and y and projected strike centre c, multiply
the incoming key by the flash envelope, a Gaussian weight
exp(-((x-c)/0.22)²-((y-0.78)/0.17)²) and RGB gains (0.40, 0.55, 0.80).
Add this contribution to the existing strike. The bottom 27% of the frame
has 18% and 10% higher median linear luminance at the two peaks.
The test also brightens the channel vicinity. For production, use the
existing receiver visibility and a wet-ground mask to limit the extra light.

## Solar cycle

The clock in bench_timing accelerates the first night and slows the ridge
crossing. The key direction stays above the horizon, even at night.
The sky retains 38% of its blue term and 32% of its horizon term before
tinting. Wet sediment has local warm fill. The moon is a dim opposing disc.
Colour changes carry much of the current day/night effect.

B multiplies linear RGB by 2 raised to the exposure in stops. With z the
vertical component of the production solar direction, exposure is
-2 + 2.35 × (0.5 + 0.5 × tanh(3.1 × (z + 0.065))).
There is no automatic gain. The table compares the brightest and darkest
frame medians in each moving shot using log2(max/min). Camera motion and
plant growth also affect these measurements.

| Shot | A stops | B stops | Largest B change per frame |
| --- | ---: | ---: | ---: |
| Seedling | 0.67 | 2.93 | 0.16 |
| Ridge | 0.85 | 3.11 | 0.17 |

B separates night from daylight but loses leaf separation. Try a narrow
cool moon key on leaf edges and a gentler exposure slope at the horizon.
Fade the exposure effect out with the existing integrated daylight blend
at 89.5–92 seconds. Keep the compressed 130-day passage stable. Recheck
the first night separately because the indirect key is held at 43–46 seconds.

## Scope

CPU study at 320 × 180 for weather with 432 volume samples and 288 × 162
for plants with 2× spatial sampling. One time sample per source frame.
The CUDA mist pass and production shutter integration are absent. Each
1280 × 432 comparison is enlarged for review. The SDR and 10-bit HLG
encodes passed independent stream and timestamp validation. Review on an
HDR display and repeat at production settings before choosing a grade.

## Night adaptation follow-up

The three-panel study repeats both growth excerpts at 24 fps. Panel A is
the darker solar exposure from the first study. Panel B adds a brighter
cool light from opposite the sun. Panel C combines a weaker moon with
delayed exposure recovery. Geometry, shutter timing and plant motion stay
fixed between treatments.

For the moon pass, render the same scene with the key facing opposite
the solar direction and elevation component bounded below by 0.12 before
normalisation. This pass includes ambient fill. Its additive contribution
is an artistic approximation. Multiply the pass by linear RGB weights
(0.53, 0.80, 1.22) and smoothstep(0, 0.56, -z). Add 25% of this result
in B and 7.5% in C. The moon disc itself is unchanged.

In C, wait 12 frames from sunset, then ease in 0.95 stops over 26 frames.
Use frames 1805 and 2064 as sunset anchors. Multiply the recovery in stops
by one minus the daylight fraction from the first study so sunlight takes
over smoothly. This works for random frame access and preserves motion blur.
The seedling median falls to about 0.027 at frame 1820 and recovers to
0.052 by frame 1845. Keep this experiment separate from the accelerated
seasonal passage.

## Production treatment

The growth renderer now shades the distant ridge with the terrain material,
directional light and shadow pass used on the near bank. The distance blend
towards a fixed blue-grey colour has been removed. The sky gradient remains
a separate background. The field and sky receive the same camera gain.

The shared directional light rotates towards the opposing moon as the sun
sets. At full strength, the cool RGB multipliers are 1.26, 1.41 and 1.65.
Exposure can recover up to 0.88 stops after the initial dip. To keep
random seeks deterministic, sample solar altitude 0.5, 1 and 1.5 seconds
back and use the darkest of those samples. Current daylight attenuates
recovery at sunrise. Shutter duration stays fixed. The integrated seasonal
passage and the separate poppy study retain their lighting.

The production comparison puts the earlier C study on the left and the
updated take on the right. The 290 frames cover the same two growth
excerpts at 24 fps. Frame median linear luminance rises from 0.031 to
0.053 between frames 1820 and 1845 and from 0.029 to 0.053 between
2079 and 2098. These figures include camera and subject motion.

## Distance haze

Keep the shared light and exposure curve. Add aerial perspective after
terrain shading, before the common tint and exposure. The first 4.5 metres
stay clear. Beyond that, progressively reduce colour contrast with distance.
In daylight, blend towards the original blue-grey at 86% of the previous
strength. As daylight falls, reduce the contribution of that colour by the
square of the daylight fraction. Under full moonlight, use a cool tint
derived from the shaded terrain's own luminance. Black terrain stays black.

The comparison uses the same cameras, solar clock and eye adaptation on both
sides. Clear air is on the left. The right side shows the new haze.
At frame 2098, mean linear luminance across the top 40 of 162 rows changed
from 0.05007 to 0.05032. The mean across the bottom 40 rows stayed 0.05313.

## Automatic exposure during lightning

The 20-second study compares fixed exposure on the left with the automatic
response on the right. Each strike plays once at 24 fps and again at quarter
speed. The shot clock and EV readout are shown above the picture. The CPU
weather pass uses the same sampling limits as the first storm study.
The study meters the 320 × 180 source before enlarging each panel.

| Peak frame | First two frames | Maximum SDR reduction | Maximum HLG reduction |
| --- | --- | --- | --- |
| 397 | unchanged | 1.08 stops | 0.85 stops |
| 565 | unchanged | 1.50 stops | 0.85 stops |

The mastering command meters after reframing. A separate 1080p SDR proof
using half-float EXRs enlarged from the first study reached 1.29 stops.
Resampling changes how many pixels cross the highlight percentile. Compare
edits with the same source tier, crop and profile. For this proof, starting
the export at frame 400 yielded the same ten EV values as frames 400–409 of
the longer export starting at 385. Check the response again with native
production frames before accepting the final grade.

## GB10 archive validation

The production watcher rendered 192 scene-linear RGB half EXRs across
three tiers. Checks covered file hashes, frame indices, dimensions, source
tags and finite samples. Peak values below use linear Rec.709 luminance
relative to scene white.

| Height | Production seconds | Result |
| --- | --- | --- |
| 480p | 0, 16, 23, 37, 38, 227 | Opening 14.55, ground strikes 13.10 and 10.53 |
| 1080p | 16 | Frame 397 peaked at 12.97 |
| 2160p | 0 | Opening 14.57, 24 frames decoded from a 10-bit HLG proof |

The two transition jobs independently produced identical float plate hashes.
Mean absolute linear RGB difference between frames 911 and 912 was 0.0000062.
Frames 5471 and 0 matched exactly. The 4K proof validates the video stream
and decoded timestamps. HDR display review is still outstanding.

The production shutter, sky and mist yield a different meter response from
the small CPU studies. On the isolated native one-second samples the first
strike triggered 0.08 stops at 480p and 0.05 at 1080p. The second triggered
0.34 stops at 480p. These are direct source measurements through the end of
each sampled second. Review the full response after reframing with the
complete storm sequence before changing the approved limits.
