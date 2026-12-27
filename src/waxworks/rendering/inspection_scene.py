"""Internal projection and validation shared by the reference and Metal backends."""
import math
import struct

from waxworks.rendering.render_contract import _checkpoint


def _dot(a, b):
    return sum(x*y for x, y in zip(a, b, strict=True))


def _sub(a, b):
    return tuple(x-y for x, y in zip(a, b, strict=True))


def _cross(a, b):
    return (a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0])


def _unit(v):
    length = math.hypot(*v)
    if length < 1e-12:
        raise ValueError('Degenerate normal or camera direction')
    return tuple(x/length for x in v)


def _prepare(request, started):
    request.validate()
    _checkpoint(request, started)
    camera = request.look.camera.bind()
    eye = tuple(camera[f'location_{a}_m'] for a in 'xyz')
    target = tuple(camera[f'target_{a}_m'] for a in 'xyz')
    forward = _unit(_sub(target, eye))
    up = (0, 1, 0) if abs(forward[2]) > .99 else (0, 0, 1)
    right = _unit(_cross(forward, up))
    up = _cross(right, forward)
    focal = request.width*camera['lens_mm']/camera['sensor_width_mm']
    materials = {s.material_name: s.bind() for s in request.look.shaders}
    triangles = []
    for mesh in request.meshes:
        _checkpoint(request, started)
        if mesh.role not in materials or not mesh.vertices or not mesh.triangles:
            raise ValueError('Mesh needs geometry and a known material role')
        p = materials[mesh.role]
        if p['surface'] != 'principled':
            raise ValueError('Only principled inspection surfaces are supported')
        if any(len(v) != 3 or not all(math.isfinite(x) and abs(x) < 1e6 for x in v) for v in mesh.vertices):
            raise ValueError('Vertices must be finite metre triples within 1000 km')
        normals = [[0., 0., 0.] for _ in mesh.vertices]
        for face in mesh.triangles:
            if len(face) != 3 or any(type(i) is not int or not 0 <= i < len(mesh.vertices) for i in face):
                raise ValueError('Invalid triangle indices')
            a, b, c = (mesh.vertices[i] for i in face)
            n = _cross(_sub(b, a), _sub(c, a))
            _unit(n)
            for i in face:
                for k in range(3):
                    normals[i][k] += n[k]
        normals = [_unit(n) for n in normals]
        projected = []
        for v in mesh.vertices:
            relative = _sub(v, eye)
            depth = _dot(relative, forward)
            if not .001 < depth < camera['clip_end_m']:
                raise ValueError('Geometry crosses near/far plane; clipping is unsupported')
            dx, dy = request.lens_sample.shift(depth) if request.lens_sample else (0., 0.)
            projected.append((request.width/2+focal*(_dot(relative, right)+dx)/depth,
                              request.height/2-focal*(_dot(relative, up)+dy)/depth, depth, 1/depth))
        for face in mesh.triangles:
            row = []
            for i in face:
                row.extend(projected[i])
            for i in face:
                n = normals[i]
                row.extend((_dot(n, right), _dot(n, up), -_dot(n, forward), 0))
            row.extend((p['base_r'], p['base_g'], p['base_b'], p['roughness']))
            row.extend((p['metallic'], p['transmission'], p['ior'], 0))
            # Freeze shared inputs at Metal float32 precision.
            triangles.append(struct.unpack('<32f', struct.pack('<32f', *row)))
    world = request.look.world.bind()
    return triangles, world['strength'], world['exposure']
