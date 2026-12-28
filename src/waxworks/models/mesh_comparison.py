"""Explicit mesh comparison goals and assessment of typed external evidence.

These immutable objects assess declarations from named measurement/verification
receipts. They do not measure geometry, certify supplied receipts, remesh, move
vertices, access files or choose a backend. SI metres and geometric angles only.
"""

import math
import re
from dataclasses import dataclass
from enum import StrEnum


class MeshComparisonGoal(StrEnum):
    """Choose material-point mapping or geometric surface agreement explicitly."""

    MATERIAL_CORRESPONDENCE = "material-correspondence"
    SURFACE_FORM = "surface-form"


class MeshObjectKind(StrEnum):
    """Topology/orientation context required by the assessment and its producer."""

    OPEN_PATCH = "open-patch"
    CLOSED_SOLID = "closed-solid"


class MeshIdentityRequirement(StrEnum):
    """Preserve existing IDs/sets, or permit changes with a verified remap."""

    PRESERVE = "preserve"
    EXPLICIT_REMAP = "explicit-remap"


class MeshEvidenceScope(StrEnum):
    """Declared evidence coverage; samples never become a continuous certificate."""

    SAMPLED = "sampled"
    CERTIFIED = "certified"


class MeshMeasurementKind(StrEnum):
    """Non-interchangeable distance and geometric-normal measurement domains."""

    MATERIAL_DISTANCE = "material-distance"
    CANDIDATE_TO_TARGET_DISTANCE = "candidate-to-target-distance"
    TARGET_TO_CANDIDATE_DISTANCE = "target-to-candidate-distance"
    NORMAL_PROJECTION = "normal-projection-diagnostic"
    MATERIAL_GEOMETRIC_NORMAL_ANGLE = "material-geometric-normal-angle"
    MATCHED_GEOMETRIC_NORMAL_ANGLE = "matched-geometric-normal-angle"
    ORIGINAL_NORMAL_ROTATION = "original-normal-rotation-diagnostic"


class MeshAssessmentStatus(StrEnum):
    """Failure dominates incomplete evidence; both reason lists remain available."""

    PASS = "pass"
    FAIL = "fail"
    INCOMPLETE = "incomplete"


def _text(value, label):
    if type(value) is not str or not value.strip() or len(value) > 2048:
        raise ValueError(f"Nonblank {label} required")


def _hash(value):
    if type(value) is not str or re.fullmatch("[0-9a-f]{64}", value) is None:
        raise ValueError("Expected lowercase SHA256 identity")


def _number(value):
    return type(value) in (int, float) and math.isfinite(value)


def _optional_bool(value):
    if value is not None and type(value) is not bool:
        raise ValueError("Verification state must be bool or None")


@dataclass(frozen=True, kw_only=True)
class MeshComparisonMeasurement:
    """A supplied maximum error with explicit kind, scope, frame/domain and receipt.

    candidate_hash/target_hash identify the compared geometry or captured mapping.
    domain identifies the same declared region/frame/pose used by the intent.
    units must be 'm' for distances or 'degrees' for geometric normal angles.
    Sampled evidence requires positive sample_count; certified evidence requires
    a producing certificate in producer_receipt, not an inferred guarantee.
    unmatched/excluded counts make whole-domain evidence incomplete. Invalid
    metadata raises ValueError. This object performs no measurement or file I/O.
    """

    kind: MeshMeasurementKind
    candidate_hash: str
    target_hash: str
    domain: str
    units: str
    maximum: float
    scope: MeshEvidenceScope
    producer_receipt: str
    sample_count: int | None = None
    unmatched: int = 0
    excluded: int = 0
    mapping_hash: str | None = None

    def __post_init__(self):
        if (
            type(self.kind) is not MeshMeasurementKind
            or type(self.scope) is not MeshEvidenceScope
        ):
            raise ValueError("Typed measurement kind and scope required")
        _hash(self.candidate_hash)
        _hash(self.target_hash)
        if self.mapping_hash is not None:
            _hash(self.mapping_hash)
        _text(self.domain, "domain")
        _text(self.producer_receipt, "producer receipt")
        angles = {
            MeshMeasurementKind.MATERIAL_GEOMETRIC_NORMAL_ANGLE,
            MeshMeasurementKind.MATCHED_GEOMETRIC_NORMAL_ANGLE,
            MeshMeasurementKind.ORIGINAL_NORMAL_ROTATION,
        }
        expected = "degrees" if self.kind in angles else "m"
        if (
            self.units != expected
            or not _number(self.maximum)
            or self.maximum < 0
            or (expected == "degrees" and self.maximum > 180)
        ):
            raise ValueError("Incompatible measurement units or maximum")
        if self.sample_count is not None and (
            type(self.sample_count) is not int or self.sample_count < 1
        ):
            raise ValueError("Positive sample count required")
        if self.scope is MeshEvidenceScope.SAMPLED and self.sample_count is None:
            raise ValueError("Sampled evidence needs a sample count")
        if any(type(v) is not int or v < 0 for v in [self.unmatched, self.excluded]):
            raise ValueError("Invalid unmatched/excluded counts")


