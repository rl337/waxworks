Python examples
===============

.. _compile-asset-example:

Compile an asset
----------------

.. doctest::

   >>> from waxworks.assets import builtin_catalog, compile_foundry_request
   >>> manifest = compile_foundry_request(builtin_catalog(), {"asset_id": "waxworks.desk_lamp", "parameters": {"height_m": 0.5}})
   >>> manifest["parameters"]["height_m"]
   0.5
   >>> manifest["export"]["bytes"] is None
   True

.. _scene-look-example:

Compose a look
--------------

.. doctest::

   >>> from waxworks.assets import produce_minimalist_office
   >>> look = produce_minimalist_office()
   >>> look["schema"]
   'waxworks.scene_objects/1'
   >>> look == produce_minimalist_office()
   True

The :doc:`api` documents the source types, units and override contract. A look
is data, not a completed render.

.. _mesh-preview-example:

Write portable meshes and a viewer
----------------------------------

The exact source below is executed during documentation verification. It returns
paths and dictionaries; the check verifies six OBJ files, scene identity and
embedded viewer resources, rather than just testing a successful exit.

.. literalinclude:: examples/preview_containers.py
   :language: python

:download:`Download the example <examples/preview_containers.py>`

Parameterized mesh models
-------------------------

Container presets now construct typed models through ``shape.model(overrides)``.
All families implement ``MeshObject.mesh(segments)``. Can and SwingTopBottle compose
owned accessories. Low-level mesh kernels are implementation details; there is no
CSG backend. Subdivision control cages are not implemented yet.

.. doctest::

   >>> from waxworks.assets.container_catalog import container_shapes
   >>> model = container_shapes()[0].model({'height_m': 0.2})
   >>> type(model).__name__, model.height_m
   ('Can', 0.2)
   >>> [part.name for part in model.mesh(12)]
   ['hollow_body', 'lid_with_aperture', 'pull_tab']

Smooth lathed profiles
----------------------

Pass a ``RadialProfile`` through the container's ``radial_profile`` constructor
argument. ``BezierProfile`` supplies cubic radius spans with continuous radius
and first derivative at joins. Heights and radii are normalized fractions; the
container applies metre dimensions. Meshes default to 128 height intervals (``profile_segments``, 4–512), separately
from the angular ``segments`` count. Exported mesh normals still use the exporter;
the local optical study evaluates curve derivatives directly for ray normals.

.. doctest::

   >>> from waxworks.models.lathe_profile import BezierProfile
   >>> curve = BezierProfile(((0., 1., 1., 1., .5, .5),))
   >>> curve.evaluate(.5)
   (0.75, -0.75)
