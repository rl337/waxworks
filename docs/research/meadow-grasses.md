# Ground cover in Reed Bed

The continuous take uses the two grasses recorded in the [Chico site notes](foothills.md).
This study covers vegetative growth. Keep the shoots short for the flower and bee shots.
The mature panicles visible in many photographs are outside this study.

## Reference passes

1. Compare the silhouette against whole plants. Start side shoots together at a crown.
   Keep silver hairgrass narrow and more upright. Let annual bluegrass fan out.
2. Check the blade junction against the macro views. Alternate leaf ranks on each shoot.
   Open the nested sheath at the collar and put a small pale ligule inside the bend.
   Aira has a fine rolled blade. Poa has paired tracks, a shallow fold, occasional
   transverse wrinkles and a closing prow. Rotate the fold slightly along the blade.
3. Check colour at the base, middle and tip. Use the reddish bases seen in some Aira
   photos sparingly. Poa has greener sheaths and deeper green older leaves.
   Retain the upright younger leaves when older tips begin to dry.
4. Recheck the same stone through growth and wind. Roots must stay on soil and the
   cover should overhang the stone. Check the flower close-ups after density edits.

### Visual comparisons

- [Bochum, silver hairgrass base](https://botanik-bochum.de/web/sites/default/files/2021-04/Aira_caryophyllea_ja12.jpg)
- [Czech flora, field colour](https://files.ibot.cas.cz/cevs/images/taxa/large/Aira_caryophyllea13.jpg)
- [Annual bluegrass ligules](https://upload.wikimedia.org/wikipedia/commons/3/3b/Straatgras_tongetje_%28Poa_annua_ligula%29.jpg)
- [Blade ribs and junction](https://www.plantasyhongos.es/herbarium/p/Poa_annua_08.jpg)
- [Hawaii, whole plant](https://manoa.hawaii.edu/lifesciences/faculty/carr/ofp/images2/poa_anu_rlc_XIII__1985b.jpg)
- [Québec, spreading crown](https://www.iriisphytoprotection.qc.ca/sites/default/files/2023-05/Testing1_4404.jpg)

## Growth assumptions

Run `PYTHONPATH=src python scripts/bench_grasses.py` to compare both at the same
age from emergence. The 12-second study passes days 1, 12, 46 and 110 at frames
0, 96, 192 and 252, then holds age while wind continues. The scene still determines
emergence individually from moisture, fertility and seed variation.

The following are adjustable animation intervals in simulated days from GrassTiming
in scripts/bench_camera.c. They represent a working hypothesis for the shot.
No paired Chico growth trial was found. Fast seed production reported for Poa
motivated an earlier fill, but does not establish a leaf interval. Fertility
and individual variation modify the effective rate.

| Grass | Blade expansion | Between leaves | First side shoot before variation | Between shoots | Full vegetative size |
| --- | ---: | ---: | ---: | ---: | ---: |
| Silver hairgrass | 6 | 3.4 | 8.5 | 2.5 | 100 |
| Annual bluegrass | 4 | 2.3 | 5.65 | 1.65 | 63 |

The preview approximates transmission and directional sheen with vertex shading.
Nearby leaves use extra strips across the fold. The narrowest ribs disappear
at distance. Colours and dimensions are artistic fits to the low canopy.

## Botanical references

### Shoot development

- [Oregon State](https://forages.oregonstate.edu/regrowth/developmental-phases/vegetative-phase/leaf-formation) — Leaf expansion, collar rise and sheath development
- [South Dakota State](https://extension.sdstate.edu/sites/default/files/2021-05/S-0013-52.pdf#page=3) — Leaf parts and their junction
- [Colorado State](https://extension.colostate.edu/resource/grass-growth-and-response-to-grazing/) — Basal growth and tillers

### Silver hairgrass

- [Burke Herbarium](https://www.burkeherbarium.org/imagecollection/taxon.php?Taxon=Aira+caryophyllea) — Silver hairgrass gallery, open sheath, fine rolled blade
- [E-Flora BC](https://linnet.geog.ubc.ca/Atlas/Atlas.aspx?NoTransfer=1&sciname=Aira+caryophyllea) — Threadlike blades and blunt ligules
- [AusGrass](https://keys.lucidcentral.org/keys/v3/AusGrass/key/AusGrass/Media/Html/AIRA/AIRCAR.HTML) — Folded to rolled blade variation
- [Flora of New Zealand](https://www.nzflora.info/factsheet/Taxon/Aira-caryophyllea.html) — Ribs, margins and sheath texture
- [NZ Plant Conservation Network](https://www.nzpcn.org.nz/site/assets/files/0/16/896/aira-caryophyllea-subsp-caryophyllea.pdf#page=1) — Colour photos of reddish stems and green foliage
- [Pl@ntNet](https://identify.plantnet.org/the-plant-list/species/Aira%20caryophyllea%20L./data/galleries) — More views of habit and foliage
- [Burke Herbarium](https://www.burkeherbarium.org/imagecollection/taxon.php?Taxon=Aira+praecox) — Early hairgrass comparison only

### Annual bluegrass

- [UC IPM](https://ipm.ucanr.edu/PMG/C107/m107wpgrassweeds.html) — Seedling identification, crinkling and prow
- [Connecticut](https://ipm.cahnr.uconn.edu/identification-of-problem-weeds-in-school-landscapes/) — Light green leaves with transverse wrinkles
- [Virginia Tech](https://weedid.cals.vt.edu/profile/54/) — Folded buds and membranous ligule
- [Maryland](https://extension.umd.edu/resource/annual-bluegrass-identification-and-management) — Tuft and lawn context
- [UF/IFAS](https://resistpoa.org/wp-content/uploads/2019/04/Annual-Bluegrass-Biology-and-Management-in-Turf.pdf#page=1) — Paired lines near the midrib
- [UC IPM](https://ipm.ucanr.edu/home-and-landscape/annual-bluegrass/) — Fast reproductive cycle
- [Cornell](https://cals.cornell.edu/weed-science/annual-bluegrass-v3) — Tiller rooting and life history
- [Oregon State](https://horticulture.oregonstate.edu/beaverturf/annual-bluegrass-poa-annua-l) — Early flowering under favourable conditions

## Blade contact review

In macro views, side shoots twist their blades outwards. Each completed
blade contributes tapered centreline segments to a spatial hash. Subsequent
blades bend away from neighbouring segments and fold slightly under load.
The response fades in from 38 to 64 projected pixels per plant. The collar
stays anchored. Stone clearance still applies to the final blade edges.

Check the paired study at several wind positions, then inspect the dense
patch over the landmark stone. Distinguish actual surface crossings from
screen overlap. The solver is approximate and order dependent. Blade
segments do not model sheaths, flowers or roots, and crowded contacts can
still intersect. Check for flicker as new blades enter the close-up.
