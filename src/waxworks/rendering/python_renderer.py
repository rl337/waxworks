"""Deterministic Python reference for the bounded constant-surface inspection renderer."""
import math
from time import perf_counter

from waxworks.rendering.inspection_scene import _prepare
from waxworks.rendering.render_contract import (
    RenderCapabilities,
    Renderer,
    RenderRequest,
    RenderResult,
    _checkpoint,
)


def _shade(t, weights, ambient, exposure, background):
    n = [sum(weights[j]*t[12+j*4+k] for j in range(3)) for k in range(3)]
    length = math.hypot(*n)
    facing = min(1., abs(n[2])/max(length, 1e-12))
    metal, transmission, ior = t[28:31]
    f0 = ((ior-1)/(ior+1))**2
    fresnel = f0+(1-f0)*(1-facing)**5
    opacity = 1-transmission*(1-fresnel)
    rough = max(.045, t[27])
    highlight = facing**max(2, 2/(rough*rough)-2)
    result = []
    for base in t[24:27]:
        reflection = (f0*(1-metal)+base*metal)*(.18+highlight*2.5)
        linear = (base*(ambient*.55+.75*facing)*(1-metal*.85)+reflection)*2**exposure
        srgb = (max(0, linear)/(1+max(0, linear)*.45))**(1/2.2)
        result.append(min(255, max(0, int((srgb*opacity+background*(1-opacity))*255+.5))))
    return bytes([*result, 255])


class PythonRenderer(Renderer):
    """CPU reference: perspective triangles, smooth normals, headlight and approximate transmission.

    Uses float32 prepared inputs and Python arithmetic. Constant roughness/metalness,
    IOR/Fresnel edges and sRGB RGBA output are supported. Textures, scene lights,
    clipping, shadows, refraction and layered transparency are unsupported.
    Cancellation and time budgets are checked per triangle and scanline.
    """

    def capabilities(self) -> RenderCapabilities:
        """Describe supported inspection features without probing hardware."""
        return RenderCapabilities('python', 'CPU; no graphics runtime', 'float32 input / Python float arithmetic')

    def render(self, request: RenderRequest) -> RenderResult:
        """Render to memory; fail explicitly on invalid/unsupported input or cancellation."""
        start = perf_counter()
        triangles, ambient, exposure = _prepare(request, start)
        prepared = perf_counter()
        w, h = request.width, request.height
        output = bytearray(w*h*4)
        depth = [float('inf')]*(w*h)
        for y in range(h):
            for x in range(w):
                value = 214 if (x//20+y//20)%2 else 238
                output[(y*w+x)*4:(y*w+x+1)*4] = bytes([value, value, value, 255])
        for t in triangles:
            _checkpoint(request, start)
            ax, ay, bx, by, cx, cy = t[0], t[1], t[4], t[5], t[8], t[9]
            denominator = (by-cy)*(ax-cx)+(cx-bx)*(ay-cy)
            if abs(denominator) < 1e-8:
                continue
            for y in range(max(0, math.ceil(min(ay, by, cy)-.5)), min(h, math.floor(max(ay, by, cy)-.5)+1)):
                _checkpoint(request, start)
                for x in range(max(0, math.ceil(min(ax, bx, cx)-.5)), min(w, math.floor(max(ax, bx, cx)-.5)+1)):
                    u = ((by-cy)*(x+.5-cx)+(cx-bx)*(y+.5-cy))/denominator
                    v = ((cy-ay)*(x+.5-cx)+(ax-cx)*(y+.5-cy))/denominator
                    q = 1-u-v
                    if min(u, v, q) < 0:
                        continue
                    weights = [u*t[3], v*t[7], q*t[11]]
                    inv = sum(weights)
                    z = 1/inv
                    index = y*w+x
                    if z >= depth[index]:
                        continue
                    depth[index] = z
                    weights = [a/inv for a in weights]
                    bg = (214 if (x//20+y//20)%2 else 238)/255
                    output[index*4:index*4+4] = _shade(t, weights, ambient, exposure, bg)
        _checkpoint(request, start)
        end = perf_counter()
        return RenderResult(w, h, bytes(output), 'python', 'CPU',
                            {'prepare': prepared-start, 'execute': end-prepared, 'total': end-start})
