"""Optional offscreen desktop GL inspection. No context is created on import."""

import struct
from time import perf_counter

from waxworks.rendering.hardware import OpenGLPolicy
from waxworks.rendering.inspection_scene import _prepare
from waxworks.rendering.render_contract import (
    RenderCapabilities,
    Renderer,
    RenderResult,
    RenderUnavailable,
    _checkpoint,
)

_VERTEX = """#version 330
void main() {
    vec2 corners[3] = vec2[3](vec2(-1,-1),vec2(3,-1),vec2(-1,3));
    gl_Position = vec4(corners[gl_VertexID],0,1);
}
"""

# The bottom framebuffer row represents image row zero. Read back without a flip.
_FRAGMENT = """#version 330
uniform sampler2D triangles;
uniform int count;
uniform float ambient, exposure;
out vec4 color;
vec4 field(int i, int k) {
    return texelFetch(triangles, ivec2((i%256)*8+k,i/256),0);
}
void main() {
    vec2 p = gl_FragCoord.xy;
    float bg = ((int(p.x)/20+int(p.y)/20)%2==1 ? 214.0 : 238.0)/255.0;
    vec3 rgb = vec3(bg);
    float nearest = 0.0;
    for(int i=0;i<count;i++){
        vec4 a=field(i,0), b=field(i,1), c=field(i,2);
        float den=(b.y-c.y)*(a.x-c.x)+(c.x-b.x)*(a.y-c.y);
        if(abs(den)<1e-8) continue;
        float u=dot(vec2(b.y-c.y,c.x-b.x),p-c.xy)/den;
        float v=dot(vec2(c.y-a.y,a.x-c.x),p-c.xy)/den;
        vec3 w=vec3(u,v,1.0-u-v);
        if(min(w.x,min(w.y,w.z))<0.0) continue;
        w*=vec3(a.w,b.w,c.w);
        float inv=w.x+w.y+w.z;
        if(inv<=nearest) continue;
        nearest=inv;
        w/=inv;
        vec3 n=w.x*field(i,3).xyz+w.y*field(i,4).xyz+w.z*field(i,5).xyz;
        vec4 albedo=field(i,6), m=field(i,7);
        float f=min(1.0,abs(n.z)/max(length(n),1e-12));
        float r=max(0.045,albedo.w);
        float f0=pow((m.z-1.0)/(m.z+1.0),2.0);
        float fresnel=f0+(1.0-f0)*pow(1.0-f,5.0);
        vec3 light=mix(vec3(f0),albedo.xyz,m.x)*(0.18+2.5*pow(f,max(2.0,2.0/(r*r)-2.0)));
        vec3 linear=max(vec3(0),(albedo.xyz*(ambient*0.55+0.75*f)*(1.0-m.x*0.85)+light)*exp2(exposure));
        rgb=mix(pow(linear/(1.0+linear*0.45),vec3(1.0/2.2)),vec3(bg),m.y*(1.0-fresnel));
    }
    color=vec4(rgb,1.0);
}
"""


def _context():
    try:
        import moderngl

        return moderngl.create_standalone_context(require=330)
    except Exception as exc:
        raise RenderUnavailable(f"OpenGL 3.3 context unavailable: {exc}") from exc


def probe_opengl():
    """Require a real context, rather than reporting a library file as a device."""
    try:
        ctx = _context()
    except RenderUnavailable as exc:
        return False, str(exc)
    try:
        return True, ctx.info["GL_RENDERER"]
    finally:
        ctx.release()


class OpenGLRenderer(Renderer):
    """Shade a screen triangle in bounded strips using a packed float texture.

    The shared projection contract packs eight vec4 fields per triangle.
    A single texture holds up to 8192 triangles. Scissoring bounds work per
    checkpoint without changing interpolation or nearest-surface ordering.
    """

    def __init__(self, policy: OpenGLPolicy):
        self.policy = policy

    def capabilities(self):
        """Return the static inspection contract without loading ModernGL."""
        return RenderCapabilities(
            "opengl", "OpenGL 3.3 offscreen context", "GLSL float"
        )

    def render(self, request):
        """Create a private context, complete each strip and return top-down RGBA."""
        start = perf_counter()
        request.validate()
        _checkpoint(request, start)
        triangles, ambient, exposure = _prepare(request, start)
        width, height = request.width, request.height
        rows = self.policy.rows
        if type(rows) is not int or rows < 1:
            raise ValueError("Positive OpenGL strip size required")
        ctx = _context()
        try:
            program = ctx.program(vertex_shader=_VERTEX, fragment_shader=_FRAGMENT)
            vao = ctx.vertex_array(program, [])
            target = ctx.simple_framebuffer((width, height), components=4)
            target.use()
            lines = max(1, (len(triangles) + 255) // 256)
            data = b"".join(struct.pack("<32f", *t) for t in triangles)
            tex = ctx.texture(
                (2048, lines), 4, data.ljust(lines * 2048 * 16, bytes(1)), dtype="f4"
            )
            tex.use(0)
            program["triangles"].value = 0
            program["count"].value = len(triangles)
            program["ambient"].value = ambient
            program["exposure"].value = exposure
            ready = perf_counter()
            for y in range(0, height, rows):
                _checkpoint(request, start)
                ctx.scissor = (0, y, width, min(rows, height - y))
                vao.render(vertices=3)
                ctx.finish()
            done = perf_counter()
            rgba = target.read(components=4)
            _checkpoint(request, start)
            end = perf_counter()
            return RenderResult(
                width,
                height,
                rgba,
                "opengl",
                ctx.info["GL_RENDERER"],
                dict(
                    prepare=ready - start,
                    execute=done - ready,
                    readback=end - done,
                    total=end - start,
                ),
            )
        finally:
            ctx.release()
