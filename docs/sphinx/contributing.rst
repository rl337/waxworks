Documentation development
=========================

Python docstrings are the API source of truth and work with stdlib pydoc::

   python -m pydoc waxworks.assets
   python -m pydoc waxworks.di

Describe parameters, return values, units, errors, side effects and local-file
requirements. Include deterministic ``>>>`` examples near the owning code. Keep
public workflows executable in the guides; use literalinclude for full programs
so published examples and tested source cannot drift.

The checker discovers all package modules for source doctests, builds HTML with
warnings as errors, runs Sphinx doctests, checks public exports and command classes,
executes downloadable examples, and checks retained URL targets and local links.
Tests do not claim real-model or visual acceptance where no such run occurred.

Public contracts are enumerated in api.rst; unsupported internal helpers are not
compatibility promises. Add returned/supporting types when exposing new APIs.
Preserve entries in tests/fixtures/documentation-urls.json when moving pages.
Stable URLs show the latest documentation, not immutable historical behavior.

See the repository's docs/requirements/documentation.md and project-docs workflow.

Execution standards
-------------------

Use Python for public APIs, domain models and reference implementations. Native C
kernels require measured Python bottlenecks. Future production rendering should
use hardware acceleration behind typed constructor-injected interfaces, allowing
the same scenes to run through Python reference and GPU implementations. Compare
quality and synchronized end-to-end latency; missing devices and fallback must
be explicit. General rendering backends are still planned.

Licensing
---------

Software and software documentation are MIT licensed. Original Waxworks creative
assets use `CC BY 4.0 <https://creativecommons.org/licenses/by/4.0/>`_. Preserve
per-asset attribution and third-party terms. This does not license independent
users' creations or authorize publication of private assets.
