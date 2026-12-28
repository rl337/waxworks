"""Private numeric worker for supervised union; bounded JSON, never pickle."""

import json
import sys
from collections import defaultdict
from importlib.metadata import version
from pathlib import Path
from time import perf_counter

import manifold3d as manifold
import numpy as np

from waxworks.models.mesh_union import MeshUnion
from waxworks.models.mesh_union_validation import (
    barycentric,
    boundary_coverage,
    validate_solid,
    winding,
)
from waxworks.models.polygon_mesh import PolygonMesh


def evaluate(record):
    start = perf_counter()
    if version("manifold3d") != "4.0.0":
        raise ValueError("Pinned manifold3d4.0.0 required")
    limits = record["limits"]
    for key in ("left", "right"):
        raw = record["recipe"][key]
        mesh = raw["source"]
        if (
            len(mesh["vertices"]) > limits["max_vertices"]
            or sum(len(f) - 2 for f in mesh["faces"]) > limits["max_triangles"]
            or sum(map(len, mesh.get("vertex_sets", {}).values()))
            > limits["max_memberships"]
            or len(raw["corner_normals"]) > 3 * limits["max_triangles"]
        ):
            raise ValueError("Worker input geometry/metadata budget exceeded")
    from hashlib import sha256

    identity = record["identity"]
    if (
        sha256(Path(manifold.__file__).read_bytes()).hexdigest()
        != identity["native_sha256"]
    ):
        raise ValueError("Worker native implementation differs from caller")
    for name, digest in identity["code_sha256"].items():
        if sha256((Path(__file__).parent / name).read_bytes()).hexdigest() != digest:
            raise ValueError("Worker API implementation differs from caller")
    recipe = MeshUnion.from_dict(record["recipe"])
    inputs = []
    sources = []
    input_reports = []
    first = manifold.Manifold.reserve_ids(2)
    for i, operand in enumerate((recipe.left, recipe.right)):
        s = operand._snapshot
        mesh = PolygonMesh(
            s.name, s.role, list(s.vertices), list(s.faces), dict(s.vertex_sets)
        )
        if (
            len(s.vertices) > limits["max_vertices"]
            or len(operand.corner_normals) // 3 > limits["max_triangles"]
        ):
            raise ValueError("Input geometry limits exceeded")
        report, v, t = validate_solid(mesh, single_shell=True)
        input_reports.append(report)
        native = manifold.Mesh64(
            np.ascontiguousarray(v, dtype=np.float64),
            np.ascontiguousarray(t, dtype=np.uint64),
            run_index=np.array([0, len(t) * 3], dtype=np.uint64),
            run_original_id=np.array([first + i], dtype=np.uint32),
            face_id=np.arange(len(t), dtype=np.uint64),
        )
        solid = manifold.Manifold(native)
        if solid.status() != manifold.Error.NoError:
            raise ValueError("Kernel rejected operand")
        inputs.append(solid)
        sources.append((v, t, np.asarray(operand.corner_normals).reshape(-1, 3, 3)))
    prepared = perf_counter()
    union = inputs[0] + inputs[1]
    native = union.to_mesh64()
    kernel_end = perf_counter()
    if union.status() != manifold.Error.NoError or union.is_empty():
        raise ValueError("Union failed or unexpectedly empty")
    if len(native.merge_from_vert):
        raise ValueError("Unexpected canonical merge relation")
    v = np.array(native.vert_properties[:, :3])
    faces = np.array(native.tri_verts, dtype=int)
    if len(v) > limits["max_vertices"] or len(faces) > limits["max_triangles"]:
        raise ValueError("Output geometry limits exceeded")
    mesh = PolygonMesh("union", recipe.left._snapshot.role, v.tolist(), faces.tolist())
    report, _, _ = validate_solid(mesh)
    owner = np.full(len(faces), -1, dtype=int)
    for i, oid in enumerate(native.run_original_id):
        operand = int(oid) - first
        if operand not in (0, 1):
            raise ValueError("Unknown face provenance")
        owner[int(native.run_index[i]) // 3 : int(native.run_index[i + 1]) // 3] = (
            operand
        )
    if np.any(owner < 0) or len(native.face_id) != len(faces):
        raise ValueError("Incomplete face provenance")
    face_ids = np.array(native.face_id, dtype=int)
    normals = []
    lineage = [defaultdict(set), defaultdict(set)]
    max_plane_error = 0.0
    max_normal_field_error = 0.0
    for i, face in enumerate(faces):
        operand = owner[i]
        fid = face_ids[i]
        sv, st, sn = sources[operand]
        if not 0 <= fid < len(st):
            raise ValueError("Invalid source triangle ID")
        source_face = st[fid]
        triangle = sv[source_face]
        tolerance = input_reports[operand]["numerical_contact_tolerance_m"]
        weights = barycentric(v[face], triangle, tolerance)
        expected = weights @ sn[fid]
        lengths = np.linalg.norm(expected, axis=1)
        if np.any(lengths < 1e-12):
            raise ValueError("Ambiguous interpolated normal")
        expected /= lengths[:, None]
        for sample in (
            (1 / 3, 1 / 3, 1 / 3),
            (0.5, 0.25, 0.25),
            (0.25, 0.5, 0.25),
            (0.25, 0.25, 0.5),
        ):
            source_n = (np.asarray(sample) @ weights) @ sn[fid]
            delivered_n = np.asarray(sample) @ expected
            source_n /= np.linalg.norm(source_n)
            delivered_n /= np.linalg.norm(delivered_n)
            error = float(np.arccos(np.clip(source_n @ delivered_n, -1, 1)))
            max_normal_field_error = max(max_normal_field_error, error)
        if max_normal_field_error > 0.01:
            raise ValueError(
                "Source normal field exceeds supported0.01radian sampled error"
            )
        normal = np.cross(v[face[1]] - v[face[0]], v[face[2]] - v[face[0]])
        source_normal = np.cross(triangle[1] - triangle[0], triangle[2] - triangle[0])
        if normal @ source_normal <= 0:
            raise ValueError("Reversed source boundary orientation")
        if np.any(expected @ normal <= 0):
            raise ValueError("Unsupported reversed source shading")
        normals.extend(expected.tolist())
        max_plane_error = max(
            max_plane_error, float(np.max(abs(weights @ triangle - v[face])))
        )
        for output_id in face:
            for source_id in source_face:
                # Identity requires both source-face lineage and exact original
                # XYZ; coincident unrelated operands never get globally welded.
                if np.array_equal(v[output_id], sv[source_id]):
                    lineage[operand][int(source_id)].add(int(output_id))
    operands = (recipe.left, recipe.right)
    old_names = [{n for n, _ in o._snapshot.vertex_sets} for o in operands]
    collisions = old_names[0] & old_names[1]
    if collisions and recipe.collision_policy == "error":
        raise ValueError("Operand vertex-set names collide")
    groups = {}
    name_map = {}
    membership_report = {}
    all_retained = set()
    for i, o in enumerate(operands):
        name_map[o.label] = {}
        retained = set(lineage[i])
        all_retained.update(j for ids in lineage[i].values() for j in ids)
        if not set(o.protected_vertices) <= retained:
            raise ValueError("Protected source vertex was removed")
        membership_report[o.label] = dict(
            source_vertices=len(o._snapshot.vertices),
            retained_source_vertices=len(retained),
            removed_source_vertices=len(o._snapshot.vertices) - len(retained),
        )
        for name, ids in o._snapshot.vertex_sets:
            output_name = o.label + ":" + name if name in collisions else name
            if len(output_name) > 128 or output_name in groups:
                raise ValueError("Ambiguous expanded vertex-set name")
            name_map[o.label][name] = output_name
            groups[output_name] = sorted(
                {j for sid in ids.indices for j in lineage[i].get(sid, ())}
            )
    generated = sorted(set(range(len(v))) - all_retained)
    if recipe.vertex_set_name is not None:
        groups[recipe.vertex_set_name] = sorted(
            set(groups.get(recipe.vertex_set_name, ())) | set(generated)
        )
    if len(groups) > 1024 or sum(map(len, groups.values())) > limits["max_memberships"]:
        raise ValueError("Output membership limits exceeded")
    mesh = PolygonMesh(
        "union", recipe.left._snapshot.role, v.tolist(), faces.tolist(), groups
    )
    # Source-boundary ownership does not authorize averaging the two surfaces.
    # The crease at an operand interface keeps each side's source corner normals.
    incident = defaultdict(set)
    for fi, face in enumerate(faces):
        for a, b in zip(face, np.roll(face, -1)):
            incident[tuple(sorted((int(a), int(b))))].add(int(owner[fi]))
    interface = [e for e, owners in incident.items() if len(owners) == 2]
    graph = defaultdict(set)
    for a, b in interface:
        graph[a].add(b)
        graph[b].add(a)
    if graph and any(len(n) != 2 for n in graph.values()):
        raise ValueError("Ambiguous branching operand interface")
    centres = v[faces].mean(axis=1)
    tri = v[faces]
    cross = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    area = np.linalg.norm(cross, axis=1)
    unit = cross / area[:, None]
    longest = np.maximum.reduce(
        [np.linalg.norm(tri[:, i] - tri[:, (i + 1) % 3], axis=1) for i in range(3)]
    )
    offset = np.minimum(report["shells"][0]["scale_m"] * 1e-6, 0.005 * area / longest)
    if np.any(offset <= report["numerical_contact_tolerance_m"] * 4):
        raise ValueError("Surface too thin for independent fidelity qualification")
    inside = centres - unit * offset[:, None]
    outside = centres + unit * offset[:, None]
    inner = np.zeros(len(faces), bool)
    outer = np.zeros(len(faces), bool)
    for sv, st, _ in sources:
        inner |= winding(sv, st, inside) > 0.5
        outer |= winding(sv, st, outside) > 0.5
    if not inner.all() or outer.any():
        raise ValueError("Retained internal face or failed union boundary fidelity")
    rng = np.random.default_rng(24017)
    probes = rng.uniform(v.min(axis=0) - 0.1, v.max(axis=0) + 0.1, (64, 3))
    truth = np.zeros(len(probes), bool)
    for sv, st, _ in sources:
        truth |= winding(sv, st, probes) > 0.5
    if not np.array_equal(winding(v, faces, probes) > 0.5, truth):
        raise ValueError("Union inside/outside mismatch")
    coverage = boundary_coverage(sources, v, faces, normals, owner, face_ids)
    return dict(
        schema="waxworks.mesh-union-result/1",
        qualification="passed",
        mesh=mesh.to_dict(),
        corner_normals=normals,
        face_sources=[[int(o), int(f)] for o, f in zip(owner, face_ids, strict=True)],
        source_vertex_correspondence={
            o.label: {str(k): sorted(ids) for k, ids in lineage[i].items()}
            for i, o in enumerate(operands)
        },
        name_map=name_map,
        generated_vertices=generated,
        diagnostics=dict(
            kernel="manifold3d",
            version=version("manifold3d"),
            kernel_path=manifold.__file__,
            native_sha256=identity["native_sha256"],
            worker_code_sha256=identity["code_sha256"],
            precision="binary64",
            native_relative_precision=union.get_precision(),
            gpu=False,
            input_qualification=input_reports,
            output_qualification=report,
            membership=membership_report,
            source_plane_error_m=max_plane_error,
            sampled_normal_field_error_rad=max_normal_field_error,
            normal_field_samples=4 * len(faces),
            normal_field_tolerance_rad=0.01,
            interface_edges=len(interface),
            interface_vertices=len(graph),
            boundary_side_samples=2 * len(faces),
            independent_volume_samples=64,
            boundary_coverage=coverage,
            source_shading="barycentric corner interpolation, normalized; operand seam stays discontinuous",
            preparation_seconds=prepared - start,
            kernel_seconds=kernel_end - prepared,
            qualification_seconds=perf_counter() - kernel_end,
            cleanup="No explicit simplification/remesh/repair; unique source face partitions retained",
            minimality="not globally minimal; source-partition-aware triangle boundary only",
            unsupported="Mixed roles, paint/UV/rig transport, cavity inputs, ambiguous contact and attribute-aware simplification",
        ),
    )


def main():
    source, dest = map(Path, sys.argv[1:])
    try:
        if source.stat().st_size > 64 * 1024**2:
            raise ValueError("Worker request exceeds64MiB")
        record = evaluate(json.loads(source.read_text()))
    except Exception as exc:
        record = dict(error=type(exc).__name__ + ": " + str(exc))
    size = 0
    with dest.open("w") as stream:
        for chunk in json.JSONEncoder(
            allow_nan=False, separators=(",", ":")
        ).iterencode(record):
            size += len(chunk.encode())
            if size > 64 * 1024**2:
                raise ValueError("Worker output exceeds64MiB")
            stream.write(chunk)
    if record.get("error"):
        sys.exit(1)


if __name__ == "__main__":
    main()
