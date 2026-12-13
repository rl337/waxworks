Production source management
============================

Use ``waxworks projects`` to create, inspect, validate and move maintained
production sources. These commands work without the private rendering pipeline.
``waxworks production`` remains the separate entry point for local render jobs.

Public sources live in ``productions/``; private sources live in
``local-assets/productions/``. Each production has a permanent ID and a
``production.json`` manifest. Titles, source directory names and Production Card
URLs are separate, so moving a source does not break its published permalink.

.. list-table:: Standard source package
   :header-rows: 1

   * - Path
     - Maintained content
   * - production.json / README.md
     - Identity, dependencies, licences and reproduction notes
   * - source/
     - Scene, camera, animation and production-specific code
   * - assets/
     - Local meshes, materials, labels and attribution
   * - notes/
     - Experiments, research and review records
   * - scores/
     - Score/composition inputs and synthesis provenance
   * - editions/
     - Pinned configuration and source records

Render outputs stay under ``build/productions/<id>/<run>/``. Existing productions
can retain their historical output locations and explicitly declared legacy paths.
No build script is executed during discovery or validation.

Starting a production
---------------------

Initialize every new film, still, scene or production study with
``waxworks projects init`` before authoring sources, then validate its scaffold.
The default is private. Use ``--visibility public`` only when the user explicitly
requests public sources for that production. A planned public demo, documentation
image or release does not change this default. Continue existing registered
productions without reinitializing them; legacy registration preserves their paths.
Git work remains manual.

Commands
--------

::

   waxworks projects list
   waxworks projects show first-light
   waxworks projects validate riverbed-resonance
   waxworks projects validate --strict
   waxworks projects init new-study --title "New Study" --author "Richard Lee"
   waxworks projects move new-study --to public
   waxworks projects move new-study --to public --apply

``move`` previews the complete inventory, content digest and blockers by default.
Use ``--expect-digest`` with the digest from a reviewed preview to reject intervening
edits. Apply performs a validated same-filesystem rename, preserving source bytes.
It refuses collisions, symlinks, nested Git metadata, credentials, generated caches,
unreviewed public redistribution and declared portability blockers. Stop processes
writing the source tree before moving; the lock coordinates management commands.

Dependencies use stable production IDs or explicit workspace/private/build scopes.
Move dependencies separately and first when making a production public. Public
productions cannot retain private source dependencies. A public dependent also
blocks moving its input private until that dependent is moved or updated.

**Git remains manual.** These tools do not initialize repositories, modify ignore
rules, stage, commit, push or deploy Pages. Moving a source private does not remove
it from Git history or withdraw a previously published page. Validation checks
metadata and declared paths, not arbitrary Python portability or legal rights.

Existing productions
--------------------

**First Light** (``first-light``) is registered in its existing
``local-assets/productions/001_tasklight/`` directory. Its latest masthead uses
Riverbed Resonance's Lowbank tin. Its active paths now resolve production IDs
and declared dependencies rather than assuming sibling directory names.

**Riverbed Resonance** (``riverbed-resonance``) remains in
``local-assets/productions/rain_cave/``. Active scripts resolve the workspace and
production ID; archived editions retain historical paths. Copied-source checks cover
renamed private paths and public-root depth, without a GPU rerender. Private
dependencies and source caches still block a public move. Strict validation treats
warnings as failures.

The public ``scenes/`` directories contain briefs and review notes, not duplicate
working productions. Production Cards are curated documentation, separate from
source visibility. Neither real production is moved or published by registration.

Python example
--------------

The manager receives its workspace through constructor injection. A host can
rebind ``WaxworksConfig.get_production_workspace`` and
``get_production_manager_class``; the same CLI uses those bindings.

.. doctest::

   >>> from pathlib import Path
   >>> from tempfile import TemporaryDirectory
   >>> from waxworks.production.project import ProductionWorkspace
   >>> from waxworks.production.manager import ProductionManager
   >>> temporary = TemporaryDirectory()
   >>> manager = ProductionManager(ProductionWorkspace(Path(temporary.name)))
   >>> production = manager.create('demo', 'Demo', 'Example Artist')
   >>> production['visibility']
   'private'
   >>> manager.validate('demo')['valid']
   True
   >>> plan = manager.move('demo', 'public')
   >>> plan['applied'], plan['can_move']
   (False, True)
   >>> moved = manager.move('demo', 'public', apply=True, expected_digest=plan['digest'])
   >>> moved['applied'], manager.get('demo')['id']
   (True, 'demo')
   >>> manager.source('demo', 'README.md').is_file()
   True
   >>> temporary.cleanup()

Reference media
---------------

Keep downloaded modelling references out of both public and private source
repositories. Record them in ``production.json`` as ``references`` entries with
``id``, ``permalink`` and ``purpose``. Optional ``download_url`` identifies the
file; ``cache_path`` is relative to outer ``build/`` and must begin with
``references/<production-id>/``. Missing downloads are allowed and validation
never fetches them. Original authored assets and score inputs remain sources.

Resolve active source paths with ``ProductionManager.source`` and declared inputs
with ``ProductionManager.dependency`` so directory renames and visibility changes
do not require hardcoded source paths. Archived provenance retains its old paths.
