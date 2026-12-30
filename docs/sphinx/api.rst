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

.. autoclass:: waxworks.models.rod_shell.Rod
   :members:

.. autoclass:: waxworks.models.rod_shell.Shell
   :members:

.. autoclass:: waxworks.models.base.MeshObject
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

Functional meshes and batch execution
-------------------------------------

.. autoclass:: waxworks.mesh.Mesh
   :members:

.. autoclass:: waxworks.models.mesh_primitives.UVSphere
   :members:

.. autoclass:: waxworks.models.mesh_primitives.Cylinder
   :members:

.. autoclass:: waxworks.models.mesh_transform.MeshTransform
   :members:

.. autoclass:: waxworks.models.mesh_transform.MeshSnapshot
   :members:

.. autoclass:: waxworks.models.mesh_batch.MeshBatchBudget
   :members:

.. autoclass:: waxworks.models.mesh_batch.MeshInstance
   :members:

.. autoclass:: waxworks.models.mesh_batch.CompiledMeshInstance
   :members:

.. autoclass:: waxworks.models.mesh_batch.MeshTransformRequest
   :members:

.. autoclass:: waxworks.models.mesh_batch.MeshKernelCapabilities
   :members:

.. autoclass:: waxworks.models.mesh_batch.MeshTransformKernel
   :members:

.. autoclass:: waxworks.models.mesh_batch.PythonMeshTransformKernel
   :members:

.. autoclass:: waxworks.models.mesh_batch.MeshBatchResult
   :members:

.. autoclass:: waxworks.models.mesh_batch.MeshBatchService
   :members:

.. autoclass:: waxworks.models.mesh_batch.MeshTransformStopped
   :members:

.. autoclass:: waxworks.commands.mesh_primitives.MeshSphereCommand
   :members:

.. autoclass:: waxworks.commands.mesh_primitives.MeshCylinderCommand
   :members:

.. autoclass:: waxworks.commands.mesh_primitives.TransformMeshesCommand
   :members:

.. autoclass:: waxworks.models.mesh_selection.VertexIndices
   :members:

.. autoclass:: waxworks.models.mesh_selection.VertexBox
   :members:

.. autoclass:: waxworks.models.mesh_selection.VertexSet
   :members:

.. autoclass:: waxworks.commands.mesh_primitives.DeleteMeshVerticesCommand
   :members:

.. autoclass:: waxworks.models.polygon_mesh.PolygonMesh
   :members:

.. autoclass:: waxworks.models.polygon_mesh.LoopCutBudget
   :members:

.. autoclass:: waxworks.models.polygon_mesh.LoopCutStopped
   :members:

.. autoclass:: waxworks.commands.mesh_primitives.LoopCutMeshCommand
   :members:

.. autoclass:: waxworks.models.mesh_plane.MeshPlane
   :members:

.. autoclass:: waxworks.models.polygon_mesh.MeshTopologyBudget
   :members:

.. autoclass:: waxworks.models.polygon_mesh.MeshTopologyStopped
   :members:

.. autoclass:: waxworks.models.mesh_modifiers.MirroredMesh
   :members:
   :inherited-members:

.. autoclass:: waxworks.models.mesh_modifiers.AffineMesh
   :members:
   :inherited-members:

.. autoclass:: waxworks.commands.mesh_primitives.BisectMeshCommand
   :members:

.. autoclass:: waxworks.commands.mesh_primitives.SymmetryModifierCommand
   :members:

.. autoclass:: waxworks.commands.mesh_primitives.MaterializeMeshCommand
   :members:

.. autoclass:: waxworks.models.quad_sphere.QuadSphere
   :members:

.. autoclass:: waxworks.models.quad_sphere.QuadSphereMesh
   :members:
   :inherited-members:

.. autoclass:: waxworks.commands.mesh_primitives.MeshQuadSphereCommand
   :members:

.. autoclass:: waxworks.commands.mesh_primitives.QuadSphereModifierCommand
   :members:


Sphere coordinate strategies
----------------------------

.. autoclass:: waxworks.models.sphere_layout.QuadSphereLayout
   :members:

.. autoclass:: waxworks.models.sphere_layout.RadialCubeLayout
   :members:

.. autoclass:: waxworks.models.sphere_layout.SpherifiedCubeLayout
   :members:



Sparse subdivision primitives
-----------------------------

.. autoclass:: waxworks.models.subdivision_primitives.SubdivisionPrimitive
   :members:

