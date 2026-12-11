Python API and action reference
===============================

These are supported import paths. The asset convenience exports are also
available through ``waxworks.assets``. Field annotations supply constructor types;
meta-object docstrings describe units, defaults and examples.

.. autoclass:: waxworks.assets.asset_catalog.AssetCatalog
   :members:

.. autoclass:: waxworks.assets.compile_error.AssetCompileError
   :members:

.. autoclass:: waxworks.assets.asset_definition.AssetDefinition
   :members:

.. autoclass:: waxworks.assets.meta_object.Camera
   :members:

.. autoclass:: waxworks.assets.meta_object.Light
   :members:

.. autoclass:: waxworks.assets.meta_object.SceneLook
   :members:

.. autoclass:: waxworks.assets.meta_object.Shader
   :members:

.. autoclass:: waxworks.assets.meta_object.Texture
   :members:

.. autoclass:: waxworks.assets.meta_object.World
   :members:

.. autofunction:: waxworks.assets.builtin_catalog.builtin_catalog

.. autofunction:: waxworks.assets.compile_foundry_request.compile_foundry_request

.. autofunction:: waxworks.assets.minimalist_office_look.produce_minimalist_office

.. autoclass:: waxworks.assets.parameter_spec.ParameterSpec
   :members:

.. autoclass:: waxworks.assets.part_spec.PartSpec
   :members:

.. autoclass:: waxworks.assets.interaction_spec.InteractionSpec
   :members:

.. autoclass:: waxworks.assets.scene_composition.Placement
   :members:

.. autoclass:: waxworks.assets.scene_composition.SceneComposition
   :members:

.. autoclass:: waxworks.di.WaxworksConfig
   :members:

.. autoclass:: waxworks.recipes.parameterized_asset.ParameterizedAssetTemplate
   :members:

.. autofunction:: waxworks.di.build_generator

.. autofunction:: waxworks.di.build_injector

.. autofunction:: waxworks.cli.main

.. autofunction:: waxworks.mesh_preview.container_preview.write_container_preview

.. autoclass:: waxworks.commands.info.InfoCommand
   :members:

.. autoclass:: waxworks.commands.assets.AssetsCommand
   :members:

.. autoclass:: waxworks.commands.assets.AssetsListCommand
   :members:

.. autoclass:: waxworks.commands.assets.AssetsShowCommand
   :members:

.. autoclass:: waxworks.commands.assets.AssetsInstantiateCommand
   :members:

.. autoclass:: waxworks.commands.assets.AssetsPreviewCommand
   :members:

.. autoclass:: waxworks.commands.recipes.RecipesCommand
   :members:

.. autoclass:: waxworks.commands.generator.GeneratorCommand
   :members:

.. autoclass:: waxworks.commands.generator.GeneratorListCommand
   :members:

.. autoclass:: waxworks.commands.generator.GeneratorStartCommand
   :members:

.. autoclass:: waxworks.commands.generator.GeneratorResumeCommand
   :members:

.. autoclass:: waxworks.commands.generator.GeneratorInspectCommand
   :members:

.. autoclass:: waxworks.commands.generator.GeneratorCancelCommand
   :members:


.. autoclass:: waxworks.asset_pack.pack_builder.AssetPackBuilder
   :members:

.. autofunction:: waxworks.asset_pack.glb_export.encode_glb

.. autoclass:: waxworks.commands.assets.AssetsBuildPackCommand
   :members:
