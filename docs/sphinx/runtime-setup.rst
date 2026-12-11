Runtime and checks
==================

Use Python 3.12; the checked-in .python-version records the tested patch release.

.. code-block:: bash

   python3.12 -m venv .venv
   source .venv/bin/activate
   python -m pip install -e '.[dev,docs]'
   ./run_checks.sh

Documentation is part of the same gate. Run only documentation checks with
``python scripts/check_documentation.py``. Outputs go to ``build/docs/html``.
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
