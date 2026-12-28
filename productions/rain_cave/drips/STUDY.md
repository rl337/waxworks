# Drip shape and contact study

## References

- Castrejón-Pita et al., 2011, The dynamics of the impact and coalescence of droplets on a solid surface: https://pmc.ncbi.nlm.nih.gov/articles/PMC3082352/ . High-speed experiments with glycerol/water on flat substrates show spreading, relaxation and contact-line pinning. This is qualitative guidance, not a water-on-weathered-tin calibration.
- Kern et al., Oblique drop impact: can one infer the angle of impact?: https://www.cambridge.org/core/journals/journal-of-fluid-mechanics/article/oblique-drop-impact-can-one-infer-the-angle-of-impact/EAA10379D7B2E3650DE6D1AFD65FA150 . Inclined impact can produce asymmetric footprints and surface oscillations after pinning. Surface slope, wetting and impact conditions matter.

Small drops can be approximately spherical in flight or spherical caps at rest. Irregularity should arise from impact, gravity, contact-angle hysteresis and substrate variation; arbitrary jagged edges are not an improvement.

## Preview implementation

Replaced the flat-centred circular film with a smooth parabolic cap, slightly skewed footprint, rapid spreading and modest recoil. On the curved bottle, the patch shifts and stretches downhill. The flat tin footprint settles rather than travelling arbitrarily. Five unequal ejecta replace eight identical radial beads; ejecta shrink out over varied lifetimes. Optical water/glass boundaries from the previous pass remain.

This is a deterministic, art-directed approximation. It does not solve fluid flow, quantitatively conserve all water volume, simulate repeated-drop coalescence, or derive motion from measured contact angles. Height is scaled inversely with footprint area to limit obvious volume changes. The initial forming/falling drop is still spherical; pendant formation and flight oscillation remain future work.

## Review points

Use the main preview, Study 01 (bottle) and Study 02 (tin), with impact at 2.000 s:

| Time | Review |
| --- | --- |
| 2.020 s | Rapid spreading and unequal ejecta |
| 2.080 s | Maximum spread and recoil |
| 2.350 s | Smooth cap and pinned tin footprint; no regular notches |
| 3.800 s | Elongated downhill bottle patch; settled tin patch |

Browser review completed at 2.020 and 2.350 s in tin mode, and 3.800 s in bottle mode. The settled tin silhouette is smooth; bottle water elongates. Reflected highlights remain approximate, and the tin drop is subtle at the current full-container framing. Further acceptance needs a dedicated macro camera and temporal comparison with water-on-glass/metal footage.
