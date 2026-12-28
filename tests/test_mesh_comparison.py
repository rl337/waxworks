"""Explicit comparison intentions reject substituted or stale evidence (MESH-36)."""

from dataclasses import replace

import pytest

from waxworks.mesh import MeshAssessmentStatus as Status
from waxworks.mesh import MeshComparisonGoal as Goal
from waxworks.mesh import MeshComparisonIntent as Intent
from waxworks.mesh import MeshComparisonMeasurement as Measurement
from waxworks.mesh import MeshEvidenceScope as Scope
from waxworks.mesh import MeshIdentityEvidence as Identity
from waxworks.mesh import MeshIdentityRequirement as IdentityPolicy
from waxworks.mesh import MeshMeasurementKind as Kind
from waxworks.mesh import MeshObjectKind as ObjectKind
from waxworks.mesh import MeshValidityEvidence as Validity

M = "e" * 64
C, T, B = "a" * 64, "b" * 64, "c" * 64
DOMAIN = "original synthetic jaw patch / neutral / world metres"


def metric(measurement_kind, measured_maximum, **changes):
    data = dict(
        kind=measurement_kind,
        candidate_hash=C,
        target_hash=T,
        domain=DOMAIN,
        units="degrees"
        if "normal" in measurement_kind.value
        and measurement_kind != Kind.NORMAL_PROJECTION
        else "m",
        maximum=measured_maximum,
        mapping_hash=M
        if measurement_kind
        in (Kind.MATERIAL_DISTANCE, Kind.MATERIAL_GEOMETRIC_NORMAL_ANGLE)
        else None,
        scope=Scope.SAMPLED,
        sample_count=20,
        producer_receipt="original synthetic producer v1",
    )
    return Measurement(**(data | changes))


def assess(goal, measurements, *, validity=None, identity=None, **options):
    intent = Intent(
        goal=goal,
        domain=DOMAIN,
        object_kind=ObjectKind.OPEN_PATCH,
        position_tolerance_m=0.001,
        **options,
    )
    validity = validity or Validity(
        candidate_hash=C,
        target_hash=T,
        domain=DOMAIN,
        object_kind=ObjectKind.OPEN_PATCH,
        mapping_hash=M,
        scope=Scope.SAMPLED,
        producer_receipt="fixture validity v1",
        finite_nondegenerate=True,
        topology_valid=True,
        orientation_valid=True,
        intersection_free=True,
        mapped_orientation_valid=True,
    )
    identity = identity or Identity(
        baseline_hash=B,
        candidate_hash=C,
        producer_receipt="fixture preservation v1",
        existing_ids_preserved=True,
        named_sets_preserved=True,
    )
    return intent.assess(
        candidate_hash=C,
        target_hash=T,
        baseline_hash=B,
        measurements=measurements,
        mapping_hash=M,
        validity=validity,
        identity=identity,
    )


def distances():
    return [
        metric(Kind.CANDIDATE_TO_TARGET_DISTANCE, 0.0001),
        metric(Kind.TARGET_TO_CANDIDATE_DISTANCE, 0.0002),
    ]


def test_material_and_surface_intentions_use_different_evidence():
    evidence = distances() + [metric(Kind.MATERIAL_DISTANCE, 0.1)]
    assert assess(Goal.MATERIAL_CORRESPONDENCE, evidence).status is Status.FAIL
    result = assess(Goal.SURFACE_FORM, evidence)
    assert result.status is Status.PASS and result.scope is Scope.SAMPLED
    assert result.to_dict()["object_kind"] == "open-patch"


@pytest.mark.parametrize(
    "evidence",
    [
        [metric(Kind.NORMAL_PROJECTION, 1e-12)],
        [metric(Kind.CANDIDATE_TO_TARGET_DISTANCE, 0)],
        [metric(Kind.MATERIAL_DISTANCE, 0)],
    ],
)
def test_projection_correspondence_and_one_direction_cannot_establish_surface_form(
    evidence,
):
    r = assess(Goal.SURFACE_FORM, evidence)
    assert r.status is Status.INCOMPLETE
    assert Kind.TARGET_TO_CANDIDATE_DISTANCE.value in r.missing


@pytest.mark.parametrize("goal", list(Goal))
def test_validity_failure_blocks_each_goal_and_keeps_missing_evidence(goal):
    v = Validity(
        candidate_hash=C,
        target_hash=T,
        domain=DOMAIN,
        object_kind=ObjectKind.OPEN_PATCH,
        mapping_hash=M,
        scope=Scope.SAMPLED,
        producer_receipt="invalid fixture",
        finite_nondegenerate=False,
    )
    r = assess(goal, [], validity=v)
    assert r.status is Status.FAIL and "finite/nondegenerate geometry" in r.failures
    assert r.missing


def test_rotation_of_original_normals_is_not_an_inversion_test():
    r = assess(
        Goal.SURFACE_FORM, distances() + [metric(Kind.ORIGINAL_NORMAL_ROTATION, 180)]
    )
    assert r.status is Status.PASS


