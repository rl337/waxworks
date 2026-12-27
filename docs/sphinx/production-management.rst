Production source management
============================

Use ``waxworks projects`` to create, inspect, validate and move maintained
production sources. These commands work without the private rendering pipeline.
``waxworks production`` remains the separate entry point for local render jobs.

Recommended workspace layout
----------------------------

We recommend using Waxworks' default collections under your workspace.
Keep shared sources in ``productions/`` and private sources in
``local-assets/productions/``. Exclude ``local-assets/`` from the public Git
repository. You can version it independently in a private repository.
A public-only checkout works without creating the private directory.

The CLI searches both directories when present. Repeat ``--project-dir``
before the command to add trusted collections alongside those defaults.
Use a unique production ID across all collections.

.. code-block:: console

   waxworks projects list
   waxworks --project-dir /path/to/another/collection projects list

Each production has a permanent ID and a
``production.json`` manifest. Titles, source directory names and Production Card
URLs are separate, so moving a source does not break its published permalink.

.. list-table:: Standard source package
   :header-rows: 1

   * - Path
     - Maintained content
   * - production.json / README.md
     - Identity, dependencies, licences and reproduction notes
   * - project_config.py
     - ProjectConfig class and renderer bindings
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

Dependencies use stable production IDs or explicit workspace/private scopes.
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
``productions/001_tasklight/`` directory. Its latest masthead uses
Riverbed Resonance's Lowbank tin. Its active paths now resolve production IDs
and declared dependencies rather than assuming sibling directory names.

**Riverbed Resonance** (``riverbed-resonance``) is public in
``productions/rain_cave/``. Active scripts resolve the workspace and
production ID; archived editions retain historical paths. Copied-source checks cover
renamed private paths and public-root depth, without a GPU rerender. Both real
productions now validate publicly without warnings or private dependencies. Original
labels and frozen v1 scene/score sources are included. Rebuild audio from Submediant sources into
``build/productions/riverbed-resonance/handoff-v5-camera/master.wav`` before playback or muxing.
``delivery-history.json`` is provenance only, never a required cache. Strict validation treats warnings
as failures.

The public ``scenes/`` directories contain briefs and review notes, not duplicate
working productions. Production Cards are curated documentation, separate from
source visibility. Publication was separately authorized and applied through the
project move actions; registration alone never publishes a production.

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

Artifact exchange with Submediant
---------------------------------

Waxworks reads and writes the neutral ``production.handoff/1`` contract. Each
artifact key contains producer, project, edition, artifact ID and SHA-256.
Changed bytes require a new edition. Ancestors describe provenance; only selected
root payloads are verified and copied. Old intact editions remain valid.

Verify a handoff before consuming its exact displayed digest::

   waxworks projects handoff verify --handoff /path/bundle/handoff.json --producer-root /path/bundle
   waxworks projects handoff consume riverbed-resonance --handoff /path/bundle/handoff.json --producer-root /path/bundle --expect-digest DIGEST
   waxworks projects handoff inspect riverbed-resonance
   waxworks projects validate riverbed-resonance

For roots marked ``build``, provide ``--producer-build-root`` explicitly. No
command searches sibling checkouts or executes producer scripts. Consumption and
recording require private working sources. Files are stored in immutable receipt
directories under ``editions/exchanges``; a completed directory becomes visible
atomically. An interrupted process may leave an unaccepted ``.handoff-*`` staging
directory; inspect it before manual removal. Source moves preserve receipts.
Publication snapshots are a separate, future operation.

Record an authored camera interchange payload and export it::

   waxworks projects artifact riverbed-resonance camera source/camera.json --edition scene-v2 --role camera --format waxworks.camera/1 --parents '[{"producer":"submediant","project":"music","edition":"score-v1","id":"score","sha256":"REPLACE_WITH_VERIFIED_PARENT_HASH"}]' --clock '{"timeline":"film","rate":[24,1],"origin":0,"frames":5184,"offset":[0,1]}'
   waxworks projects handoff export riverbed-resonance --artifact scene-v2/camera --output build/riverbed-scene-v2

Replace example paths and parent keys with actual inspected artifacts. Parents
must already be present in verified receipts. ``--clock``, ``--space`` and
``--parents`` accept inline JSON. ``--storage build`` selects a source path relative
to the checkout's build directory. Record only explicit interchange payloads,
not entire render directories or downloaded references. Recording intentionally
keeps a source snapshot even when the selected input was generated under build.

An exported directory includes ``handoff.json`` and its selected payloads. Pass
that exported directory as the consumer's producer root. Repeated exports to new
directories have identical descriptor bytes. Existing destinations are rejected.

Clocks use exact rational rates and signed offsets, with
``t = offset + (frame - origin) / rate`` in seconds. The extent is half-open.
Parents must cover the output interval; ``--coverage-policy overlap`` explicitly
permits partial overlap but never disjoint intervals or different timelines.
Spatial mappings are finite invertible affine row-major 4×4 matrices multiplying
column vectors into metres/right-handed Z-up. Directions exclude translation.
These declarations are contracts, not a measurement of audiovisual correctness.

All operations use ``ProjectActions`` and an injected ``ProductionHandoffs``
service; override ``WaxworksConfig.get_production_handoffs_class`` to replace the
service. Invalid data raises ``ValueError``; filesystem failures raise ``OSError``.
Limits are 8 MB metadata, 4 GiB payloads per exchange, 128 roots, 1024 graph nodes
and 64 ancestor levels. Git and deployment remain manual.

.. doctest::

   >>> from waxworks.production.handoff_model import ArtifactClock
   >>> clock = ArtifactClock('riverbed', (24, 1), 1, 5184)
   >>> clock.seconds(25)
   Fraction(1, 1)
   >>> clock.interval
   (Fraction(0, 1), Fraction(216, 1))

Shared disposable build paths
-----------------------------

Use ``waxworks projects build-path ID [relative]`` or ``ProjectActions.build_path``
to resolve ``build/productions/<stable-id>/``. Resolution creates nothing; source
visibility and directory moves do not change this shared workspace output path.
Missing build outputs do not affect strict source validation. Build-scoped source
dependencies are rejected. Cache reuse requires matching inputs/options/tools;
rebuilding is the owning renderer/build recipe's responsibility.

Retain required imported payloads in production sources, even if another project
generated them. An optional manifest ``inputs`` list declares relative ``path``,
``role`` and ``sha256``; missing, corrupted or linked files fail validation. A
verified handoff receipt provides the same byte-integrity boundary. Build paths
are not substitutes for these source inputs. Validation never renders or downloads.

Active previews
---------------

Use ``waxworks projects init my-film --kind film --title "My film" --author Mina``
for a new active film. The default kind is study. Studies, stills and older
manifests without an explicit flag start inactive. Completion and archival
suppress previews even when the stored flag is true.

.. code-block:: console

   waxworks projects list --active
   waxworks projects activate my-film
   waxworks projects deactivate my-film

These commands edit or inspect production.json. Deactivation preserves previews.
The user-started watcher must also be enabled with
``python scripts/reed_idle.py enable``. Use ``status`` to inspect the last
selection or ``pause`` to suspend all background previews. Only activate trusted
projects. The worker loads Python bindings from active public and private sources.
Each timeline can supply an idle_preview adapter. Missing support is reported
in the queue status. At each batch boundary the worker rotates between projects
with missing 480p frames before filling 1080p gaps. Foreground work takes priority.
