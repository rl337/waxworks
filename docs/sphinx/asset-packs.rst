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

GLBs preserve positions, triangle indices, named parts, smooth normals, material
roles and PBR base colour/metalness/roughness/opacity. IOR uses KHR_materials_ior;
viewers without that extension may use their default IOR. Coordinates convert
from source metres/Z up to glTF metres/Y up. OBJ remains metres/Z up and contains
geometry only, without MTL or texture files.

Preservation limits
-------------------

Procedural grain/bump and full shader definitions are retained as source data,
not baked image textures or portable executable shaders. GLB surfaces therefore
look smoother than the custom WebGL preview. Glass remains opaque as authored.
Camera/world settings are retained in sources but are not applied to the individual
GLBs. This collection has no authored image textures, decals, animation or rigs.
The office and lamp construction plans are outside this mesh pack.

Decoded-buffer tests compare original geometry and material values, validate
hashes, and exercise optional OBJ and deterministic builds. Full Khronos-validator
conformance and visual appearance in third-party importers remain unverified.

Manual release
--------------

Asset releases never run automatically on pushes, PRs or tags. After the workflow
is on main, choose **Build or publish asset pack (manual)** in GitHub Actions,
select main and supply a new ``assets-vMAJOR.MINOR.PATCH`` tag. Choose whether to
include OBJ. Leave ``publish`` off for a downloadable Actions artifact; enable
it explicitly to publish a GitHub release after the complete checks pass.

The release includes the archive and SHA256SUMS, identifies the tested source
commit, and does not replace existing releases. Regular CI still builds temporary
packs for tests. Documentation Pages publication remains a separate workflow.
