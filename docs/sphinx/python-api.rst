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
