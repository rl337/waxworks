# Explicit plane Scrape paths

Status: implemented narrow adapter, MESH-38, modeller_builds_primitive_blockout
criterion61. Production continuity and likeness remain separate evidence.

A locally sampled Scrape path can choose several different planes across an
overlapping region. Each dab can reduce its own residual while the resulting
surface develops competing recesses. The local brush behavior is intentional;
an authored regional plane requires a different composition contract.

Add immutable `PlaneScrapeBrush` alongside `ScrapeBrush`. Its caller-supplied
`MeshPlane` is captured in the input mesh's evaluated metre coordinate frame and
remains fixed across all dabs. The oriented plane normal supplies removal and
facing influence. Conflicting optional dab normals reject. Existing
`ScrapeStroke`, injected actions, path budgets, atomic failures, protection and
serialization implement execution; no new numerical solver or geometry engine.
Receipts identify an explicit target instead of claiming geometric sampling.

Plane authorship, intended region and preservation of curved surroundings belong
to the modelling intention. Finite radial coverage can leave residual heights;
this brush does not promise exact planarity or continuous attachment on arbitrary
geometry. Keep local sampling, existing defaults and legacy recipes unchanged.
Independent original cap/bank fixtures, action/stroke equivalence, coordinate
transforms, immutable capture, CLI/replay, cancellation and later-dab rejection
qualify the adapter. Private tutorial fixtures separately evaluate continuity.

The observed tutorial UI is Blender2.80.74. This native composition does not
claim that version's plane estimator, dynamic topology or brush response parity.