@pytest.mark.parametrize(
    "verified,expected",
    [(None, Status.INCOMPLETE), (False, Status.FAIL), (True, Status.PASS)],
)
def test_explicit_remap_requires_verified_correspondence_and_sets(verified, expected):
    identity = Identity(
        baseline_hash=B,
        candidate_hash=C,
        producer_receipt="remap producer",
        existing_ids_preserved=False,
        named_sets_preserved=False,
        remap_sha256="d" * 64 if verified is not None else None,
        remap_receipt="explicit survivor and membership map"
        if verified is not None
        else None,
        remap_verified=verified,
        named_sets_remapped_verified=verified,
    )
    assert (
        assess(
            Goal.SURFACE_FORM,
            distances(),
            identity=identity,
            identity_requirement=IdentityPolicy.EXPLICIT_REMAP,
        ).status
        is expected
    )
    assert (
        assess(Goal.SURFACE_FORM, distances(), identity=identity).status is Status.FAIL
    )


def test_matching_geometric_normals_are_not_material_normals():
    r = assess(
        Goal.SURFACE_FORM,
        distances() + [metric(Kind.MATERIAL_GEOMETRIC_NORMAL_ANGLE, 0)],
        normal_tolerance_degrees=5,
    )
    assert r.status is Status.INCOMPLETE
    assert Kind.MATCHED_GEOMETRIC_NORMAL_ANGLE.value in r.missing


@pytest.mark.parametrize(
    "changes",
    [
        dict(candidate_hash="d" * 64),
        dict(target_hash="d" * 64),
        dict(domain="other pose"),
    ],
)
def test_stale_evidence_rejected(changes):
    with pytest.raises(ValueError):
        assess(
            Goal.SURFACE_FORM, [metric(Kind.CANDIDATE_TO_TARGET_DISTANCE, 0, **changes)]
        )


@pytest.mark.parametrize(
    "changes",
    [
        dict(units="R"),
        dict(units="degrees"),
        dict(maximum=float("nan")),
        dict(kind="shading-normal-angle"),
        dict(sample_count=None),
    ],
)
def test_invalid_measurement_metadata_rejected(changes):
    with pytest.raises(ValueError):
        metric(Kind.MATERIAL_DISTANCE, 0, **changes)


def test_identity_baseline_is_bound_and_duplicate_measurements_rejected():
    identity = Identity(
        baseline_hash="d" * 64,
        candidate_hash=C,
        producer_receipt="stale",
        existing_ids_preserved=True,
        named_sets_preserved=True,
    )
    with pytest.raises(ValueError):
        assess(Goal.SURFACE_FORM, distances(), identity=identity)
    with pytest.raises(ValueError):
        assess(Goal.SURFACE_FORM, distances() * 2)


def test_excluded_observations_and_unknown_validity_do_not_pass():
    r = assess(Goal.SURFACE_FORM, [replace(m, excluded=1) for m in distances()])
    assert r.status is Status.INCOMPLETE
    assert len(r.missing) == 2


def test_scope_is_not_promoted_from_samples_and_intent_is_serializable():
    intent = Intent(
        goal=Goal.SURFACE_FORM,
        domain=DOMAIN,
        object_kind=ObjectKind.OPEN_PATCH,
        position_tolerance_m=0.001,
    )
    assert intent.to_dict()["identity_requirement"] == "preserve"
    r = assess(
        Goal.SURFACE_FORM, [replace(m, scope=Scope.CERTIFIED) for m in distances()]
    )
    assert r.status is Status.PASS and r.scope is Scope.SAMPLED  # validity is sampled


def test_opposite_distances_for_different_candidates_do_not_combine():
    a, b = distances()
    with pytest.raises(ValueError):
        assess(Goal.SURFACE_FORM, [a, replace(b, candidate_hash="f" * 64)])


def test_changed_coordinates_can_preserve_element_identity():
    # C and B identify different geometry artifacts; preservation concerns IDs/sets.
    assert C != B
    assert assess(Goal.SURFACE_FORM, distances()).status is Status.PASS


def test_object_kind_and_prescribed_mapping_cannot_be_substituted():
    v = Validity(
        candidate_hash=C,
        target_hash=T,
        domain=DOMAIN,
        object_kind=ObjectKind.CLOSED_SOLID,
        scope=Scope.SAMPLED,
        producer_receipt="wrong topology domain",
    )
    with pytest.raises(ValueError):
        assess(Goal.SURFACE_FORM, distances(), validity=v)
    with pytest.raises(ValueError):
        assess(
            Goal.MATERIAL_CORRESPONDENCE,
            [metric(Kind.MATERIAL_DISTANCE, 0, mapping_hash="f" * 64)],
        )


@pytest.mark.parametrize(
    "changes",
    [
        dict(position_tolerance_m=float("inf")),
        dict(position_tolerance_m=0),
        dict(normal_tolerance_degrees=float("nan")),
    ],
)
def test_invalid_intent_tolerances_rejected(changes):
    with pytest.raises(ValueError):
        Intent(
            **(
                dict(
                    goal=Goal.SURFACE_FORM,
                    domain=DOMAIN,
                    object_kind=ObjectKind.OPEN_PATCH,
                    position_tolerance_m=0.001,
                )
                | changes
            )
        )
