# Public production sources

This is the managed public source root. Private counterparts live under
`local-assets/productions/`. Create a production with `waxworks projects init`,
inspect with `projects list/show`, and check it with `projects validate`.

Each production has a stable ID and a `production.json` manifest, `README.md`,
and source, assets, notes, scores and editions directories. Rendered outputs stay
under outer `build/productions/<id>/`. Production Cards are separately curated
under `docs/sphinx/productions/`; source relocation does not change their URLs.

`waxworks projects move ID --to public` previews a relocation. `--apply` moves
files only after validation. Review rights and dependencies first. Git staging,
commits, pushes and deployment remain manual. Moving something private does not
remove it from public Git history or a previously deployed website.

Public productions:

- `001_tasklight/` — First Light, with original apothecary labels.
- `rain_cave/` — Riverbed Resonance, with source score editions and render records.

Both retain legacy layouts and stable IDs. Public `scenes/` folders contain
historical briefs. Generated outputs stay in the shared workspace build root; rebuild Riverbed audio
from the Submediant project sources before playback or movie assembly. `delivery-history.json` is only
historical provenance.
See `docs/reference/production-structure.md` for the source inventory.
