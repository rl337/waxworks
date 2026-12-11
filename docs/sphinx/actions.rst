Actions and local recipes
=========================

.. _local-action-example:

Invoke a public action
----------------------

Actions currently mean the pyiv CLI commands and local MechaHarness recipe;
there is no separate HTTP action service. Commands parse inputs, obtain typed
services from WaxworksConfig, and report JSON/artifact paths or errors.

.. doctest::

   >>> import contextlib, io, json
   >>> from waxworks.cli import main
   >>> output = io.StringIO()
   >>> with contextlib.redirect_stdout(output):
   ...     status = main(["assets", "instantiate", "--asset-id", "waxworks.desk_lamp", "--param", "lit=true"])
   >>> status, json.loads(output.getvalue())["parameters"]["lit"]
   (0, True)

.. _guided-recipe-example:

Supply guidance locally
-----------------------

.. doctest::

   >>> from pathlib import Path
   >>> from tempfile import TemporaryDirectory
   >>> from mechaharness.durable_graph_generator import ScriptedDriver
   >>> from waxworks.di import WaxworksConfig, build_generator
   >>> with TemporaryDirectory() as directory:
   ...     generator = build_generator(WaxworksConfig(generator_store=Path(directory) / "runs.json"))
   ...     results = ScriptedDriver(generator).run("waxworks.parameterized_asset", {"asset_id": "waxworks.desk_lamp"}, responses=[{"request_id": "", "choice_id": "parametric_detail"}], expected_kinds=["advice_requested", "completed"])
   ...     print(results[-1].payload["manifest"]["schema"])
   waxworks.game_asset/1

WaxworksConfig binds the catalog and local work service through constructor
injection. Override get_asset_catalog for project-specific definitions. Default
inference calls fail explicitly; these recipes do not require a model provider.
The :doc:`cli` is generated from actual command help, including start/resume,
inspection, cancellation and asset actions.
