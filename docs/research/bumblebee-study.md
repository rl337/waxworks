# Bumblebees on a low flower · LIVE-05

Start with the 16 mm buff-tailed worker for the close shot. The white end of its abdomen reads against dark soil even with the wings folded. Use the approach in profile so the audience can see the gap beneath the flower close. Hold plant development still during the visit and run the contact in presentation seconds. A small visitor can leave that gap open on the same stalk.

## Field marks and example bodies

The six worker portraits share a camera scale. Lengths here are art direction for individual examples. The links lead to the Bumblebee Conservation Trust species accounts and reference photographs. These British colour forms are a visual vocabulary for the scene. They do not establish a local species list or prove visits to either hero plant.

| Recipe | Example | What to look for in the photographs |
| --- | --- | --- |
| [Buff-tailed](https://www.bumblebeeconservation.org/learn-about-bumblebees/species-guide/buff-tailed-bumblebee/) · *Bombus terrestris* | 16 mm worker, 21 mm queen | Gold collar and abdominal band. Compare a worker’s white tail and the queen’s warmer buff pile. |
| [Tree](https://www.bumblebeeconservation.org/learn-about-bumblebees/species-guide/tree-bumblebee/) · *B. hypnorum* | 14 mm | Ginger mantle darkening at the sides, black abdomen and a sharply contrasting white tip. |
| [Red-tailed](https://www.bumblebeeconservation.org/learn-about-bumblebees/species-guide/red-tailed-bumblebee/) · *B. lapidarius* | 15 mm | A mostly black female with a bright red end. Check the outline against light ground. |
| [Garden](https://www.bumblebeeconservation.org/learn-about-bumblebees/species-guide/garden-bumblebee/) · *B. hortorum* | 17 mm | Longer face, yellow at both ends of the thorax and the front of the abdomen, white tail. |
| [Common carder](https://www.bumblebeeconservation.org/learn-about-bumblebees/species-guide/common-carder-bee/) · *B. pascuorum* | 14 mm | Tousled ginger, pale flanks, variable dark hairs through the abdomen, no crisp tail boundary. |
| [Early](https://www.bumblebeeconservation.org/learn-about-bumblebees/species-guide/early-bumblebee/) · *B. pratorum* | 12 mm | Small body, variable yellow bands, small orange-red tip. |

Compare the [Big Eight plate](https://www.bumblebeeconservation.org/wp-content/uploads/2024/05/common-bumblebees-identification-guide.pdf) with [useful identification angles](https://www.bumblebeeconservation.org/using-photos-for-id/) and the [Animal Photos buff-tailed series](https://www.animal.photos/insect3/bom-ter2.htm). Review the face, hind tibia, collar and tail separately. A folded wing can hide the second band. Exact colour boundaries, proportions and hair lengths are interpretations. The model covers female social bees. Males and cuckoo bumblebees would need different anatomy.

## Anatomy at macro scale

Two supplied close-ups guide the most recent pass. The [Interstate Pest side view](https://www.interstatepest.com/pest-library/hymenoptera/bees/bumble-bees/) shows a rearward sweep across the back, a shorter irregular underside and long hairs following the thicker femora. The [Forest Preserve District of Will County face view](https://www.reconnectwithnature.org/headlines/news/the-plight-of-the-bumble-bee) shows the eyes flanking a hairy brow, antennae rising from near the centre and the cheeks converging on the mandibles. Use these as visual guides only. Both images remain outside the pack.

The groom uses a local direction field on each body surface. Each ribbon narrows to 36% of its base width at the intermediate section and ends at a single vertex. The tibial hairs shorten towards the feet. Compare the front and profile renders with the rotating worker for coverage around the eyes and legs.


- [Antennal micrographs](https://bumblebee.org/bodyAntenna.htm) inform the long scape, short pedicel and ten flagellomeres per female antenna. Move both elbows while keeping the bases on the head.
- [Compound eyes and simple eyes](https://bumblebee.org/bodyEyehtm.htm) distinguish the large paired lateral eyes from the three small ocelli on the crown. The Metal preview staggers tiny lens highlights in surface coordinates on the compound eyes. The static GLBs retain smooth reflective eye geometry. Check the mandibles and extendible proboscis in profile.
- [Wing anatomy](https://bumblebee.org/bodyWing.htm) shows a smaller hindwing coupled to each forewing. Each pair sweeps together. Four translucent membranes and simplified veins stand in for the full vein network and microscopic hooks.
- [Xerces identification guide](https://xerces.org/sites/default/files/publications/21-041_01_web-print.pdf#page=10) shows the pollen basket on a female hind tibia. Keep the load against the broad outer surface. Its size can change independently of the visitor mass.
- [Pretarsal anatomy](https://documentserver.uhasselt.be/bitstream/1942/26391/1/Asperges.pdf#page=7) is a **honeybee proxy** for the paired claws. The model has six jointed legs with five tarsal units each. Claw attachment is posed, without a simulated adhesive pad.
- [Bee hair measurements](https://pubmed.ncbi.nlm.nih.gov/32211170/) motivate separate hair length and density controls. Seeded, area-weighted samples fix strand roots to body triangles. Tapered ribbons, local lean, colour variation and shorter leg bristles break up the silhouette. These are geometric strands without microscopic branching or contact compression.

### Side profile and coat

Compare the [SciStarter flight pose](https://scistarter.org/ask-a-bumblebee) for the continuous curve from shoulder to tail, the [Will County flower visit](https://www.reconnectwithnature.org/headlines/news/the-plight-of-the-bumble-bee) for the raised thorax over the wing hinge, and the [Cirrus Image brown-belted bee](https://www.cirrusimage.com/brown-belted-bumble-bee/) for the belly, flank tufts and trailing leg fringe. These are visual references across species. Keep the colour pattern of the selected worker.

Each shell uses two joined cubic Bézier curves for the dorsal contour, belly and half-width. Angling the last abdominal cross sections brings the belly under the arch and narrows the tip. The proof renders bare.png and profile.png with matching framing. Check the shoulder and tail in both. The general catalogue blockout still uses bounding ellipsoids.

At 16 mm body length, the main body ribbons span 11.6–24 micrometres at the base. This is an artistic choice for visibility. Neighbouring hairs share some length variation, with longer guards above a shorter layer. Keep the pile multiplier at 1 for comparisons across seeds.

## Make another bee

Use a Waxworks development environment with NumPy installed for detailed geometry. The ordinary catalogue definition provides a blockout. Use the dedicated export for the coat and articulated parts.

```sh
PYTHONPATH=src .venv/bin/python -m waxworks.cli assets export-bee \
  --output build/bee.glb --param species=lapidarius --param length_m=0.017 \
  --param seed=23 --param pollen=0.5 --param pollen_scale=0.65 --param pile=1.15
```

| Input | Range and meaning |
| --- | --- |
| species | terrestris, hypnorum, lapidarius, hortorum, pascuorum or pratorum |
| caste | worker or queen. Set size separately. The caste-specific colour change is the terrestris tail. |
| length_m | 0.009–0.026 m excluding hair and appendages |
| girth, face, wing_scale | Relative breadth 0.83–1.17, face elongation 0.9–1.16, wing scale 0.8–1.2 |
| pile, density | Length multiplier 0.35–1.5, strand count multiplier 0–2. Zero density exposes the body. |
| pollen | Basket fill from 0 to 1. At zero both loads are absent. |
| pollen_scale | Multiplier from 0 to 1.5 on all three load dimensions at fixed fill. Default 1. Set 0 for bare baskets. The pollen plate shows 0, 0.55 and 1.15 at 0.68 fill. |
| seed | Integer from 0 to 2147483647. Keep seed fixed across poses. |

For a new pose, rebuild from the same parameters. In the example pack each entry in `bees.json` contains the arguments for one GLB, including its initial pose. The GLBs contain named mesh nodes, vertex colours, materials and recipe metadata. Each is a static Y-up snapshot. Animate the Python model in metres, Z up, head towards positive X.

```python
from pathlib import Path
from waxworks.actions.assets import AssetActions
from waxworks.di import WaxworksConfig, build_injector
from waxworks.environment.bumblebee import BeePose

assets = build_injector(WaxworksConfig()).inject(AssetActions)
params = dict(species="hortorum", length_m=0.017, seed=27, pollen=0.3)
bee = assets.bumblebee(**params)
pose = BeePose(spread=0.73, stroke=0.4, gather=0.2, probe=0.9)
parts = list(bee.mesh(pose))
assets.export_bee(Path("build/garden.glb"), params, pose=pose)
```

Spread, leg gathering and proboscis extension run from 0 to 1. Stroke is ±1.3 radians and antenna sweep is −1 to 1. To grip a moving surface, supply six local XYZ tarsal targets in `feet`, fore to hind on the negative Y side then fore to hind on the positive side. Check reach and intersections visually.

## Braking, grip and pollen collection

Use the [supplied flight reference](https://biologydictionary.net/bumblebee/) for the diagonal approach. In `BeePose`, `curl` rotates the abdomen at its base (−0.38 to 0.95 radians) and `nod` rotates the head at the neck (−0.35 to 0.85 radians). Both default to zero for standing. The head carries the eyes, antennae, mouthparts and brow. The abdominal coat rotates with its host. These are separate rigid joints.

Keep the abdomen extended during fast transit. As the bee brakes, lower the tail and deploy the legs. Grip the near petals at 1.25 s, then lean forward. The hind claws land more than 4 mm from the flower centre. The forelegs reach different anthers in succession while the middle and hind feet stay planted. Retract the forelegs, lift at 3.72 s and extend into faster flight. The prescribed pose eases the curl when clearance is low. This timing is animation direction inferred from photographs.

[Jiménez-López and colleagues](https://pmc.ncbi.nlm.nih.gov/articles/PMC7725749/) describe pollen as the only reward of scarlet pimpernel and report small solitary bees visiting Mediterranean populations. The [Bumblebee Conservation Trust](https://www.bumblebeeconservation.org/wp-content/uploads/2024/04/Insect-pollination_combined.pdf) explains the role of pollen in feeding larvae. Our larger visitor is an artistic choice. Keep the proboscis mostly folded. The current movement targets the anthers without simulating grain pickup or nectar intake.

## Can the flower touch the soil?

The [radio-tracking study](https://pmc.ncbi.nlm.nih.gov/articles/PMC3095635/) estimated live masses around 200–300 mg for its *B. terrestris* workers. We use 260 mg as a heavy case and 105 mg as a lighter comparison. The length and mass pairs are independent scenario inputs. The [flight study](https://pmc.ncbi.nlm.nih.gov/articles/PMC10072941/) discusses a 160–180 Hz free-flight range. We use 169 Hz with up to eight shutter samples. The [moving-flower experiment](https://pubmed.ncbi.nlm.nih.gov/40019036/) and [video](https://movie.biologists.com/video/10.1242/jeb.249380/video-2) are useful for approach and grip timing on artificial flowers. They supply no stiffness calibration for scarlet pimpernel.

The open scarlet pimpernel mesh rides a 14 mm constant-length bending arc. A damped spring integrates vertical deflection at 480 Hz. The assumed stiffness is 0.19 N/m, damping ratio 0.38 and effective flower mass 24 mg. The bee gradually transfers weight through its feet starting at 1.25 s and unloads before lift at 3.72 s. At full load the free equilibrium drop is weight divided by stiffness, about 5.4 or 13.4 mm. The lowest bloom vertex limits travel against a level patch of soil. The same stop applies to both visitors.

| Worker | Peak dip | Frames touching soil at 24 fps | Minimum bee clearance |
| --- | ---: | ---: | ---: |
| 12 mm, 105 mg | 5.65 mm | 0 of 132 | 4.42 mm |
| 16 mm, 260 mg | 9.39 mm | 52 of 132 | 2.00 mm |

These values describe the rendered trial. A lower flower, a stiffer stalk or an off-centre grip would change the result. The stop tests the bloom against a plane, without resolving individual clods, petal flexure or the bee’s whole body against the terrain. Before using this in the continuous take, check contact with the actual patch, pollen transfer, grip slip and hair compression. Spring draba needs its own branching support test.

## Repeat the Metal studies

With the project's Metal watcher running, submit the following from the checkout. The proof produces the portraits, turntable, recipes and seven models. Replace `proof` with `contact` for selected comparison frames or `landing` for the complete clip and measurement log.

```sh
PYTHONPATH=src .venv/bin/python productions/rain_cave/operations/watcher.py \
  --submit bumblebee-study --timeout-seconds 600 -- --mode proof
```

Original models by Richard Lee / [Waxworks](https://github.com/rl337/waxworks), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). See LICENSE-ASSETS.md. Software and documentation use the MIT licence. Reference photographs remain with their respective owners and are excluded from the pack.

### Tall stem and inverted pollen visit

Use the bumblebee-study watcher with `--mode arch-frames` for selected poses or
`--mode arch` for the nine-second wide and tracking views. The original low
flower remains the ground-contact comparison.

The 16 mm worker circles behind the pimpernel from the left and grips the
right rim at 3.25 s. The worker brakes, banks through the far turn and
overshoots the rim before correcting in depth and height. These flight
corrections are prescribed around the thorax. The first 20 mm of the
81 mm support takes 6.5% of the bend and the upper stem takes the rest.
The growth study supplies the leaves, four lateral shoots, apex and other
three flower heads at reproductive time 5 s. This taller variant resizes
the leaves and laterals by 1.36 and spaces the nodes along the support.
Each node rotates its organs with a small delayed response (80–120 ms).
The last tangent carries
the flower and all six grip sites. At 6.85 s the bee releases and rolls
upright independently of the returning stem.

These are animation choices. The 260 mg load, 62 mm/s arrival, 15.3 mm
effective lever, 0.069 N/m stiffness, 9.2 rad/s natural frequency and 0.64
damping ratio tune one angular mode. A landing impulse precedes the shared
weight transfer. This study models neither soil contact for the tall stem
nor the insect's reasons for choosing a side.

### Shared landing sequence

Both camera studies use the same local pose sequence. The worker rises
to inspect the bloom, pitches its head down, then reaches for the rim.
After contact it grips for 45 ms before wing thrust eases to zero by
230 ms. The same transfer curve drives the applied weight on approach.
The low support gets a small leg flex on contact. A large expected swing
also triggers an anticipatory crouch. A 16 mm worker pulls its thorax
from 8.12 mm above the petal plane at full reach to 4.13 mm in the
crouch while rotating its six femora. The
tibiae still adapt in length to reach the ankles. The feet stay planted
through the swing, then the worker raises its body before leaning in
and sweeping the anthers. The pimpernel visit targets pollen.

The worker sustains its brace in response to the angular speed of the support.
A smooth response from 0.65 to 5.5 rad/s engages over a 35 ms time constant
and relaxes over 245 ms. The bee draws its thorax nearer the rim, folds
the abdomen to 1.22 rad, tucks the head and quiets the antennae. The slower
release carries the tuck through the reversal. As the stem settles the
abdomen eases to about 0.5 rad and the forefeet sweep the anthers.
These are pose controls for the study. The frame log records the response
and abdominal curl alongside the bloom angle.


For a large expected swing, exaggerate the pose contrast. Extend the
abdomen and reach tall at contact, compress over 100 ms and hold the
silhouette through peak speed. Open slightly past the working height
before leaning in. The spring still drives the flower. Only the pose
response is exaggerated. The log separates the physical brace signal
from the displayed leg flexion and thorax height.

## Encounters in the poppy patch

The camera follows one worker through two visits before catching up to her in
a busy patch. Keep other workers occupied on their own routes. Choose one
clear encounter for the foreground and leave room to see both approaches.

### Evidence and limits

[California garden observations](https://escholarship.org/content/qt0bn0g8gs/qt0bn0g8gs.pdf#page=7)
record morning Bombus visits to California poppy for pollen.
[OSU Extension](https://extension.oregonstate.edu/catalog/em-9363-native-plant-picks-bees)
describes the nectarless flowers. Stage the workers reaching among anthers.
The following interaction studies concern other flowers or experimental
feeders. Their movement vocabulary is useful here. The rates and exact
durations on a wild Chico poppy remain unknown.

[Field choices](https://pmc.ncbi.nlm.nih.gov/articles/PMC2279218/) differed
with familiarity. Nectar foragers tended to avoid occupied inflorescences of
familiar types and approach occupied ones of unfamiliar types. That choice
happens before contact. It does not establish why a particular bee landed.

[Paired Bombus terrestris in an outdoor flight cage](https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0150844)
could both reach the sugar solution. Of 126 recorded encounters at the same
station, eight included simultaneous feeding, 84 ended with one worker
displaced and 34 with both leaving without feeding. The denominator is
encounters, not all visits. The study's resident had prior experience in the
arena. Landing first on a particular flower does not guarantee victory.

### Movement references

| Behaviour | Reference | Staging choice |
| --- | --- | --- |
| Divert | Field choices above | A worker slows near an occupied rim, banks sideways and settles on the adjacent cup. No extra stem load. |
| Follow | [S2, two seconds apart](https://doi.org/10.1371/journal.pone.0150844.s003) | A second bee arrives just after the first leaves. Briefly inspect the centre and move on. No pursuit required. |
| Join and share | [S1, roughly nine seconds together](https://doi.org/10.1371/journal.pone.0150844.s002) | Use a broad cup. Land on opposite sides, angle heads inward and work different anthers. Offset the leg movements. |
| Push and displace | [S3, arriving bee pushes from behind](https://doi.org/10.1371/journal.pone.0150844.s004) | Approach obliquely, plant feet, press against the other bee's back. The displaced worker releases and catches herself in flight. The remaining bee checks the centre. |
| Both leave | Encounter counts above | After a little jostling both lift away on diverging headings. Hold the suddenly empty flower through its first rebound. |

### Blocking checks

Keep the hero identifiable by her markings and pollen load. Use independent
flight paths and stagger wing starts. Transfer each worker's weight as her
wings quiet. Sum forces and signed moments at the two contact points. Opposite
landings can partly cancel the turning moment while increasing total weight.
Keep the feet attached to the moving cup until release. After one departure
the stem settles under the remaining bee. After both it rebounds freely.
The extended board applies signed offsets and superposes damped loads on
each stem. The offsets approximate the two centres of pressure. Foot
placement and the push are choreographed, so check rim penetration and
slipping before using these poses for close production shots.

Run `PYTHONPATH=src python scripts/bench_bee_patch.py --step 2` for a
70-second board at 12 fps under `build/productions/reed-bed/take/bee-patch/`.
Omit the step for 24 fps. Local 0 corresponds to 2:08 in the film.
The two visits occupy the first 21 seconds. The camera starts catching up
at 23.2 seconds. Review the diversion at 31–33, the second landing at 42,
the shove at 44–45 and the two releases at 53.6 and 53.73. The camera
returns to the pimpernel by 68. The return uses the first flower rig at
rest. The orange-tinted visitors and distant silhouettes are staging aids.
