"""Internal explicit triangle deletion; no hole repair or attribute inference."""

from waxworks.mesh_preview.container_mesh import Mesh
from waxworks.models.mesh_selection import (
    _canonical,
    _destination,
    _resolve,
    _updated_sets,
)
from waxworks.models.mesh_transform import MeshSnapshot


def _delete_vertices(mesh, selector, name, membership):
    _destination(name, membership)
    snapshot = MeshSnapshot._capture(
        mesh, None, vertex_limit=1_000_000, triangle_limit=2_000_000
    )
    indices = _resolve(selector, snapshot)
    deleted = set(range(len(snapshot.vertices))) if indices is None else set(indices)
    remap = {}
    points = []
    for i, point in enumerate(snapshot.vertices):
        if i not in deleted:
            remap[i] = len(points)
            points.append(point)
    faces = [
        tuple(remap[i] for i in face)
        for face in snapshot.triangles
        if not any(i in deleted for i in face)
    ]
    sets = tuple(
        (group, _canonical(tuple(remap[i] for i in ids.indices if i in remap)))
        for group, ids in snapshot.vertex_sets
    )
    sets = _updated_sets(sets, (), len(points), name, membership)
    result = Mesh(snapshot.name, snapshot.role, points, faces, dict(sets))
    checked = MeshSnapshot.capture(result)
    return checked._materialize(checked.vertices, False)