.. autoclass:: waxworks.models.subdivision_primitives.SubdivisionBox
   :members:

.. autoclass:: waxworks.models.subdivision_primitives.SubdivisionSphere
   :members:

.. autoclass:: waxworks.models.subdivision_primitives.SubdivisionCylinder
   :members:

.. autoclass:: waxworks.models.subdivision_surface.SubdivisionSurface
   :members:

.. autoclass:: waxworks.models.subdivision_surface.SubdivisionKernel
   :members:

.. autoclass:: waxworks.models.subdivision_surface.PythonSubdivisionKernel
   :members:

.. autoclass:: waxworks.models.subdivision_surface.SubdivisionEvaluation
   :members:

.. autoclass:: waxworks.commands.mesh_primitives.SubdivisionPrimitiveCommand
   :members:



Shape intent primitives
-----------------------

.. autoclass:: waxworks.models.subdivision_primitives.Sphere
   :members:

.. autoclass:: waxworks.models.primitives.Box
   :members:

.. autoclass:: waxworks.models.primitives.Cylinder
   :members:


Captured binary union and corner shading
----------------------------------------

.. autoclass:: waxworks.models.corner_normal_mesh.CornerNormalMesh
   :members:

.. autoclass:: waxworks.models.mesh_union.UnionOperand
   :members:

.. autoclass:: waxworks.models.mesh_union.MeshUnion
   :members:

.. autoclass:: waxworks.models.mesh_union.MeshUnionBudget
   :members:

.. autoclass:: waxworks.models.mesh_union.MeshUnionResult
   :members:

.. autoclass:: waxworks.models.mesh_union.MeshUnionKernel
   :members:

.. autoclass:: waxworks.models.mesh_union.ManifoldUnionKernel
   :members:

.. autoclass:: waxworks.models.mesh_union.MeshUnionError
   :members:

.. autoclass:: waxworks.models.mesh_union.MeshUnionStopped
   :members:

.. autoclass:: waxworks.commands.mesh_primitives.UnionMeshCommand
   :members:


Polygon caps and deferred tessellation
------------------------------------------

.. autoclass:: waxworks.models.cylinder_caps.CylinderCaps
   :members:

.. autoclass:: waxworks.models.cylinder_caps.CenterFanCaps
   :members:

.. autoclass:: waxworks.models.cylinder_caps.PolygonCaps
   :members:

.. autoclass:: waxworks.models.mesh_tessellation.BoundaryOnlyTessellation
   :members:

.. autoclass:: waxworks.models.mesh_tessellation.TessellationResult
   :members:

.. autoclass:: waxworks.commands.mesh_primitives.TessellateMeshCommand
   :members:


Native triangle surface operations
----------------------------------------

.. autoclass:: waxworks.models.mesh_surface.SurfaceStroke
   :members:

.. autoclass:: waxworks.models.mesh_surface.SmoothStroke
   :members:

.. autoclass:: waxworks.models.mesh_surface.ScrapeStroke
   :members:

.. autoclass:: waxworks.models.mesh_surface.GrabStroke
   :members:

.. autoclass:: waxworks.models.mesh_surface.HookStroke
   :members:

.. autoclass:: waxworks.models.mesh_surface.CreaseStroke
   :members:

.. autoclass:: waxworks.models.mesh_surface.SurfaceKernel
   :members:

.. autoclass:: waxworks.models.mesh_surface.PythonSurfaceKernel
   :members:

.. autoclass:: waxworks.models.mesh_surface.SurfaceResult
   :members:

.. autoclass:: waxworks.commands.mesh_surface.RefineMeshCommand
   :members:

.. autoclass:: waxworks.commands.mesh_surface.SculptMeshCommand
   :members:

.. autoclass:: waxworks.models.mesh_surface.DrawStroke
   :members:

.. autoclass:: waxworks.models.mesh_surface.FairingStroke
   :members:

.. autoclass:: waxworks.commands.mesh_surface.CollapseMeshCommand
   :members:


.. autoclass:: waxworks.models.polygon_normals.PolygonNormals
   :members:

.. autoclass:: waxworks.models.polygon_normals.PolygonNormalKernel
   :members:

.. autoclass:: waxworks.models.polygon_normals.PythonPolygonNormalKernel
   :members:

.. autoclass:: waxworks.models.polygon_normals.PolygonNormalEvaluation
   :members:

.. autoclass:: waxworks.commands.mesh_normals.MeshNormalsCommand
   :members:



.. autoclass:: waxworks.commands.mesh_surface.SplitMeshEdgesCommand
   :members:

Mesh comparison intentions
--------------------------

.. autoclass:: waxworks.models.mesh_comparison.MeshAssessmentStatus
   :members:

.. autoclass:: waxworks.models.mesh_comparison.MeshComparisonAssessment
   :members:

.. autoclass:: waxworks.models.mesh_comparison.MeshComparisonGoal
   :members:

.. autoclass:: waxworks.models.mesh_comparison.MeshComparisonIntent
   :members:

.. autoclass:: waxworks.models.mesh_comparison.MeshComparisonMeasurement
   :members:

.. autoclass:: waxworks.models.mesh_comparison.MeshEvidenceScope
   :members:

.. autoclass:: waxworks.models.mesh_comparison.MeshIdentityEvidence
   :members:

.. autoclass:: waxworks.models.mesh_comparison.MeshIdentityRequirement
   :members:

.. autoclass:: waxworks.models.mesh_comparison.MeshMeasurementKind
   :members:

.. autoclass:: waxworks.models.mesh_comparison.MeshObjectKind
   :members:

.. autoclass:: waxworks.models.mesh_comparison.MeshValidityEvidence
   :members:

Functional edit context
-----------------------

.. autoclass:: waxworks.models.mesh_edit_context.MeshEdit
   :members:

.. autoclass:: waxworks.models.mesh_brush.BrushDab
   :members:

.. autoclass:: waxworks.models.mesh_brush.SculptBrush
   :members:

.. autoclass:: waxworks.models.mesh_brush.SmoothBrush
   :members:

.. autoclass:: waxworks.models.mesh_brush.ScrapeBrush
   :members:

.. autoclass:: waxworks.models.mesh_brush.AreaScrapeBrush
   :members:

.. autoclass:: waxworks.models.mesh_brush.PlaneScrapeBrush
   :members:

.. autoclass:: waxworks.models.mesh_brush.BrushStrokePath
   :members:

.. autoclass:: waxworks.models.mesh_brush.BrushStrokeResult
   :members:

.. autoclass:: waxworks.models.mesh_brush.BrushStrokeFailed
   :members:

.. autoclass:: waxworks.models.mesh_surface.SurfaceDistance
   :members:

.. autoclass:: waxworks.models.mesh_surface.SurfaceNormalWeight
   :members:

.. autoclass:: waxworks.models.mesh_surface.SurfaceVertexNormal
   :members:

.. autoclass:: waxworks.models.mesh_surface.SmoothResponse
   :members:

.. autoclass:: waxworks.models.mesh_surface.SmoothStencil
   :members:

.. autoclass:: waxworks.models.mesh_brush.CreaseBrush
   :members:

.. autoclass:: waxworks.models.mesh_brush_heads.BrushHead
   :members:

.. autoclass:: waxworks.models.mesh_brush_heads.RoundedSquareBrushHead
   :members:

.. autoclass:: waxworks.models.mesh_brush_heads.GaussianBrushHead
   :members:

.. autoclass:: waxworks.models.mesh_surface.ClayStripsStroke
   :members:

.. autoclass:: waxworks.models.mesh_inward_shell.InwardShell
   :members:

.. autoclass:: waxworks.models.mesh_edge_flip.EdgeFlipResult
   :members:

.. autoclass:: waxworks.commands.mesh_surface.FlipMeshEdgesCommand
   :members:

Production units and layout
---------------------------

.. autoclass:: waxworks.production.units.ProductionUnit
   :members:

.. autoclass:: waxworks.production.units.PreviewLevel
   :members:

.. autoclass:: waxworks.production.units.LayoutClip
   :members:

.. autoclass:: waxworks.production.units.Layout
   :members:

.. autoclass:: waxworks.production.units.UnitProduction
   :members:

.. autoclass:: waxworks.production.unit_encoding.EncoderProgram
   :members:

.. autoclass:: waxworks.production.unit_encoding.MovieEncoder
   :members:

.. autoclass:: waxworks.production.unit_encoding.FFmpegEncoder
   :members:

.. autoclass:: waxworks.production.unit_encoding.PassCancelled
   :members:

.. autoclass:: waxworks.production.unit_preview.UnitRenderer
   :members:

.. autoclass:: waxworks.production.unit_preview.UnitPreview
   :members:

.. autoclass:: waxworks.actions.units.UnitActions
   :members:

.. autoclass:: waxworks.commands.units.UnitsCommand
   :members:
