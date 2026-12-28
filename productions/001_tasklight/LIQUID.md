# Liquid contents study

`LabelledBottle.liquid` accepts `LiquidFill` or `None`. The fill owns a typed
`LiquidMaterial`; an empty height fraction also emits no liquid mesh.

- `height_fraction`: 0–1 of usable cavity height, not volume fraction.
- `transmittance_rgb`: linear RGB transmission through 10 mm, values (0,1].
  Optical absorption is `-log(transmittance) / 0.01` in inverse metres.
- `ior`: refractive index, 1–2.5.
- `viscosity_pa_s`: dynamic viscosity, 0.000001–100 Pa·s. Stored for future
  transient settling; deliberately does not change this static surface.
- `surface_tension_n_m`: 0–0.2 N/m.
- `density_kg_m3`: 100–20000 kg/m³.
- `contact_angle_deg`: 15–165 degrees, measured through liquid against glass.

The default study is 65% filled with a lightly cyan absorbing liquid, IOR 1.333,
viscosity 0.001 Pa·s, tension 0.072 N/m, density 1000 kg/m³ and angle 35°.
These are illustrative parameters, not a measured fluid specification.

The axisymmetric meniscus uses an exponential wall-rise approximation with a
capillary length sqrt(tension / (density * gravity)). Its amplitude is bounded
and limited by cavity floor/mouth; it is not a Young–Laplace equilibrium solver.
In tapered necks the wall contact is approximate. Fill height is not adjusted to
conserve volume as the meniscus changes. There is no slosh, tilt, spilling,
viscous-flow simulation, dispersion, or participating-medium scattering.

The temporary WebGL study classifies air/glass/liquid at crossings and uses the
actual pair of refractive indices, Fresnel reflectance, total internal reflection
and distance absorption for camera and photon paths, bounded to 12 interfaces.
Preview controls affect that live study; static assembly/GLB export uses the
Python defaults. Assembly rendering remains an inspection approximation. Native
Metal optical integration is still pending.

Physics reference for separating equilibrium contact angle from flow viscosity:
https://doc.comsol.com/6.3/doc/com.comsol.help.models.mfl.capillary_filling_pf/capillary_filling_pf.html

Verification: scene parameter tests cover empty/full states, absorption, signed
meniscus, invalid inputs and viscosity independence. JavaScriptCore checks use
the photon implementation to check medium classification, glass/liquid Snell
refraction, surface intersection, lamp-off, colour and receiving surfaces.
