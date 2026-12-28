# Opt-in measured scheduled Laplacian smoothing

Status: implemented MESH-38 criteria62–63, subject to recorded verification.

The first sampled Smooth head trial passed geometry checks but visibly failed to
blend its junction. Actual Sculpt Smooth measurements on original closed corner
strips distinguish native fixed-weight repeated Jacobi from a strength-dependent
schedule with current-position influence. Keep the existing behavior unchanged.

Add typed SmoothResponse to the existing SmoothStroke and SmoothBrush. Explicit
SCHEDULED_LAPLACIAN uses B=4*s*s, full Jacobi substeps plus the fractional remainder.
Reconsider all unprotected vertices in the fixed Euclidean sphere each substep;
capture their union. One scheduled dab requires iterations1 and rejects normal
filtering. Retain total-input movement caps and local orientation safeguards;
report their interventions separately from raw measured response. Legacy records
omit their default response and retain their identities. There is one kernel,
not separate brush/action interpretations or a compatibility registry.

Qualification uses recorded warmed-background Blender5.2.2 measurements, not
Edit Mode Mesh Smooth or historical tutorial parity. A cold-first response anomaly
was retained; a tempting frozen-neighbor law failed holdouts and was rejected.
No GPL implementation is copied: the new math is independently implemented and
checked against original synthetic numerical measurements. Native execution and
all repository checks have no Blender/runtime/network dependency.

Private contact fixtures separately qualify bounded endpoint acceptance of frozen
proposals. They do not establish swept safety or a public collision policy. Keep
that concern separate from brush response and desired form. No head trial is
selected merely because small-fixture response and validity checks pass.
