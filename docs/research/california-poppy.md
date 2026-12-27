# California poppy in the Chico meadow

## Pass one — identify the plant through the season

The [site notes](foothills.md) establish local occurrence. Select the annual
habit for this wet-season cohort. [USDA](https://plants.sc.egov.usda.gov/DocumentLibrary/plantguide/pdf/pg_esca2.pdf)
also records perennial plants, so the final dry landscape is one possible outcome.
The [developmental review](https://www.frontiersin.org/journals/plant-science/articles/10.3389/fpls.2023.1084358/full),
[UCLA description](https://smmflowers.org/bloom/ANF-descriptions/Eschscholzia_californica_UCLA_SantaMonicas.pdf)
and [CCH2 flora](https://www.cch2.org/portal/taxa/index.php?taxon=18097)
give the anatomical checks below.

| Phase | Identifying features and decisions |
| --- | --- |
| Emergence | Two deeply divided seed leaves precede a spreading blue-green rosette. Repeated forks leave open space between the lobes. |
| Extension | New stalks rise above the leaves. Side shoots carry their own terminal flowers so a plant can have buds, cups and fruit together. |
| First opening | A tapered hood of two fused sepals lifts off as one piece above a flared receptacle. It never returns when the petals close. |
| Flower | Four petals in two alternating pairs surround successive rings of stamens. Use paired elongated anther lobes and four stigma branches. Vary the width of the orange basal zone, rim colour, overlap and elevation independently. A later bloom can differ from the first on the same plant. |
| Visit | Gather pollen in daylight. Carry the bee and flower on the same moving frame until release. |
| After flowering | Petals drop separately. The ovary lengthens, dries and splits from the base into two valves, releasing numerous small dark seeds. |

Use wetting day zero on the same clock as the grasses, pimpernel and draba.
The study starts emergence around days 5–12, first flowers around days
115–144, three close lateral shoots followed by later buds on days 7 and 16 after the first, and release around
30 days after opening. These are staging choices for a spring overlap.
The close study compresses time unevenly and shows one closure and reopening.
The distant stand selects one shoot per site across twenty cohorts.

## Pass two — compare the rendered silhouette with photographs

- [Rosette](https://inaturalist-open-data.s3.amazonaws.com/photos/604243513/original.jpg)
  and [bud](https://inaturalist-open-data.s3.amazonaws.com/photos/18092850/large.jpg)
  guide lobe separation and the slender taper. [Cap release](https://farm9.staticflickr.com/8587/16651260897_04b7cbcbc7_c_d.jpg)
  motivates the brief overlap of hood and folded petals.
- [Cup profiles](https://www.consultaplantas.com/images/phocagallery/eschscholzia_californica/thumbs/phoca_thumb_l_eschscholzia_californica_3.jpg)
  and [visitor](https://static.inaturalist.org/photos/269446230/large.jpg)
  led to more upright sides, a softer yellow highlight and a contrasting throat.
  Compare both profile and overhead views of each seed. Avoid treating garden
  colour mixes as evidence of wild Chico frequencies.
- [Capsules](https://trueloveseeds.com/cdn/shop/files/PXL_20250527_000807774.PORTRAIT_1024x1024%402x.jpg?v=1771197450)
  and [seed detail](https://www.dainippon-tosho.co.jp/yagi/2021/210801/images/2.jpg)
  informed the second release pose. Keep one valve anchored to avoid a floating pod.
  Seed trajectories and hood fall are animated approximations.

## Fertility and distribution

[Growers](https://www.california.com/how-grow-california-poppies/) report
leafier plants with fewer flowers under heavy feeding. USDA records successful
colonisation of lean sites, competition from established grasses, poor tolerance
of sustained saturation and potential establishment benefits from nitrate.
Treat establishment, leaf growth and flowering separately. Favour open sunny
gaps with drainage and adequate winter moisture. Keep a possible high-fertility
flowering penalty modest. There is no calibrated local dose response here.
The stand thins uniform candidates with the fertility and retention fields. Recruitment peaks at fertility 0.15–0.23 and tails off by 0.43. The featured landing and emergence specimens retain their staged positions.

## Landing mechanics

For a round cantilever, I = πr⁴/4. The small-deflection transverse tip movement
is F⊥L³/(3EI) + ML²/(2EI). L is unsupported length from the last effective
support. Gravity contributes the transverse component through lean and a
moment through off-centre contact. A centred vertical load on an upright
stem gives no bending in this approximation. Integrating unit tangents preserves
length. Use the end slope to tilt the cup. A damped first mode approximates recoil.

Hold the worker at 0.26 g, effective floral mass at 0.53 g, lean at 0.35 rad,
offset at 6 mm, radius at 1.14 mm, modulus at 50 MPa and damping ratio at 0.41.
Lengths of 85, 136.3 and 170 mm produce about 1.3, 5.3 and 10.5 mm of settled
vertical drop. These are sensitivity tests. Local stiffness, taper, branch
compliance, foot contacts and the moving centre of mass still need calibration.

Run `PYTHONPATH=src python scripts/bench_poppies.py` for the forms and lifecycle.
Add `--load` for the same worker on three stems or `--proof` for stage stills.
Output stays under `build/productions/reed-bed/take/poppies/`.


## Emergence in the meadow

[Nature’s Notebook](https://mynpn.usanpn.org/npnapps/species/Eschscholzia/californica)
describes a freely branching plant. Use the observed three to four open cups
as a target for a vigorous individual. This is an artistic sample of overlap,
not a population count. Each stalk carries its own terminal flower. The
spread and number of forked leaves vary with the seeded vigour parameter.

Run `PYTHONPATH=src python scripts/bench_poppy_emergence.py` for the 15-second
meadow study. It follows the existing season clock with a different camera,
steady daylight and one detailed poppy at the usual pimpernel site. The
standard shot retains the pimpernel. The emergence starts at soil level,
without an underground seed view. Distant poppies still use single-shoot proxies.

## Leaf development and surface study

[Comparative morphology](https://pubmed.ncbi.nlm.nih.gov/21653387/) describes
repeated three-way divisions. [Time-course observations](https://pubmed.ncbi.nlm.nih.gov/24718490/)
show that lateral leaflet initiation proceeds towards the tip as the axis
grows differentially. This happens in developing tissue. The study exaggerates
the timing so the viewer can see the sequence during visible expansion.
The spacing function is an approximation.

Compare [young plants](https://www.dainippon-tosho.co.jp/yagi/2021/210801/2.html)
with [two leaf forms](https://inaturalist-open-data.s3.amazonaws.com/photos/604243513/original.jpg).
Keep the long bare petiole and blunt tips. Early leaves have broader lobes
and fewer divisions. Later leaves form finer secondary fans. Within each
leaf, the axis extends, the pinnae spread, and the blade relaxes from an
upright folded posture. Render smooth corner normals from surface tangents.
Overlapping surfaces at forks approximate continuous tissue.

Run `PYTHONPATH=src python scripts/bench_poppy_leaves.py` for the matched
comparison in `leaves.mp4`. Both leaves occupy the same nominal length for
inspection. The meadow study in `poppy-growth.mp4` retains their actual
relative size and staggered onset.
