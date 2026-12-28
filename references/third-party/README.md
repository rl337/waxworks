# Third-party reference package descriptions

These descriptions use the existing shared `third-party-reference/1` client
contract. They describe original external datasets and retained subsets, with
source-specific credits, download methods, licence observations and limitations.
They are not Waxworks creative productions or automatic download instructions.

| Credit/source group | Description | Retained scope | Acquisition method |
| --- | --- | --- | --- |
| Cleveland Clinic / MULTIS | [Layer-effect-on-stiffness 1.1](multis-layer-effect-stiffness-v1-1.json) | Original small archive and source notices | SimTK direct archive, native file 6637 |
| OpenArm research team / UC Berkeley | [Volumetric 2.0 metadata](openarm-volumetric-v2-metadata.json) | Readme, demographics and label definitions; no image volumes | SimTK release link → Google Drive individual files |
| OpenArm research team / UC Berkeley | [Multisensor 2.0 time series](openarm-multisensor-v2-timeseries.json) | Original trial archive, documentation, demographics and surveys; no image-frame archives | SimTK release link → Google Drive selected files |
| Universiti Malaya | [Lower-extremity v1.3 documentation](um-lower-extremity-v1-3-documentation.json) | Source readme only; no MRI/mesh payload | Dataverse datafile API, native file 593 |
| Pallarès-López and collaborators | [Reaching v1, s15773 subset](reaching-31030252-v1-s15773-subset.json) | Selected HDF5/movie, metadata and archive-member documentation | Figshare bounded HTTP range retrieval of selected ZIP members |

Dataset releases remain separate even when institutions or download hosts match.
Each author list and attribution statement belongs to its own description. A
metadata-only package must not silently become a complete imaging release.

Downloaded bytes stay outside source repositories. Canonical manifests pin file
hashes, sizes and modes; package payloads retain `CREDITS.md` and
`download-provenance.json` alongside originals. That provenance records stable
source identifiers and distinguishes original acquisition from later packaging.
Credentials, temporary signed URLs and response/session headers are excluded.

Descriptions do not themselves establish archive availability. Registration,
verified checkout and reported use require their own actual receipts. No source
script, model or pickle is executed as part of packaging. Source terms remain
applicable; these materials are not covered by Waxworks' original-artwork licence.

OpenArm follow-up sources remain separate from the original numerical data:

| Description | Source/download method | Retained scope |
| --- | --- | --- |
| [Release-associated analysis source](openarm-multisensor-tnsre-analysis-source.json) | Pinned GitHub `tnsre-dev` text files | Selected README and analysis modules |
| [Associated tracker source](openarm-us-streaming-tracker-source.json) | Pinned GitHub tracker text files | Selected README and tracking modules |
| [Subject 2 image/text sample](openarm-multisensor-v2-sub02-image-sample.json) | Verified bounded HTTP ranges from the source Google Drive ZIP | Six text files and twelve small raw/filtered frames |

Source-code licences are observed from their own repository documentation, not
inherited from the dataset. Selected image coverage remains partial and shares
the source family's provenance; it is not independent corroboration.

Workout video cues are separate source packages, qualified in the private
Waxworks Remnant reference collection entry WRREF-0006:

| Credit/source | Package | Acquisition and terms |
| --- | --- | --- |
| Paul Sandburg Fitness | [Jumping Jacks](paul-sandburg-jumping-jacks-video.json) | Existing cached Wikimedia original; CC BY 3.0 |
| CRiles23; Amen Ojiboweo and Cortney Riles credited in end slate | [Squats Wikipedia](criles23-squats-wikipedia-video.json) | Bounded direct Wikimedia original; CC BY-SA 3.0 |

The squat framing supports limited forward-arm context only. Neither clip
establishes clinical comfort ranges or a reference-person morphology fit.

Neck/shoulder and lower-limb reference photographs also retain separate creator
and acquisition groups:

| Credit/source | Description | Qualified scope and terms |
| --- | --- | --- |
| Jacques9182 | [Anatomical front/back](jacques9182-anatomical-front-back-photo.json) | Standing external contours; CC BY-SA4.0 |
| City Studios Stockholm / KYO; uploaded by Mikael Häggström | [Posterior male](city-studios-male-posterior-photo.json) | Independent resting rear contour; CC0 |
| Dawgs16 | [Multiple-view male form](dawgs16-male-human-form-photo.json) | Elevated-arm context; rejected for leg-volume fitting because lower legs are cropped; CC BY-SA4.0 |

These photographs do not uniquely determine3D muscle/fat volume. The Remnant
curation entries distinguish source quality from a fitted/accepted actor shape.

The later shoulder/leg surface comparison adds both male and female sources:

| Credit/source | Description | Retained scope |
| --- | --- | --- |
| Josiah Brooks / Jazza Studios | [Male/female public-preview locators](jazza-anatomy-public-preview-locators.json) | Exact image locators, credits and acquisition metadata only. Copyrighted preview pixels remain local; paid pack not acquired. |
| City Studios Stockholm / KYO; uploaded by Mikael Häggström | [Female posterior photograph](city-studios-female-posterior-photo.json) | CC0 original; independent rear leg context, with hair/tilt limitations and preferred anonymity preserved. |

The two Jazza subjects have independently recorded regional envelope profiles
using common anatomical constructors. Retaining locators is not redistribution
permission, full-person calibration or universal male/female shape validation.
