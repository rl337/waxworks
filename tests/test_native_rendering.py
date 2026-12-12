"""Observable native renderer output, Config substitution and bounded failure paths."""
from dataclasses import replace
from threading import Event

import pytest

from scripts.render_study import ReferenceConfig, study_request
from waxworks.di import WaxworksConfig, build_injector
from waxworks.rendering.metal_renderer import MetalRenderer
from waxworks.rendering.python_renderer import PythonRenderer
from waxworks.rendering.render_contract import (
    RenderService,
    RenderStopped,
    RenderUnavailable,
)


def test_reference_render_is_deterministic_and_transmits_checkerboard():
    request = study_request(size=48)
    service = build_injector(ReferenceConfig()).inject(RenderService)
    result = service.render(request)
    assert result.backend == 'python'
    assert len(result.rgba) == 48*48*4
    assert result.rgba[:4] == bytes([238, 238, 238, 255])
    assert result.rgba == service.render(request).rgba
    assert result.png_bytes().startswith(b'\x89PNG\r\n\x1a\n')
    opaque_shaders = tuple(replace(s, parameters=tuple(
        replace(p, default=0.) if p.name == 'transmission' else p for p in s.parameters)) for s in request.look.shaders)
    opaque = service.render(replace(request, look=replace(request.look, shaders=opaque_shaders)))
    center = (24*48+24)*4
    assert result.rgba[center:center+3] != opaque.rgba[center:center+3]
    # At the centre, transmitted white background brightens each tinted channel.
    assert all(a > b for a, b in zip(result.rgba[center:center+3], opaque.rgba[center:center+3], strict=True))


def test_rebound_renderer_reaches_real_consumer():
    class SelectedRenderer(PythonRenderer):
        def render(self, request):
            return replace(super().render(request), backend='selected')

    class Config(WaxworksConfig):
        def get_renderer_class(self):
            return SelectedRenderer

    assert build_injector(Config()).inject(RenderService).render(study_request(size=12)).backend == 'selected'


@pytest.mark.parametrize('change, message', [
    ({'width': 0}, 'dimensions'), ({'width': 1.5}, 'dimensions'),
    ({'max_seconds': float('nan')}, 'max_seconds'), ({'max_work': 1}, 'work budget'),
])
def test_invalid_requests_fail_before_rendering(change, message):
    with pytest.raises(ValueError, match=message):
        PythonRenderer().render(replace(study_request(size=12), **change))


def test_cancellation_and_budget_return_no_image():
    cancellation = Event()
    cancellation.set()
    with pytest.raises(RenderStopped, match='cancelled'):
        PythonRenderer().render(replace(study_request(size=12), cancellation=cancellation))
    with pytest.raises(RenderStopped, match='budget'):
        PythonRenderer().render(replace(study_request(size=12), max_seconds=1e-12))


def test_unsupported_features_and_invalid_mesh_are_explicit():
    from waxworks.assets.container_look import container_look
    from waxworks.mesh_preview.container_mesh import Mesh

    request = study_request(size=12)
    with pytest.raises(ValueError, match='textures/lights unsupported'):
        PythonRenderer().render(replace(request, look=container_look()))
    bad = Mesh('invalid', 'glass', [(0, 0, 0)], [(0, 1, 2)])
    with pytest.raises(ValueError, match='triangle indices'):
        PythonRenderer().render(replace(request, meshes=(bad,)))


def test_metal_selection_is_lazy_and_has_no_silent_cpu_fallback():
    class UnavailableMetal(MetalRenderer):
        def _setup(self):
            raise RenderUnavailable('device unavailable')

    class Config(WaxworksConfig):
        def get_renderer_class(self):
            return UnavailableMetal

    with pytest.raises(RenderUnavailable, match='device unavailable'):
        build_injector(Config()).inject(RenderService).render(study_request(size=12))


def test_depth_order_camera_and_png_payload():
    import struct
    import zlib

    from waxworks.assets.meta_object import camera_parameters
    from waxworks.mesh_preview.container_mesh import Mesh

    request = study_request(size=32)
    near = Mesh('front', 'steel', [(-.06, -.02, 0), (.06, -.02, 0), (0, -.02, .1)], [(0, 1, 2)])
    far = Mesh('back', 'amber', [(-.06, .02, 0), (.06, .02, 0), (0, .02, .1)], [(0, 1, 2)])
    camera = replace(request.look.camera, parameters=camera_parameters(
        location=(0, -.23, .05), target=(0, 0, .05)))
    request = replace(request, meshes=(near, far), look=replace(request.look, camera=camera))
    renderer = PythonRenderer()
    image = renderer.render(request)
    assert image.rgba == renderer.render(replace(request, meshes=(far, near))).rgba
    center = (16*32+16)*4
    front = renderer.render(replace(request, meshes=(near,)))
    assert image.rgba[center:center+4] == front.rgba[center:center+4]
    raw = image.png_bytes()
    assert struct.unpack('>II', raw[16:24]) == (32, 32)
    length = struct.unpack('>I', raw[33:37])[0]
    rows = zlib.decompress(raw[41:41+length])
    assert b''.join(rows[y*129+1:(y+1)*129] for y in range(32)) == image.rgba
    camera = replace(camera, parameters=camera_parameters(location=(0, -.23, .05), target=(.03, 0, .05)))
    shifted = renderer.render(replace(request, look=replace(request.look, camera=camera)))
    assert shifted.rgba != image.rgba


def test_clipping_failure_can_be_corrected_and_capabilities_are_inspectable():
    from waxworks.mesh_preview.container_mesh import Mesh

    request = study_request(size=12)
    behind = Mesh('behind', 'glass', [(0, -1, 0), (1, -1, 0), (0, -1, 1)], [(0, 1, 2)])
    renderer = PythonRenderer()
    with pytest.raises(ValueError, match='near/far'):
        renderer.render(replace(request, meshes=(behind,)))
    assert renderer.render(request).width == 12
    assert 'refraction' in renderer.capabilities().unsupported
    assert MetalRenderer().capabilities().backend == 'metal'


def test_default_config_prefers_metal_without_requiring_a_device_at_injection():
    service = build_injector(WaxworksConfig()).inject(RenderService)
    assert isinstance(service.renderer, MetalRenderer)
    assert service.renderer.capabilities().backend == 'metal'
    reference = build_injector(ReferenceConfig()).inject(RenderService)
    assert reference.renderer.capabilities().backend == 'python'