@dataclass(frozen=True, kw_only=True)
class MeshValidityEvidence:
    """Supplied object validity, separate from geometric similarity.

    object_kind is 'open-patch' or 'closed-solid'. orientation_valid concerns the
    object's declared orientation contract, never an old/new normal dot product.
    mapped_orientation_valid, when used, compares signed facet orientation with
    the prescribed mapped surface. No shading normals satisfy either check.
    None means unknown. Producer owns finite/topology/intersection verification;
    this value only records its receipt and declared scope, without file access.
    """

    candidate_hash: str
    target_hash: str
    domain: str
    object_kind: MeshObjectKind
    scope: MeshEvidenceScope
    producer_receipt: str
    finite_nondegenerate: bool | None = None
    topology_valid: bool | None = None
    orientation_valid: bool | None = None
    intersection_free: bool | None = None
    mapped_orientation_valid: bool | None = None
    mapping_hash: str | None = None

    def __post_init__(self):
        _hash(self.candidate_hash)
        _hash(self.target_hash)
        if self.mapping_hash is not None:
            _hash(self.mapping_hash)
        _text(self.domain, "domain")
        _text(self.producer_receipt, "producer receipt")
        if (
            type(self.object_kind) is not MeshObjectKind
            or type(self.scope) is not MeshEvidenceScope
        ):
            raise ValueError("Declared object kind and scope required")
        for v in [
            self.finite_nondegenerate,
            self.topology_valid,
            self.orientation_valid,
            self.intersection_free,
            self.mapped_orientation_valid,
        ]:
            _optional_bool(v)


@dataclass(frozen=True, kw_only=True)
class MeshIdentityEvidence:
    """Verification of existing canonical IDs and named sets against a baseline.

    changed coordinates alone do not imply changed IDs. If IDs/sets change,
    EXPLICIT_REMAP requires remap_sha256, a nonblank correspondence receipt,
    remap_verified and named_sets_remapped_verified. These describe an actual
    externally verified correspondence, not permission or implementation of a
    remesher. An unchanged identity needs no remap. None states are incomplete.
    """

    baseline_hash: str
    candidate_hash: str
    producer_receipt: str
    existing_ids_preserved: bool | None = None
    named_sets_preserved: bool | None = None
    remap_sha256: str | None = None
    remap_receipt: str | None = None
    remap_verified: bool | None = None
    named_sets_remapped_verified: bool | None = None

    def __post_init__(self):
        _hash(self.baseline_hash)
        _hash(self.candidate_hash)
        _text(self.producer_receipt, "producer receipt")
        for v in [
            self.existing_ids_preserved,
            self.named_sets_preserved,
            self.remap_verified,
            self.named_sets_remapped_verified,
        ]:
            _optional_bool(v)
        if self.remap_sha256 is not None:
            _hash(self.remap_sha256)
        if self.remap_receipt is not None:
            _text(self.remap_receipt, "remap receipt")


@dataclass(frozen=True)
class MeshComparisonAssessment:
    """Immutable decision about supplied evidence; not a geometry certificate."""

    status: MeshAssessmentStatus
    goal: MeshComparisonGoal
    domain: str
    scope: MeshEvidenceScope | None
    object_kind: str
    failures: tuple[str, ...]
    missing: tuple[str, ...]

    def to_dict(self):
        """Return independent JSON-compatible status, scope and all reasons."""
        return dict(
            status=self.status.value,
            goal=self.goal.value,
            domain=self.domain,
            scope=None if self.scope is None else self.scope.value,
            object_kind=self.object_kind,
            failures=list(self.failures),
            missing=list(self.missing),
        )


