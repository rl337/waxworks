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
to the production’s own build directory. Record only explicit interchange payloads,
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

Public and private collections
------------------------------

Use one Python package per collection. Individual productions need no
``__init__.py``. A workspace with one public film and one private study
might contain these files::

   productions/__init__.py
   productions/rain_cave/production.json
   productions/rain_cave/project_config.py
   local-assets/productions/__init__.py
   local-assets/productions/new-study/production.json
   local-assets/productions/new-study/project_config.py
   build/productions/new-study/renders/
   build/productions/new-study/benchmarks/

The last two directories contain disposable results shared across source
locations. Keep authored inputs in the project. After a move, regenerate
missing caches from source. Never publish the private tree or make a public
project depend on it. Ignore local-assets in the public repository even
when the private collection has its own Git history.

The CLI alone adds collection roots to the Python path for the command and
its children, then restores the original environment. Pass collection roots,
not individual projects. Extra roots extend the defaults::

   waxworks --project-dir /studio/films --project-dir /studio/studies projects list
   waxworks projects status first-light

The loader keys collection packages by absolute path and resolves a project
by manifest ID. The directory name can differ from the ID. Keep IDs unique.
Inventory reads metadata. Status imports Python, so use trusted roots only.
Restart long-lived clients after editing module code.

From registered to renderable
-----------------------------

A manifest registers the project. Export a concrete ProjectConfig in
``project_config.py`` for pyiv injection. A minimal inspection binding is::

   from waxworks.di import ProjectConfig as BaseProjectConfig
   from waxworks.rendering.metal_renderer import MetalRenderer

   class ProjectConfig(BaseProjectConfig):
       def get_renderer_class(self):
           return MetalRenderer

The base extends WaxworksConfig. Return a concrete Renderer class, accept
the workspace keyword if overriding construction and call super().configure()
before adding bindings. Each job gets its own injector. Status checks that
the graph returns the same config instance. An injectable project can still
lack a timeline or a usable GPU. Inspect the timeline_renderer field and
any injection_error separately.

For production frames override get_timeline_renderer_class() to return a
concrete TimelineRenderer. Give it the manifest project_id
and an injected ProductionManager. Its command() returns the worker path
and invariant settings. The worker accepts --output, --selected-frames and
--benchmark. Prepare one FrameScene and pass it to FrameActions.render.
Keep scheduling out of the frame callback. A watcher also needs a trusted
worker path. See the three public project_config.py files for examples.

Run the same selection twice to check parity::

   waxworks render riverbed-resonance --frames 24,0 --watcher
   waxworks render riverbed-resonance --frames 24,0 --watcher --benchmark

Frame indices must be distinct and in range. Order is preserved. Drop
--watcher to run directly. Under each job's timeline directory compare
frames.jsonl and the selected mode in render.json or benchmark.json.
Benchmarking warms up once and measures four passes. Only projects with
controls compare alternative implementations. These samples skip encoding.

First Light illustrates the distinction between inspection and production.
Its inspection binding uses Metal, while frame zero uses the NumPy masthead
worker with reusable photon maps. A new backend tuning benefits only the
worker paths that actually invoke it. See :doc:`renderer-optimizations`
and :doc:`renderer-robustness` before enabling a new default.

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

The Reed Bed Spark worker sends status at startup, every 60 seconds and
when returning the result. Five minutes without a valid ping cancels the
job and closes the remote lease. A slow frame may span several pings.
Provisioning and SSH connection checks retain separate safety limits.

In preview/status.json, completed_frames and batch_frames refer to the
current batch. The last_frame value is the absolute frame number.
Reed Bed reports playable frame coverage in ``covered``, validated EXR counts
in ``counts`` and scene-linear counts in ``linear``. The worker fills seconds
containing uncovered frames at 480p first. It then completes 480p, 1080p
and 2160p archives in order. It retains the same batch limits and one-second
MP4 derivatives. EXR files contain ZIP-compressed RGB half floats. Older storm and transition
frames tagged ``sdr-derived`` cannot recover clipped highlights. Resident
CUDA archive jobs now request a floating-point sky and blend the transition
plate and loop in linear RGB. The legacy display path remains available.
Check the source tag on each frame before HDR delivery.

