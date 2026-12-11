# Peer persona survey

Inspected on 2026-12-11. Discovery covered every visible sibling directory of
Waxworks: persona-named files plus persona references in Markdown/JSON/YAML,
excluding secrets, VCS internals, virtual environments, generated/build trees,
and dependency caches. Relevant catalogues and representative stories were read.
This is a scoped persona survey, not a claim to have read every file in every repo.
A “no candidate” result means none found in that discovery scope.

## Coverage

| Peer directory | Finding / decision |
| --- | --- |
| `3dprint` | No persona reference or candidate catalogue found in the scanned source/documentation scope. |
| `ai_lesson_code` | No persona reference or candidate catalogue found in the scanned source/documentation scope. |
| `biscuitbox` | Confirmed shared stable IDs and multimedia adaptations; retained identity/role separation. |
| `blender` | Generic foundry-operator stories; no distinct named cast to reuse. |
| `boulderroll` | Narrative/game characters; not treated as modelling-tool acceptance users. |
| `boulderroll-wt-me03-npc03` | Alternate Boulder Roll worktree; same narrative cast, not a separate persona source. |
| `chess` | No persona reference or candidate catalogue found in the scanned source/documentation scope. |
| `coinmageddon` | No persona reference or candidate catalogue found in the scanned source/documentation scope. |
| `efficio` | No persona reference or candidate catalogue found in the scanned source/documentation scope. |
| `finder-of-lost-keys` | Selected five creative-production identities; strong modelling/look/motion/library/review coverage. |
| `home_network` | No persona reference or candidate catalogue found in the scanned source/documentation scope. |
| `interview_prep` | No persona reference or candidate catalogue found in the scanned source/documentation scope. |
| `june` | Related project lineage and operational requirements; Enid’s inspected profile comes from Weirdness. |
| `laya-mlx` | No persona reference or candidate catalogue found in the scanned source/documentation scope. |
| `mechaharness` | Selected Fangore; Nubble overlaps Pete, Taloneth remains a potential specialist for future model evaluation. |
| `neostudio` | Compared named cast and unnamed production/editor/motion-curator roles. Motion review informs needs; unnamed roles were not renamed. |
| `palebluedot` | NPC roster and generic game-asset stories; fictional job titles alone do not establish production-tool users. |
| `prep` | No persona reference or candidate catalogue found in the scanned source/documentation scope. |
| `project-template` | Generic story-authoring skills, no named project cast. |
| `pyiv` | No persona reference or candidate catalogue found in the scanned source/documentation scope. |
| `rl337.github.io` | Publishing/editorial content, no distinct acceptance cast found. |
| `session` | Media-store workflow skills, no distinct named acceptance cast found in discovery. |
| `socials` | Editorial/author guidance; Wayne continuity inspected through Unchartable/BiscuitBox, not selected. |
| `spiro` | Confirmed Pete’s original ordinary-hardware/schedule perspective. |
| `submediant` | Selected Wiggle Mouse and Pete adaptations; compared its shared creator/developer/evaluator cast. |
| `submediant-agent` | Alternate project worktree with generic operator stories, no additional distinct cast. |
| `taicho` | Player/ops role stories rather than named production personas. |
| `thora` | Story-world cast; not repurposed as software/production acceptance personas. |
| `trouble` | Reader/operator stories and external article corpus; article subjects are not project personas. |
| `uberdashboard` | Product/design content, no distinct named acceptance cast found. |
| `uncharted` | Compared Unchartable’s author/reviewer/developer cast. Wayne/Jill/Preek add no essential initial coverage. |
| `wasmapp` | No persona reference or candidate catalogue found in the scanned source/documentation scope. |
| `weirdness` | Selected Enid for development planning. Its Quinn is a different identity from Quinn Avery. |
| `wiggletoken` | Confirmed original creator identity; wallet/marketplace motivations are not imported. |

## Selection rationale

FOLK supplies the specialised creative-production roles absent from the generic
MechaHarness trio. Wiggle Mouse supplies original creative intent, Pete supplies
local production constraints, Fangore supplies library integration, and Enid
supplies development planning. Keep this nine-person cast until a new story
reveals a distinct unmet perspective; do not add a name merely to fill a slot.

Taloneth is a good later candidate if learned-model evaluation becomes a separate
product workflow. Wayne could support a future teaching/examples experience.
Alice/Bob/Jill/Preek are useful audience/learning/review identities, but their
current needs overlap this initial production-focused cast. They are not active
Waxworks story owners. Narrative characters from Thora, Boulder Roll, and Pale
Blue Dot were not borrowed merely because they have names and occupations.

## Source snapshots

SHA-256 identifies the local working-tree contents actually read, including
uncommitted edits. These paths are relative to the common development directory.
They are provenance, not dependencies for opening the Waxworks docs.

| Source | SHA-256 |
| --- | --- |
| `finder-of-lost-keys/production/foundations/user-stories.md` | `73e320d86e5bd2914728f3a13837ad7d71285df846887ffaaa262ff11eb46b40` |
| `submediant/docs/personas.md` | `9407477c1e90e79429a0d277fa654ba210170d5b8cd24ec1982936fbde6fa48d` |
| `spiro/spiro/docs/personas.md` | `9ecaf4ca7eadcd3fd00d8f3e69e1ca45ddd1d17bfeb644c495d2d5d6f4924fc0` |
| `mechaharness/tests/fixtures/models/personas.json` | `eede8b116391fc1b8ddb14c288ad6acab913ea391c7f99bf203a6d531d851380` |
| `weirdness/docs/personas.md` | `411060863cfe6ab66c739d8696e0074964232015cd0b87a92b26f61b8d2ea0d3` |
| `biscuitbox/biscuitbox/docs/personas.md` | `d4cb6177eaa618d9a42d61f1a6dbb7b62aa348825aa7bf3beb4c680f08eaeb2b` |
| `uncharted/docs/stories/personas.md` | `03e1e71e72f64cb0f90ff5e8d668efa5d302dc0b13712c66391a9206cc5fb1fe` |
| `wiggletoken/docs/product/01-personas.md` | `1d4ee6ee5ea6b49f337ee177dcc230912f091771750c81a788b3526edd64a3b4` |
| `neostudio/packages/media_pipeline/tests/stories/personas.json` | `e8502bbbfce61af96d24c04daef46e737a35ccab5545486e3ef9f26f4134a7a3` |
| `neostudio/packages/motion_reference/tests/stories/personas.json` | `9f6d7f782fb39e8e928ddf905edf94ba611f828874fb2d828430c5c8c6f1cd0d` |

Selected profiles and story assignments: [Waxworks personas](../personas.md).
