# Riverside scaffold and exposure study

Creative proposal: an unfinished repair project against the masonry flank of an
old riverside warehouse. Steel scaffold bays and timber decks survive; temporary
sheet roofing catches rain. Party remains occupy sheltered corners and improvised
seating. This is a fictional composite, not a claim that a reference site is abandoned.

## Reference set

- [PERI scaffolding projects](https://www.peri.ltd.uk/projects/projects-overview/scaffolding-projects.html): facade access at Treadgold House, bridge repair at A52 Clifton Bridge and riverside works at Victoria Embankment. Use the photographic examples for bracing, decks and relationship to existing structures, not evidence of age or abandonment.
- [British and Foreign Wharves G Warehouse](https://historicengland.org.uk/listing/the-list/list-entry/1242391?section=official-list-entry): brick riverside warehouse, iron-framed openings, timber hatch jambs and iron hoists. Reference for the surviving building fabric.
- [US Forest Service: Weathering of wood](https://research.fs.usda.gov/treesearch/22122): environmental drivers and surface deterioration.
- [OSU: wood shingle and shake roofs](https://extension.oregonstate.edu/catalog/pnw-733-care-maintenance-wood-shingle-shake-roofs): photographs of graying, cupping, splits, fungal staining and decay. These are distinct processes with different exposure dependencies.

## First implemented study

Local source: `local-assets/productions/rain_cave/aging/study.py`.
Build: `.venv/bin/python local-assets/productions/rain_cave/aging/study.py`.
Output: `build/scenes/rain_cave/aging/index.html` and `responses.json`.

Thirty schematic swatches compare timber, bare steel and galvanized steel at
0, 6, 24, 120 and 240 months, each exposed and sheltered. Constructor injection
selects the material response. Context holds months, sunlight, wet/dry cycling,
shelter, coating integrity, current wetness and a stable seed. Response coefficients
are artistic hypotheses, not measured corrosion/aging rates. Steel curves still
need specific corrosion references. These SVG swatches are not finished PBR renders.

Stable seed keeps grain and patch locations fixed across ages. Tests check shelter
reduces exposure response and changing current wetness does not alter accumulated
aging. No automatic decay, collapsing geometry, missing boards or strength estimates.

## Next study gates

1. Compare real wood/metal reference crops to swatches; separate galvanized patina
   from exposed iron rust, and distinguish weathering from biological decay.
2. Implement shared surface masks and material output on one real plank, one tube,
   one connector and one roof sheet under fixed scene lighting.
3. Compare dry/wet and exposed/underside pairs at all five age settings. Add
   swelling/checking geometry only where it changes close-up silhouettes.
4. Build the parameterized assembly: levels/heights, bay count, width/depth,
   frame/deck materials, brace style, building-wall offset and explicit damage map.
5. Apply per-face shelter/orientation and joint moisture retention. Preserve scored
   prop transforms and named drainage anchors when changing age.
6. Fit the assembly against the warehouse wall and re-review the camera, runoff,
   party-remnant composition and spatial audio.

The building-wall arrangement and assembly parameterization are proposed, not yet
substituted into the live scene. Current scene remains the earlier shed greybox.

## Modeled component study

`aging/render_components.py` now renders explicit meshes for a chamfered timber
plank, hollow 48.3 mm outer-diameter tube and corrugated sheet. The local study
contains 45 images: five ages × three components × exposed/dry, sheltered/dry and
exposed/wet conditions. Geometry, camera and light remain fixed except for a
small authored plank-cupping response. Grain/rust masks remain in object space.
The steel tube uses bare-steel response; the sheet uses galvanized response.

Run `.venv/bin/python local-assets/productions/rain_cave/aging/render_components.py`.
Open `http://127.0.0.1:8772/aging/components/` while the scene server is running.
Outputs include mesh JSON and response records for inspection. Raster images use
2× supersampling and Lanczos reduction to reduce small-grain aliasing.

This is a bounded CPU inspection renderer with approximate highlights and contact
shading, not a production Metal render or physically calibrated PBR validation.
It does not yet include joint moisture, end-grain weathering, connectors, realistic
corrosion pitting or through-thickness sheet edges. The scaffold assembly and
building-wall composition remain the next layout implementation.

### Timber geometry revision

The plank study now evaluates actual geometry from accumulated exposure: increased
chamfer size, cupping, seeded bow/twist, and three bounded V-shaped surface checks
with tapered lengths. Each age/context exports its own mesh JSON. Checks are
surface grooves, not through fractures or detached pieces. Positions are stable
across ages; dimensions and deformation limits are artistic choices.

Verified: repeatable seed, finite/bounded vertices, sheltered planks deform less,
and instantaneous wetness does not reset accumulated damage. Dynamic swelling
and shrinkage during a rain/drying cycle are not yet simulated. Metal deformation
and structural damage remain separate future controls.

## Assembly integration checkpoint

The parameterized assembly is now in the scene, including feet, collars, bolts
and wall ties. Timber aging geometry carries through to decks. Preview shaders
provide wood grain, masonry courses, metal patina/rust and current wetness.
Per-face exposure, joint moisture retention, calibrated corrosion and detailed
runoff remain unfinished. See REVIEW_STATUS.md for current milestone evidence.
