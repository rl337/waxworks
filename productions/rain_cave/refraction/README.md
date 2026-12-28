# Internal refraction study

Open /refraction/ on the local scene preview. The classic 330 ml profile is reproduced from GlassStudy in metres, rotated upright. A continuous implicit shell has 2 mm body walls, a 4 mm base and open crown bore. Water occupies the cavity below an adjustable horizontal plane.

The WebGL tracer classifies air, glass and water across each intersection, uses Snell refraction, exact unpolarized dielectric Fresnel probabilities, total internal reflection, and Beer–Lambert attenuation over travelled segments within the current medium. Glass IOR is 1.52 and water 1.333. Independent rays accumulate linear radiance in alternating float targets, with display mapping after accumulation. 128 samples, 12 events and 220 conservative field steps per event bound work. Changing controls restarts accumulation.

Visual review: clear hollow/solid comparison changes checker distortion; 35% amber water surface visible with increased distortion below it. Root project checks pass. This is a qualitative implementation study, not a calibrated physical reference or production acceptance.

Limitations: heuristic conservative implicit marching tolerances; truncated paths contribute zero; no dispersion, meniscus, roughness or receiver caustics. Studio strips are procedural environment sources, and diffuse surroundings are fixed-radiance planes. Upright bottle only. Water input is height, not volume or musical tuning. GPU float-render-target support is required. Full scene and Metal are unchanged.

## Edge optics investigation

Added ideal/25 µm outer-wall waviness comparison (illustrative amplitude, not measured manufacturing data), 2 µm and 8 µm intersection tolerances, normal-directed interface offsets, bounding-box entry/escape, 640 maximum field steps and 48/12 interface-event budgets. Glass-distance, event-count and unresolved-path diagnostics separate absorption from solver failure. Diagnostics display un-tonemapped linear values; distance white is 20 mm and event-count white is 12 events. Magenta denotes exhausted marching; yellow denotes exhausted event budget (including numerical retries). Long paths and exhausted paths must not be confused with validated dark outlines. Waviness changes actual wall shape, normals and thickness; micro-scratch scattering is not implemented.

Visual checks: clear 55%-height bottle, fine mode: glass-distance view shows longer paths at lip and waterline; unresolved view still shows event-budget limits in those regions. Optical image and waviness control compile and render. No quantitative convergence acceptance yet. UI elapsed time is wall-clock accumulation latency with GPU completion at final sample, not isolated kernel timing.

### Production model recommendation

Keep nested media with wavelength-independent RGB absorption, exact dielectric Fresnel/Snell transitions and internal reflections. Use Metal acceleration structures over explicit closed glass-shell meshes and water boundary geometry; carry medium identity in the path state. Validate normal orientation, watertightness, boundary offsets and mesh-refinement convergence against this profile and analytical shell cases. Start with smooth dielectrics; add a matched rough-dielectric BSDF/BTDF for microfacets after smooth transport converges. Do not fake edges by changing opacity. Use progressive accumulation and a separate budget for caustic paths. Constructor-inject geometry intersection and material evaluation so WebGL reference and Metal share physical definitions.

Hardware observation: system_profiler reports Apple M5 Max, 40 GPU cores, Metal supported. MTLCreateSystemDefaultDevice returned nil in the current command execution context; native ray-tracing capability and performance have NOT been validated. Browser WebGL float-target rendering is operational.

References: https://developer.apple.com/documentation/metal/ray-tracing-with-acceleration-structures and https://www.pbr-book.org/4ed/Reflection_Models/Rough_Dielectric_BSDF .

## Green glass reference revision

Inspected manufacturer catalogue images: Ardagh 250 ml green Klassik 30001710 (saturated green, darker heel/rim, neutral specular streaks) and 700 ml olive/antique returnable 30001131 (much darker olive body). Catalogue imagery is a qualitative appearance reference; lighting, retouching and whether each asset is photographed or rendered are not independently verified. These are not spectral measurements.

- https://europe.ardaghproducts.com/products/700ml-green-glass-returnable-beer-bottle-30001131
- https://europe.ardaghproducts.com/collections/beer-bottles (250 ml Klassik 30001710)
- Image: https://europe.ardaghproducts.com/cdn/shop/files/30001710.jpg?height=600&v=1713969102

Deep-green absorption RGB is now (850, 180, 1100) per metre, replacing (95, 18, 65). For 4 mm total glass travel this gives transmission approximately (0.033, 0.487, 0.012), before interface reflection, versus (0.684, 0.931, 0.771). At 20 mm, green transmission drops to 0.027. This is an artist-selected RGB approximation informed by references, not a fit to measured bottle spectra. IOR stays 1.52. No opacity or reflection tint was added. The same preset is used in the whole-scene approximation, isolated optics, and CPU caustic study. Olive glass remains a separate future variation. Third-party reference images are not bundled as project assets.