@dataclass(frozen=True, kw_only=True)
class MeshComparisonIntent:
    """Choose comparison semantics and assess typed evidence without geometry work.

    Goal is required. position_tolerance_m is positive finite metres; optional
    normal_tolerance_degrees requires compatible material or geometric-match
    normals. Identity defaults to preserving existing IDs/sets. Missing required
    measurements are INCOMPLETE; demonstrated violations FAIL, retaining missing
    reasons. Mismatched identities/domains/units or duplicate kinds raise
    ValueError. Surface form requires BOTH directed surface distances; material
    residuals and normal projections never substitute. Scope remains sampled if
    any required evidence is sampled. No mutation, providers, files or estimation.

    >>> from waxworks.mesh import MeshComparisonIntent, MeshComparisonGoal, MeshObjectKind
    >>> intent = MeshComparisonIntent(goal=MeshComparisonGoal.SURFACE_FORM,
    ...     domain='neutral jaw', object_kind=MeshObjectKind.OPEN_PATCH,
    ...     position_tolerance_m=.001)
    >>> result = intent.assess(candidate_hash='a'*64, target_hash='b'*64,
    ...     baseline_hash='c'*64, measurements=())
    >>> result.status.value
    'incomplete'
    >>> 'candidate-to-target-distance' in result.missing
    True
    """

    goal: MeshComparisonGoal
    domain: str
    object_kind: MeshObjectKind
    position_tolerance_m: float
    identity_requirement: MeshIdentityRequirement = MeshIdentityRequirement.PRESERVE
    normal_tolerance_degrees: float | None = None

    def __post_init__(self):
        if (
            type(self.goal) is not MeshComparisonGoal
            or type(self.object_kind) is not MeshObjectKind
            or type(self.identity_requirement) is not MeshIdentityRequirement
        ):
            raise ValueError("Typed comparison goal and identity requirement required")
        _text(self.domain, "domain")
        if not _number(self.position_tolerance_m) or self.position_tolerance_m <= 0:
            raise ValueError("Positive finite metre tolerance required")
        if self.normal_tolerance_degrees is not None and (
            not _number(self.normal_tolerance_degrees)
            or not 0 <= self.normal_tolerance_degrees <= 180
        ):
            raise ValueError("Normal tolerance must be in [0,180] degrees")

    def to_dict(self):
        """Return independent JSON-compatible chosen semantics and SI tolerances."""
        return dict(
            goal=self.goal.value,
            domain=self.domain,
            object_kind=self.object_kind.value,
            position_tolerance_m=self.position_tolerance_m,
            normal_tolerance_degrees=self.normal_tolerance_degrees,
            identity_requirement=self.identity_requirement.value,
        )

    def assess(
        self,
        *,
        candidate_hash,
        target_hash,
        baseline_hash,
        measurements,
        validity=None,
        identity=None,
        mapping_hash=None,
    ):
        """Assess supplied receipts for this domain; return PASS/FAIL/INCOMPLETE.

        measurements is a bounded list/tuple of MeshComparisonMeasurement values.
        validity and identity are corresponding typed evidence or None. Hashes
        bind all evidence to the same candidate and target; identity also names
        the explicitly expected baseline_hash. Exclusions/unmatched observations remain missing evidence.
        Material correspondence requires a mapping_hash bound to its material
        measurements and validity receipt. object_kind must match the intent;
        producers apply patch or solid validity to that declared object.
        All required validity checks are separate from similarity. The method
        never validates a mesh or a certificate's truth by itself.
        """
        _hash(candidate_hash)
        _hash(target_hash)
        _hash(baseline_hash)
        if (
            self.goal is MeshComparisonGoal.MATERIAL_CORRESPONDENCE
            or mapping_hash is not None
        ):
            _hash(mapping_hash)
        if type(measurements) not in (list, tuple) or len(measurements) > len(
            MeshMeasurementKind
        ):
            raise ValueError("Bounded typed measurements required")
        values = {}
        failures = []
        missing = []
        scopes = []
        for m in measurements:
            if (
                type(m) is not MeshComparisonMeasurement
                or m.candidate_hash != candidate_hash
                or m.target_hash != target_hash
                or m.domain != self.domain
                or m.kind in values
            ):
                raise ValueError(
                    "Mismatched identities/domain or duplicate measurement kind"
                )
            if m.kind in (
                MeshMeasurementKind.MATERIAL_DISTANCE,
                MeshMeasurementKind.MATERIAL_GEOMETRIC_NORMAL_ANGLE,
            ) and (mapping_hash is None or m.mapping_hash != mapping_hash):
                raise ValueError("Mismatched prescribed mapping identity")
            values[m.kind] = m
        required = (
            [MeshMeasurementKind.MATERIAL_DISTANCE]
            if self.goal is MeshComparisonGoal.MATERIAL_CORRESPONDENCE
            else [
                MeshMeasurementKind.CANDIDATE_TO_TARGET_DISTANCE,
                MeshMeasurementKind.TARGET_TO_CANDIDATE_DISTANCE,
            ]
        )
        if self.normal_tolerance_degrees is not None:
            required.append(
                MeshMeasurementKind.MATERIAL_GEOMETRIC_NORMAL_ANGLE
                if self.goal is MeshComparisonGoal.MATERIAL_CORRESPONDENCE
                else MeshMeasurementKind.MATCHED_GEOMETRIC_NORMAL_ANGLE
            )
        for kind in required:
            m = values.get(kind)
            if m is None:
                missing.append(kind.value)
                continue
            scopes.append(m.scope)
            if m.unmatched or m.excluded:
                missing.append(kind.value + ": unmatched/excluded observations")
            limit = (
                self.normal_tolerance_degrees
                if m.units == "degrees"
                else self.position_tolerance_m
            )
            if m.maximum > limit:
                failures.append(kind.value + ": exceeds tolerance")
        if validity is None:
            missing.append("object validity evidence")
        else:
            if (
                type(validity) is not MeshValidityEvidence
                or validity.candidate_hash != candidate_hash
                or validity.target_hash != target_hash
                or validity.domain != self.domain
                or validity.object_kind is not self.object_kind
                or (
                    self.goal is MeshComparisonGoal.MATERIAL_CORRESPONDENCE
                    and validity.mapping_hash != mapping_hash
                )
            ):
                raise ValueError("Mismatched validity evidence")
            scopes.append(validity.scope)
            checks = [
                ("finite/nondegenerate geometry", validity.finite_nondegenerate),
                ("object topology", validity.topology_valid),
                ("object orientation", validity.orientation_valid),
                ("intersection qualification", validity.intersection_free),
            ]
            if self.goal is MeshComparisonGoal.MATERIAL_CORRESPONDENCE:
                checks.append(
                    (
                        "orientation relative to prescribed map",
                        validity.mapped_orientation_valid,
                    )
                )
            for label, value in checks:
                if value is None:
                    missing.append(label)
                elif not value:
                    failures.append(label)
        if identity is None:
            missing.append("identity/named-set evidence")
        else:
            if (
                type(identity) is not MeshIdentityEvidence
                or identity.candidate_hash != candidate_hash
                or identity.baseline_hash != baseline_hash
            ):
                raise ValueError("Mismatched identity evidence")
            if self.identity_requirement is MeshIdentityRequirement.PRESERVE:
                for label, value in [
                    ("existing IDs", identity.existing_ids_preserved),
                    ("named sets", identity.named_sets_preserved),
                ]:
                    if value is None:
                        missing.append(label)
                    elif not value:
                        failures.append(label + ": preservation required")
            elif (
                identity.existing_ids_preserved is True
                and identity.named_sets_preserved is True
            ):
                pass
            elif (
                identity.existing_ids_preserved is None
                or identity.named_sets_preserved is None
            ):
                missing.append("identity change state")
            else:
                if identity.remap_sha256 is None or identity.remap_receipt is None:
                    missing.append("explicit correspondence/provenance")
                for label, value in [
                    ("verified identity remap", identity.remap_verified),
                    ("verified named-set remap", identity.named_sets_remapped_verified),
                ]:
                    if value is None:
                        missing.append(label)
                    elif not value:
                        failures.append(label)
        status = (
            MeshAssessmentStatus.FAIL
            if failures
            else MeshAssessmentStatus.INCOMPLETE
            if missing
            else MeshAssessmentStatus.PASS
        )
        scope = (
            None
            if not scopes
            else MeshEvidenceScope.SAMPLED
            if MeshEvidenceScope.SAMPLED in scopes
            else MeshEvidenceScope.CERTIFIED
        )
        return MeshComparisonAssessment(
            status,
            self.goal,
            self.domain,
            scope,
            self.object_kind.value,
            tuple(failures),
            tuple(missing),
        )
