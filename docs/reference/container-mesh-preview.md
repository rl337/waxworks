# Container mesh preview

Build a portable HTML inspector and six OBJ meshes without Blender:

```sh
waxworks assets preview-containers --output build/container_study
open build/container_study/index.html
```

The HTML embeds all meshes, procedural shaders and viewer code. It needs no
server, CDN, Blender process, or network connection. Material mode uses WebGL;
when unavailable, the original Canvas geometry renderer remains usable. Drag to orbit, scroll to zoom, select a
single shape, switch front/top views, or enable wireframe and section views.
Materials include brushed aluminium/tinplate, tinted glass, steel, glazed ceramic
and rubber. Texture toggles procedural grain. Roughness multiplies each
material's authored roughness, and Light direction rotates the key light.
Materials toggles the plain geometry view; Wireframe uses that geometry view.
Glass uses solid tinted shading with Fresnel highlights, without transparency,
refraction or optical transmission. These are lightweight preview shaders, not
a physically calibrated renderer. UI controls are temporary preview settings;
OBJ exports geometry only and the bundled look document retains its defaults.
The section is an uncapped visual cut, not a manufactured cutaway export.

## Shapes and reference provenance

References were inspected on 2026-12-11. These are representative variants;
capacity alone does not uniquely determine bottle dimensions. The profiles are
hand-authored approximations, not automatically reconstructed or certified CAD.

| Asset suffix | Diameter × height | Reference and observed features |
|---|---|---|
| `can_slim_250` | 53 × 134 mm | [Orora brochure, page 6](https://www.ororabeverage.com/sites/default/files/2024-09/Orora_Beverage_Cans_Brochure_Sep_2024.pdf): narrow body, necked end, rolled seams |
| `can_standard_330` | 66 × 115 mm | Same brochure: broader, shorter classic can |
| `bottle_longneck_330` | 60.3 × 226.5 mm | [O-I 33cl drawing](https://sbi4beer.com/wp-content/uploads/2020/12/Longneck-33cl-190g-LW-0340643-TS.pdf): long neck, crown finish, rounded shoulder |
| `bottle_swing_500` | 69.7 × 265 mm | [Croxsons Maurer](https://www.croxsons.com/our-products/500ml-maurer-swing-top/): curved shoulder and swing-top neck; wire and open stopper are approximate additions |
| `bottle_bordeaux_750` | 76.3 × 297 mm | [Croxsons Traditional Bordeaux](https://www.croxsons.com/our-products/750ml-traditional-bordeaux/): straight body, high shoulder, BVS closure variant |
| `tin_open_73_110` | 73 × 110 mm | [Envases Round 3Pc](https://www.envases.mx/en/products/food/o73-3pc-round-2/): tinplate, reinforcing beads and rolled rim. The product page's photo is a different size; only its construction style is used. The requested size is listed in the page's size table. |

Source photography is linked, not bundled or redistributed. The new meshes are
unbranded. Lip dimensions, corrugation count, heel shape, wall thickness, bottom
thickness, can tabs/apertures, swing hardware and ceramic stopper are estimates.
Bottle punts, precise thread helices, embossing and manufacturing tolerances are
not reproduced. No internal capacity, mass or acoustic response is calibrated.
The can lid is a surface mesh with a real aperture; wire ends are uncapped.
The main vessel shell is a closed material volume around an open cavity.

## Shape versus quantity

Each shape is a normal parameterized `AssetDefinition` available through
`WaxworksConfig.get_asset_catalog`, with `diameter_m`, `height_m`, and `wall_m`.
The default `waxworks.container_study` scene contains one placement per type.
Changing quantities in the inspector creates additional independent placements.
The selected subset controls both arrangement exports. Counts can be zero;
an entirely empty arrangement exports an empty list, which the scene compiler
rejects until at least one placement is added.

**Export placements** writes a `SceneComposition` input document; compile it:

```sh
waxworks assets instantiate --scene container_placements.json
```

**Export OBJ** exports the visible arrangement's full geometry, regardless of
wireframe/section display. Coordinates are metres, right-handed, Z up. OBJ does
not declare units internally; select metres when importing. The six individual
OBJ files and `container_meshes.json` are also written alongside the HTML.
The mesh JSON carries names, material roles, vertices and triangle indices.
Individual OBJ material names have no MTL file; use the look document for colors.

The game manifest remains a construct plan with `export.bytes = null` and a
cylindrical proxy body. Detailed lathed meshes are a separate preview artifact,
not a silent extension to the game-manifest primitive vocabulary. Collision is
the existing body bounding box; swing-top accessories can extend outside it.

## Implementation and checks

- `waxworks.assets.container_catalog`: typed profiles, dimensions and source links.
- `waxworks.assets.container_look`: documented Shader/Camera/World objects.
- `waxworks.mesh_preview.container_mesh`: hollow lathe, wire sweep, OBJ export.
- `waxworks.mesh_preview.container_preview`: offline artifact builder.
- `container_viewer.html`: controls, Canvas grid, labels and geometry fallback.
- `material_renderer.js`: offline WebGL shaders with smooth vertex normals,
  depth testing, procedural grain, roughness and metallic/dielectric highlights.
  Material defaults come from the bound look document; textures use object-local
  metre coordinates and stay attached while orbiting. No image assets required.

Run `./run_checks.sh`. Geometry checks cover all six shells at two resolutions,
closed manifold edges, positive signed material volume, nondegenerate triangles,
outer dimensions, open mouths, invalid resolution and scaled construction.
