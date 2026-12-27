# Blender behavior as the modelling tie-breaker

Status: accepted and active decision policy; per-operation correspondence needs
its own qualification. Requirement: MESH-25. Story: modeller_builds_primitive_blockout,
persona harlan_jessop, criterion26.

The user requests Blender behavior when otherwise equal, mutually exclusive
modelling choices remain. Adopt the priority defined in MESH-25 rather than
inventing a different selection, topology, crease or attribute rule by default.

Use a declared coherent reference version for each operation, including a
lesson's demonstrated version when following it. Do not combine incompatible
semantics from multiple releases or infer an unsupported behavior from its name.
Compare explicit inputs, units/frame, transforms, settings and results. Record
intentional deviations and their concrete reason in the affected contract or
implementation notes; routine choices need no separate ADR.

The policy guides new decisions and explicit revisions. It does not rewrite
existing delivered defaults, the user's named-set rules, metre/Z-up conventions,
source ownership, functional API or injection/evaluation boundaries. Matching
semantics does not introduce Blender integration, UI cloning or code copying.
Preserve unknown/unsupported status and operation-specific acceptance evidence.

Examples include choices in extrusion/loop-cut topology, crease interpolation,
selection participation and modifier ordering, where explicit requirements have
not already selected the behavior. Screenshots can clarify intent but do not
certify exact topology or attribute correspondence. Full Blender investigation
is unnecessary when the requirements already determine the choice.

The architect reviewed scope, reference-version consistency, nonmigration and
fixture semantics. Repository checks validate policy/story/workflow consistency;
no new runtime operator or universal compatibility suite is introduced here.
