# Public documentation and publication

Waxworks and Submediant are visual/audio sibling projects. Their public documentation
uses Sphinx autodoc, Napoleon, doctest, Alabaster and GitHub Pages. This adopts the
Submediant publication method without importing its audio runtime or private content.

- **DOC-01:** The canonical site URL must be `https://rl337.org/waxworks/`.
  Published page and API anchors in `tests/fixtures/documentation-urls.json` must
  remain valid. Breaking changes require an explicit migration decision.
- **DOC-02:** Third-party API and action contracts must have source docstrings
  readable with `python -m pydoc`. Document inputs, outputs, exceptions, units,
  coordinates, timing, side effects and provisioning requirements where applicable.
  Keep typed meta objects and constructor injection intact.
- **DOC-03:** Public behavior must have deterministic executable examples.
  Examples must exercise actual Waxworks interfaces and observable output;
  never silently skip unavailable dependencies or replace outcomes with mocks.
  Future plugin integrations must be labelled separately from tested core behavior.
- **DOC-04:** The curated API inventory must cover all `waxworks.assets` exports
  and the explicitly supported integration/action surface. New supported contracts
  must update `documentation-api.json`, the Sphinx reference and URL inventory.
  Public methods of inventoried classes must have their own docstrings.
  Internal helpers are not automatically supported third-party contracts.
- **DOC-05:** `./run_checks.sh` must run all discovered source docstring examples,
  guide doctests, the downloadable mesh example and its artifact assertions,
  warning-free HTML builds, and local URL/fragment checks. CLI documentation must
  derive from the real parser, including nested commands.
- **DOC-06:** PRs to main must run the same full gate and upload documentation
  previews. Only successful main builds in `rl337/waxworks` may publish Pages.
  Deployment must depend on verification and use scoped Pages/OIDC permissions.
  No deployment is implied by local validation; configure repository Pages to
  GitHub Actions for initial publication.
- **DOC-07:** Only curated `docs/sphinx/` content may be published. Keep personal
  creative sources, credentials, bulk generated media and private requirements out.
  Explicitly selected production stills and end-card assets may be promoted into
  the curated public tree with credits and provenance.
- **DOC-08:** Cross-project guides must distinguish working integrations from plans.
  Future Submediant exchanges must specify asset IDs, provenance, units, coordinate
  frames, frame/sample rates, duration and timing origins with executable examples.
  There is currently no implemented Waxworks/Submediant adapter.

- **DOC-09:** Each official production must have a production card with a stable
  numbered permalink, title, synopsis, production notes, actual example stills
  with timestamps, experiments and outcomes, and render/audio editions.
  Keep credits and licensing in asset provenance; a public credits or video
  end-card section is not required. Video assembly remains separate from the card.
  Preserve the permalink across title and edition changes. Register it in the URL
  inventory. QR assets must encode that canonical HTTPS address, retain their
  quiet zone, and remain separate from the project logo. Check the live page and
  scan the final encoded video frame before distributing a QR-bearing edition.
  Do not imply that a local build has deployed the page or published the film.

## Verification and evidence

Install `.[dev,docs]`, run `./run_checks.sh`, and inspect `build/docs/html/index.html`.
`scripts/check_documentation.py` is the documentation gate; `--source-only` is a
local diagnostic and cannot authorize publication. Dependencies must be installed
before the offline checks. No graphics application or network inference is used.
Visual quality and a live Pages deployment are separate
acceptance steps; passing doctests is not evidence for those outcomes.
