# Keep regional reference parameters within their observed scope

## Context

A catalogue may contain individual measurements, aggregate atlases, projected
landmarks and generated silhouettes. Combining those into a single human build
would conceal source identity, missing parameters and incompatible measurements.
Our internal study fixtures serve failure analysis; they do not resolve these
reference-person gaps.

## Decision

Implement bounded production-local parameter records for actual reference types
before designing a universal human fitter. Keep atlas-region targets distinct
from person-specific local tissue observations. Preserve source units, crop,
aggregation and parameter meaning. Unknown full-muscle volume, adipose geometry,
spatial registration and force parameters stay unknown.

Use existing geometry controls where their meaning agrees with the observations.
Native ROI volume may control an observed-region envelope; it must not silently
replace a full-muscle target. A locally stabilized point predictor conditioned on
observations is not a tissue-mechanics simulation. Validate payload/header
agreement before use and preserve incompatible inputs for investigation.

Separate parameter application, held-out point prediction, material topology,
anatomical mechanics and whole-person matching verdicts. Keep custom morphology
fixed across control and candidate comparisons. Retain generic fixtures for
engineering regressions. No inference from sport labels or automatic M50 fallback.

## Alternatives and consequences

A whole-body calibration interface is deferred until paired reference evidence
and actual control coverage justify it. Manually compensating missing tissue
parameters or fitting every frame would hide model failure. Narrow records
permit real parameter-consumption checks now, with explicit limitations instead
of a fictitious fully matched human.

## Validation

Production evidence includes independently measured generated volumes, parameter
perturbation/anchor tests, typed profile reload, source-unit checks and temporally
withheld landmark comparisons. Source triangulation assumptions receive their
own geometric check. Catalogue/file enumeration is reported separately from
visual inspection and source independence. See ANAT-01/07 and criterion 11 of
[the regional anatomy story](../requirements/stories/animator-accepts-regional-anatomy.md).
