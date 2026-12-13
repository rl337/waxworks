Runtime and checks
==================

Use Python 3.12; the checked-in .python-version records the tested patch release.

.. code-block:: bash

   python3.12 -m venv .venv
   source .venv/bin/activate
   python -m pip install -e '.[dev,docs]'
   ./run_checks.sh

Documentation is part of the same gate. Run only documentation checks with
``python -m waxworks.cli check documentation``. Outputs go to ``build/docs/html``.
No credentials, graphics application, model downloads, or inference server are
required. Dependency installation is a separate setup operation.

Waxworks generates meshes and authors scenes from scratch. Film and human-pose
extraction are outside the core; a future plugin would be evaluated separately.

Production sources
------------------

Keep private mesh and scene sources under ``local-assets/``. It has independent
Git history with only explicitly authorized private remotes; its contents never belong to the outer repository.
Use ``assets/`` for deliberately shared originals, ``examples/`` for demonstrations,
and ``tests/fixtures/`` for minimal test cases. Generated outputs go under the outer
``build/`` directory. Existing ``projects/`` work stays in place.

For a fresh checkout, run ``git init -b main local-assets`` explicitly. Use
``git -C local-assets status`` to inspect the private repository. It is not a
submodule; do not force-add it or inherit the outer GitHub remote. Local Git alone
is not an off-machine backup.

Operator commands
-----------------

Python operator tools use the pyiv-backed ``waxworks`` command tree::

   waxworks check all
   waxworks check documentation --source-only
   waxworks check distribution
   waxworks render-study --output build/render-study
   waxworks render-study --metal

``check`` commands require a source checkout. Distribution validation expects
artifacts already built under ``build/dist``. The old ``scripts/check_*.py`` and
``scripts/render_study.py`` launch paths remain compatibility aliases.
``run_checks.sh`` remains the shared CI pipeline, also reachable through
``waxworks check all``.

A checkout may additionally contain a private production command tree::

   waxworks production help

The production dispatcher fails explicitly when local production sources are
absent; no private creative assets are included in the package. It forwards
arguments and exit status to the local pyiv entry point. Compatibility commands
with legacy options accept those options after ``--``. Production jobs use their
own documented output paths, budgets and device requirements.
