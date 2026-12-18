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

.. autoclass:: waxworks.di.ProjectConfig
   :members:

.. autoclass:: waxworks.di.ProjectConfigs
   :members:

.. autoclass:: waxworks.di.IdlePreview
   :members:

.. autoclass:: waxworks.di.PreviewCancellation
   :members:

.. autoclass:: waxworks.di.TimelineRenderer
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

.. autoclass:: waxworks.models.base.MeshObject
   :members:

.. autoclass:: waxworks.models.exhibition.Dependency

.. autofunction:: waxworks.models.exhibition.dependency_fields

.. autofunction:: waxworks.models.exhibition.dependencies

.. autoclass:: waxworks.models.decals.BottleDressing

.. autoclass:: waxworks.models.decals.LabelAtlas

.. autofunction:: waxworks.models.decals.label_bindings

.. autoclass:: waxworks.models.exhibition.Control
   :members:

.. autoclass:: waxworks.models.decals.Decal

.. autoclass:: waxworks.models.decals.BottleLabel

.. autoclass:: waxworks.models.decals.TinWrap

.. autoclass:: waxworks.environment.plant_exhibit.Season

.. autoclass:: waxworks.environment.plant_exhibit.PlantExhibit

.. autoclass:: waxworks.environment.plant_exhibit.GrassExhibit

.. autoclass:: waxworks.models.exhibition.NativeView

.. autoclass:: waxworks.models.exhibition.SvgView

.. autoclass:: waxworks.models.exhibition.Exhibit
   :members:

.. autofunction:: waxworks.models.exhibition.controls

.. autoclass:: waxworks.models.containers.weathering.BottleStudy
   :members:

.. autoclass:: waxworks.models.containers.weathering.PaperLabel
   :members:

.. autoclass:: waxworks.models.containers.weathering.WeatheredBottle
   :members:

.. autoclass:: waxworks.models.containers.container.Container
   :members:

.. autoclass:: waxworks.models.containers.container.ProfiledContainer
   :members:

.. autoclass:: waxworks.models.containers.container.Can
   :members:

.. autoclass:: waxworks.models.containers.container.Bottle
   :members:

.. autoclass:: waxworks.models.containers.container.SwingTopBottle
   :members:

.. autoclass:: waxworks.models.containers.container.OpenTin
   :members:

.. autoclass:: waxworks.models.containers.components.ContainerAccessory
   :members:

.. autoclass:: waxworks.models.containers.components.CanLid
   :members:

.. autoclass:: waxworks.models.containers.components.PullTab
   :members:

.. autoclass:: waxworks.models.containers.components.SwingClosure
   :members:

Native rendering
----------------

.. autoclass:: waxworks.rendering.render_contract.RenderCapabilities
   :members:

.. autoclass:: waxworks.rendering.render_contract.RenderRequest
   :members:

.. autoclass:: waxworks.rendering.render_contract.RenderResult
   :members:

.. autoclass:: waxworks.rendering.render_contract.Renderer
   :members:

.. autoclass:: waxworks.rendering.render_contract.RenderService
   :members:

.. autoclass:: waxworks.rendering.render_contract.RenderUnavailable
   :members:

.. autoclass:: waxworks.rendering.render_contract.RenderStopped
   :members:

.. autoclass:: waxworks.rendering.python_renderer.PythonRenderer
   :members:

.. autoclass:: waxworks.rendering.metal_optimization.MetalPlan
   :members:

.. autoclass:: waxworks.rendering.metal_optimization.MetalOptimizationPolicy
   :members:

.. autoclass:: waxworks.rendering.metal_renderer.MetalRenderer
   :members:

.. autoclass:: waxworks.models.lathe_profile.RadialProfile
   :members:

.. autoclass:: waxworks.models.lathe_profile.BezierProfile
   :members:

Shared dielectric materials
---------------------------

.. autoclass:: waxworks.rendering.dielectric.DielectricMaterial
   :members:

Production management
---------------------

.. autoclass:: waxworks.production.delivery.ExportTarget
   :members: size

.. autoclass:: waxworks.production.mastering.AutoExposure
   :members:

.. autoclass:: waxworks.production.mastering.Look
   :members:

.. autoclass:: waxworks.production.mastering.PictureProfile
   :members:

.. autoclass:: waxworks.production.project.ProductionWorkspace
   :members:

.. autoclass:: waxworks.production.project.ProductionManifest
   :members:

.. autoclass:: waxworks.production.manager.ProductionManager
   :members:

.. autoclass:: waxworks.commands.projects.ProjectsCommand
   :members:

Application actions
-------------------

.. autoclass:: waxworks.actions.assets.AssetActions
   :members:

.. autoclass:: waxworks.actions.generator.GeneratorActions
   :members:

.. autoclass:: waxworks.actions.operator.OperatorActions
   :members:

.. autoclass:: waxworks.actions.operator.InfoActions
   :members:

.. autoclass:: waxworks.actions.projects.ProjectActions
   :members:

.. autoclass:: waxworks.actions.scene.SceneActions
   :members:

.. autoclass:: waxworks.actions.frames.FrameActions
   :members:

.. autoclass:: waxworks.actions.frames.FrameSessionActions
   :members:

Artifact exchange
-----------------

.. autoclass:: waxworks.production.handoffs.ProductionHandoffs
   :members:

Render policy and ray verification
----------------------------------

.. autoclass:: waxworks.actions.render.RenderActions
   :members:

.. autoclass:: waxworks.rendering.devices.Backend
   :members:

.. autoclass:: waxworks.rendering.devices.Device
   :members:

.. autoclass:: waxworks.rendering.devices.NvidiaTarget
   :members:

.. autoclass:: waxworks.rendering.optical_batch.OpticalBatch
   :members:

.. autoclass:: waxworks.rendering.optical_batch.OpticalFrame
   :members:

.. autoclass:: waxworks.rendering.optical_batch.OpticalDelivery
   :members:

.. autoclass:: waxworks.rendering.devices.Selection
   :members:

.. autoclass:: waxworks.rendering.devices.Delivery
   :members:

.. autoclass:: waxworks.rendering.ray_query.Ray
   :members:

.. autoclass:: waxworks.rendering.ray_query.Hit
   :members:

.. autoclass:: waxworks.rendering.ray_query.Candidate
   :members:

.. autoclass:: waxworks.rendering.ray_query.Verification
   :members:

.. autoclass:: waxworks.rendering.ray_query.Decision
   :members:
