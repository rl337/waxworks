Actions and local recipes
=========================

.. _local-action-example:

Invoke a public action
----------------------

Application actions in ``waxworks.actions`` are shared by pyiv CLI adapters and
story acceptance tests. They consume constructor-injected services and return
values or domain errors; no argparse namespace or captured terminal output is
needed. CLI commands parse inputs and format those same results. There is no
HTTP action service or string-based operation dispatcher.

.. doctest::

   >>> from waxworks.di import WaxworksConfig, build_injector
   >>> from waxworks.actions import AssetActions
   >>> actions = build_injector(WaxworksConfig()).inject(AssetActions)
   >>> manifest = actions.instantiate({"asset_id": "waxworks.desk_lamp", "parameters": {"lit": True}})
   >>> manifest["parameters"]["lit"]
   True

.. _guided-recipe-example:

Supply guidance locally
-----------------------

.. doctest::

   >>> from pathlib import Path
   >>> from tempfile import TemporaryDirectory
   >>> from waxworks.actions import GeneratorActions
   >>> with TemporaryDirectory() as directory:
   ...     config = WaxworksConfig(generator_store=Path(directory) / "runs.json")
   ...     actions = build_injector(config).inject(GeneratorActions)
   ...     pending = actions.start("waxworks.parameterized_asset", {"asset_id": "waxworks.desk_lamp"})
   ...     completed = actions.resume(pending.run_id, expected_sequence=pending.sequence, request_id=pending.request_id, choice_id="parametric_detail")
   ...     print(completed.payload["manifest"]["schema"])
   waxworks.game_asset/1

WaxworksConfig binds the catalog and local work service through constructor
injection. Override get_asset_catalog for project-specific definitions. Default
inference calls fail explicitly; these recipes do not require a model provider.
The :doc:`cli` is generated from actual command help, including start/resume,
inspection, cancellation and asset actions.

Story acceptance and unit checks
--------------------------------

``tests/test_action_acceptance.py`` exercises real asset/scene construction,
private production moves and reference caches, durable guidance across hosts,
pack/preview artifacts, weather, bounded rendering, frame recovery and galleries.
``tests/test_action_adapters.py`` checks shared Config substitution and prevents
CLI commands from injecting services directly. Direct-service tests remain
unit/component checks, not complete story acceptance.

``docs/requirements/action-coverage.json`` maps public action operations to stories
and evidence. Planned source revision, derivative lineage, motion editing and
structured acceptance reports remain explicitly unimplemented. No placeholder
actions claim these features. Hardware, browser and final-film review remain
separate from headless action acceptance.

Frame sessions retain the existing exclusive-writer-lock obligation: the caller
holds the lock and supplies codec validation. Actions record real frame bytes and
receipts; they do not synthesize completion or silently adopt legacy output.

Run ``python -m pytest -m acceptance`` for the action story walks and
``python -m pytest -m cli_adapter`` for focused adapter checks. The full
``waxworks check all`` gate includes these and the service/component tests.
