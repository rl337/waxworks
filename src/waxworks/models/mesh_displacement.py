"""Explicit captured metre displacement vectors for functional polygon editing."""

from time import perf_counter

from waxworks.models.mesh_selection import _destination, _resolve, _updated_sets
from waxworks.models.mesh_transform import _vector
from waxworks.models.polygon_mesh import (
    MeshTopologyBudget,
    MeshTopologyStopped,
    PolygonMesh,
    _capture_polygon,
)


def _displace(source, displacements, vertices, name, membership, budget):
    budget = MeshTopologyBudget() if budget is None else budget
    if not isinstance(budget, MeshTopologyBudget):
        raise ValueError("Expected MeshTopologyBudget")
    deadline = perf_counter() + budget.max_seconds

    def checkpoint():
        if budget.cancellation.is_set() or perf_counter() > deadline:
            raise MeshTopologyStopped("Mesh displacement stopped")

    checkpoint()
    _destination(name, membership)
    snapshot = _capture_polygon(source, checkpoint, budget)
    ids = _resolve(vertices, snapshot)
    selected = set(range(len(snapshot.vertices))) if ids is None else set(ids)
    try:
        if len(displacements) != len(snapshot.vertices):
            raise ValueError("One displacement per source vertex is required")
    except TypeError as exc:
        raise ValueError("Displacements must be an indexed vector sequence") from exc
    captured = []
    for i, vector in enumerate(displacements):
        if i % 512 == 0:
            checkpoint()
        if i >= len(snapshot.vertices):
            raise ValueError("Displacement sequence changed during capture")
        value = _vector(vector, "displacement_m")
        if i not in selected and value != (0, 0, 0):
            raise ValueError("Unselected displacements must be zero")
        captured.append(value)
    if len(captured) != len(snapshot.vertices):
        raise ValueError("Displacement sequence changed during capture")
    sets = _updated_sets(
        snapshot.vertex_sets,
        tuple(sorted(selected)),
        len(snapshot.vertices),
        name,
        membership,
        budget.max_vertex_set_memberships,
        checkpoint,
    )
    points = []
    for i, (point, vector) in enumerate(zip(snapshot.vertices, captured, strict=True)):
        if i % 512 == 0:
            checkpoint()
        points.append(
            tuple(p + d for p, d in zip(point, vector, strict=True))
            if i in selected
            else point
        )
    result = PolygonMesh(
        snapshot.name, snapshot.role, points, list(snapshot.faces), dict(sets)
    )
    _capture_polygon(result, checkpoint, budget)
    checkpoint()
    return result
