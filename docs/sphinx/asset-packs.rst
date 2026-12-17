Asset packs
===========

Build the curated container collection as six standalone GLBs:

.. code-block:: bash

   waxworks assets build-pack
   waxworks assets build-pack --include-obj --output build/asset-packs/containers-with-obj.zip

The default output is ``build/asset-packs/waxworks-containers.zip``. Resolution is
``--segments 64`` by default, with values 12 through 256 supported. Builds replace
an existing output atomically after successful generation; no publication occurs.

Each archive contains ``meshes/*.glb``, editable JSON shape/parameter/look sources,
relevant generator snapshots, an attribution file, licenses and a manifest with
version, build settings and payload SHA-256 hashes. Software snapshots require
the matching installed Waxworks package and are MIT licensed. Original creative
assets are CC BY 4.0. Third-party dimension references are linked, not bundled.
Private production sources are never scanned.

GLBs preserve positions, geometric triangles, named parts, smooth normals, material
roles and PBR base colour/metalness/roughness/opacity. IOR uses KHR_materials_ior;
viewers without that extension may use their default IOR. Coordinates convert
from source metres/Z up to glTF metres/Y up. OBJ remains metres/Z up and contains
geometry only, without MTL or texture files.

Preservation limits
-------------------

Surface grain is baked into embedded 64 × 64 linear PNG metallic/roughness maps.
Green modulates roughness; blue preserves metalness. Box-projected UVs use metres
and split delivery vertices at face boundaries, preserving smooth normals and
triangle geometry. Chart seams may be visible. Source bump controls roughness
contrast only; no normal perturbation or displacement is baked. See the
:doc:`materials` gallery for each surface and downloadable demonstration GLBs.

Glass and amber use KHR_materials_transmission; viewers without support show
opaque surfaces. Preview transparency is approximate, without refraction or volume
absorption. Camera/world settings remain in sources but
are not applied to individual GLBs. Decals, animation and rigs are not authored.
The office and lamp construction plans are outside this mesh pack.

Decoded-buffer tests compare original geometry and material values, validate
hashes, and exercise optional OBJ and deterministic builds. Full Khronos-validator
conformance and visual appearance in third-party importers remain unverified.

Manual release
--------------

First Light and Riverbed Resonance have independent release histories.
The container command above remains a local collection export. Reed Bed
is a draft. Neither is part of the production release batch.

Install the checkout and the gallery and First Light requirements, then
use a fresh output directory. A normal run needs GitHub CLI read access
and a full clone with tags. Use an isolated checkout of the intended commit.

.. code-block:: bash

   python -m pip install -e . -r scripts/gallery-requirements.txt -r productions/001_tasklight/requirements.txt
   python -m scripts.production_release build/production-comparison
   python -m scripts.production_release build/local-preview --offline-preview

Offline previews assume no history and cannot be published. In normal
mode the command rebuilds each previous tagged source in a temporary
worktree and virtual environment. Its canonical manifest must reproduce
the digest in the tag. Every retained ZIP member must match. Missing
archives, unsupported Python changes and failed comparisons block release.
Restore the exact verified archive and receipt before retrying.

Run **Production object packs (manual)** on main without publication.
Review report.json, per-pack manifests, sizes and changed files. Inspect
the actual GLBs and tracks against the approved film or still. Check the
initial edition as carefully as a change. Only after acceptance, rerun on
the same main commit with publish selected and paste the review summary's
SHA-256 into approval. This binds the decision to both payloads and the
source commit. Any mismatch requires a new review. A no-change run
produces only a report. New and changed packs use independent version
numbers and carry the canonical manifest digest in their tags.

All uploads are staged as drafts before publication. GitHub publishes
each release separately. If interrupted, inspect drafts and published
tags before retrying. Never overwrite a published tag. The per-pack
limit is 100 MB. Ordinary pushes and pull requests do not publish packs.

The original First Light GLB embeds Issues. Riverbed includes the full
set, seven editable SVG sheets, placement and binding data, camera,
weather, wind, particle and rain tracks. Its static GLB omits the printed
wraps and real-time optical effects. Read the included README for the
sidecar format and lossless track decoding. Audio and film media are excluded.

Model annotations and studies
-----------------------------

The six container detail pages and the inspection section of each source
recipe come from the same public model declarations. Use
:class:`~waxworks.models.exhibition.Exhibit` on a model family and
:class:`~waxworks.models.exhibition.Control` on its optional study fields.
Inspect the resulting notes with the standard Python documentation tool.

.. code-block:: console

   python -m pydoc waxworks.models.containers.container.Bottle

Open the `longneck study <objects/bottle_longneck_330.html>`_ to compare
age, exposure, seed and detail. The controls step through authored samples.
The Python model accepts intermediate ages. The glass response is an
artistic approximation. A fully exposed study loses all its paper at 20
years. A sheltered one retains the paper. Neither changes the original GLB.

.. doctest::

   >>> from waxworks.assets.container_catalog import container_shapes
   >>> bottle = next(s for s in container_shapes() if s.key == "bottle_longneck_330").model()
   >>> bottle.at(20, exposure=1).label.mesh()
   []
   >>> len(bottle.at(20, exposure=0).label.mesh())
   1

Labels and decals
-----------------

Browse the `label gallery <decals/index.html>`_ for full SVG sheets, attribution
and links to compatible specimens. Change the label independently of age or
choose **No label** to inspect the bare surface. The illustration fits the front
panel to the selected body. The original GLB and production sources stay intact.

Declare a decal or texture family with ``@Exhibit(applies_to=(Bottle,))`` to
include bottle subclasses. Empty targets grant no surface matches. Only the
decal picker consumes those matches today. The public artwork list comes from
``waxworks.models.decals.production_decals``. Each source resolves relative
to its registered public project.

Reed Bed plant studies
----------------------

The :doc:`gallery` includes five seeded plants. Ages are model days since
emergence, independent of the film clock. Choose a thumbnail or scrub the
age. The three flowering specimens offer a second camera from day 132.
Scale is the width in millimetres at the focus plane. The native Reed Bed
triangle pass renders the full organ meshes under studio lighting without
the film's landscape, shutter integration or lens effects.

Gallery builds require Clang and the pinned repository dependencies in
``scripts/gallery-requirements.txt``. A cold build renders 45 whole plants, 45 overhead views
and 18 close-ups in one local worker with a three-minute limit. Rendered
images live in the disposable Reed Bed build directory. The static site
carries the images and per-specimen metadata, with no renderer required
on the visitor's device.

Gallery builds and cameras
--------------------------

Each public entry in a named asset pack automatically gets a gallery filter
such as ``pack:containers``. Production and collection memberships are additive.
The gallery contains only annotated, supported public exhibits. Membership
does not authorise publication or add a model to a downloadable asset pack.

Generate a standalone gallery in a new or empty directory from a checkout.
Each output contains an index, inspection pages and a manifest of object IDs.

.. code-block:: console

   waxworks gallery --build production:reed-bed --output build/gallery/reed
   waxworks gallery --build collection:plants --output build/gallery/plants
   waxworks gallery --build pack:containers --output build/gallery/containers

Add a NativeView to a plant's Exhibit to generate a new camera button and
its sampled renders. The first view is the default. The specimen supplies
organ locations. SVG profiles use a frontal crop and a detail level.
Subclasses inherit the family views unless they supply a new declaration.

>>> from waxworks.models.exhibition import Exhibit, NativeView
>>> study = Exhibit(packs=("field",), collections=("plants",), views=(
...     NativeView("side", "Side", elevation=10, azimuth=45),
...     NativeView("above", "Top down", elevation=90)))
>>> study.builds()
('collection:plants', 'pack:field')

Object annotations and dependencies
-----------------------------------

Every model declares or inherits an Exhibit. Apply it above the dataclass
decorator. Internal components use ``gallery=False``. They can still be
required by a public object. A pack is a distribution root, a production
records where an object is used, and a collection groups similar objects.
Use ``applies_to`` for compatibility and ``Dependency`` for a configured
member. Put the marker on the outer field of a tuple or optional member.

>>> from waxworks.models.decals import label_bindings
>>> from waxworks.models.exhibition import dependencies, dependency_fields
>>> dressing, atlas = label_bindings()
>>> list(dependency_fields(type(dressing)))
['label']
>>> [item.key for item in dependencies(dressing)]
['issues']
>>> [item.key for item in dependencies(atlas)]
['subtidal-amber-ale', 'tidemark-pilsner', 'lantern-lager', 'towpath', 'lowbank', 'nightshift', 'shallows']

Traversal stops at an already visited instance and continues with the next
sibling. The root never appears in its own dependencies. Distinct instances
with equal values remain separate.

The gallery starts on the reviewed, complete production with the highest
explicit positive gallery_release_order in its manifest. Omit the field
until release. Choose Show all to include drafts and legacy blockouts.
Production, pack, collection and status intersect before pagination.
Each page holds at most twelve cards.

First Light includes the lamp, desk, bottle and their surface studies.
Riverbed Resonance identifies each instrument by its score placement.
Reed Bed includes the bee, seed coat, river stone, foothill and clay studies.
The grain bed keeps the same seed and aggregate positions across five
moisture settings. Mineral dust exposes albedo, height and roughness over
the same 18 mm patch. Finish compares paint or glass on the original mesh
while retaining the current pose and camera. Reset returns to production
settings. The Exhibit finish_roles annotation lists local material names.
For a multi-material prop put the editable role first.

Pose controls start still. Play loop shows the same samples in motion.
The studio shows geometry and approximate colour. Inspect linked artwork
separately. Surface studies compare baked grain on a sphere without
changing the production binding. Requires and Used by show direct bindings.
Compatible with lists alternatives, which do not pull in dependencies.

Concern remains a compatible draft. Gallery builds are separate from production archives. The legacy container ZIP retains its own filter.
