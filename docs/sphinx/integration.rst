Working with Submediant
=======================

Waxworks supplies visual definitions and geometry; Submediant supplies audio
production. They remain separately installable libraries. No combined playback,
foley synchronization, or production adapter is implemented yet.

For a future handoff, retain stable asset/source IDs, units, coordinate conventions,
frame rate, frame origin and event time. Audio sample rate and sample/frame mapping
must be explicit. Authored source material and generated derivatives stay distinct.
Document a concrete versioned interchange contract and test real output from both
libraries before advertising compatibility. Do not infer audio behavior from
visual geometry or treat a preview as a physical/acoustic simulation.