Silent picture delivery
~~~~~~~~~~~~~~~~~~~~~~~

Run ``python scripts/reed_master.py audit youtube --hdr`` to list coverage
and blocked ranges without rendering. Use ``encode`` in place of ``audit``
to produce a checked picture and a JSON receipt under the revision's
``masters`` directory. With ``--proof``, current lower-resolution EXRs are
accepted for review. HDR always requires scene-linear sources.
See the Reed Bed export plan for edits, grade controls and review criteria.

Install the repository inspection dependencies in scripts/gallery-requirements.txt
on the watcher host. After verifying the previous revision uses the same timeline
and picture, run ``python scripts/reed_idle.py register --legacy-key KEY``.
Optionally append ``--stills 397 730`` to register specific six-digit PNGs in
the production quality directory. Registration replaces the current fallback
list. It leaves the originals in place. Recheck compatibility after a revision
change. The old clips supply coverage only while their checksums match.

Use ``python scripts/reed_idle.py assemble 0 --stop 48 --height 480`` for an
SDR review of frames 0 through 47. Omit the range for the full timeline.
The assembler selects the highest available EXR per frame, then a registered
still or clip. A lower-right badge identifies the source resolution and
format on each frame. UPSCALED indicates a smaller source than the review.
STALE indicates an invalidated fallback. The badge is applied only to the
assembled review. Missing frames stop the export. This is a silent review,
with no production mastering or publication step.

If seconds_without_progress keeps rising while updated advances,
the worker is alive but may be stuck. Pause the queue to interrupt it.
A failed attempt reports backoff and the watcher records a failure before
picking up the next queued request.

Revising Reed Bed previews
~~~~~~~~~~~~~~~~~~~~~~~~~~

Mark a half-open range within the current source fingerprint. Run one of
these commands from the checkout that owns the watcher.

.. code-block:: shell

   python scripts/reed_idle.py dirty --frames 3800:3900
   python scripts/reed_idle.py dirty --seconds 128:142
   python scripts/reed_idle.py dirty --all --height 2160

Omitting height targets all tiers. An isolated height targets the whole film.
Playback retains old images until there is a current replacement. The
assembler prefers a current 480p frame to an obsolete 4K frame. The queue
first fills uncovered seconds. At each resolution it then refreshes dirty
frames before ordinary upgrades. Requests are rounded out to full seconds
for rendering. A revision made in flight blocks publication of the affected
second. Other seconds in that batch can still be accepted.

Submit a foreground watcher job named ``reed-draft`` with arguments such as
``--mode spark-preview --seconds 142 143 144 --height 2160``. Height defaults
to 480. The same checks and receipts apply to foreground and idle batches.
A current higher tier can satisfy a lower tier through resizing at assembly
time. The physical file counts therefore need not reach the full frame count
at every tier. The ``dirty`` counts report outstanding invalidations.
Reference comparisons, Spark segment trials and alternate camera studies
stay separate. Changes to the source fingerprint still select a new cache.
No automatic object-based invalidation is inferred.

Portable production paths
-------------------------

Use $project for a registered source directory and $build for its disposable
output directory. Both derive from the configured absolute workspace. Stable
IDs keep outputs under build/productions even when the source directory moves.
Existing unprefixed paths remain relative to their declared role.

.. code-block:: console

   waxworks projects build-path reed-bed '$build/preview/status.json'

Quote literal tokens in the shell. Source roles accept $project/README.md
and reject $build inputs. Artifact recording with --storage build takes a
production-relative name such as $build/cues.json. Older callers that passed
productions/ID/cues.json must remove the productions/ID prefix. Never persist
an absolute local filename as a provenance key. Existing receipts stay intact.

The project status command reports preview_capable when a timeline supplies
a preview adapter. It does not open a device. A film normally inherits its
frame count from duration_seconds times frame_rate, which must give a whole
number of frames. A still has one frame. A study can supply its own bounds.
