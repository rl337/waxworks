"""Real injector with deterministic inventory, no GPU imports needed."""

import pytest

from waxworks.di import WaxworksConfig, build_injector
from waxworks.rendering.backends import (
    BackendChain,
    BackendFactory,
    CudaBackend,
    GB10Backend,
    GenericRendererBackend,
    HardwareAcceleration,
    M5Backend,
    MetalBackend,
    OpenGLBackend,
    OptixBackend,
    WebGLBackend,
)
from waxworks.rendering.devices import Backend, Device
from waxworks.rendering.metal_optimization import MetalPlan
from waxworks.rendering.nvidia_optimization import (
    CudaPolicy,
    NvidiaPolicies,
    OptixPolicy,
)
from waxworks.rendering.render_contract import RenderUnavailable


@pytest.mark.parametrize(
    "api,name,expected",
    [
        ("metal", "Apple M5 Max", M5Backend),
        ("metal", "Apple M5", M5Backend),
        ("metal", "Apple M4 Max", MetalBackend),
        ("metal", "Apple M5 Max simulator", MetalBackend),
        ("cuda", "NVIDIA inventory only: NVIDIA GB10", GB10Backend),
        ("cuda", "NVIDIA GB100", CudaBackend),
        ("cuda", "NVIDIA RTX 5090", CudaBackend),
        ("cuda", "NVIDIA GB10\nNVIDIA RTX", CudaBackend),
        ("optix", "NVIDIA GB10", OptixBackend),
        ("opengl", "NVIDIA GB10", OpenGLBackend),
        ("webgl", "Apple M5 Max", WebGLBackend),
        ("python", "arm64", GenericRendererBackend),
    ],
)
def test_first_eligible_implementation(api, name, expected):
    chain = build_injector().inject(BackendChain)
    assert type(chain.resolve(Device(Backend(api), True, name))) is expected


def test_specific_before_generic_constructs_one_and_probes_once():
    calls = []

    class Factory(BackendFactory):
        def create(self, handler):
            calls.append(handler)
            return handler

    def probe(api):
        calls.append(api)
        return Device(api, True, "NVIDIA GB10" if api == Backend.CUDA else "Apple M4")

    chain = BackendChain(Factory())
    assert chain.select((Backend.METAL, Backend.CUDA), probe) is GB10Backend
    assert calls == [Backend.METAL, Backend.CUDA, GB10Backend]
    with pytest.raises(RenderUnavailable):
        chain.resolve(Device(Backend.CUDA, False, "NVIDIA GB10"))
    assert len(calls) == 3
    assert issubclass(GB10Backend, CudaBackend)
    assert issubclass(CudaBackend, HardwareAcceleration)
    assert issubclass(HardwareAcceleration, GenericRendererBackend)


def test_gb10_refines_only_optical_jobs_with_optix():
    chain = build_injector().inject(BackendChain)
    gb = chain.resolve(Device(Backend.CUDA, True, "NVIDIA GB10"))
    assert gb.optical_api(True) == Backend.OPTIX
    assert gb.optical_api(False) == Backend.CUDA
    assert (
        chain.resolve(Device(Backend.CUDA, True, "RTX")).optical_api(True)
        == Backend.CUDA
    )


def test_m5_family_preserves_workload_gates():
    chain = build_injector().inject(BackendChain)
    settings = dict(width=1280, height=720, samples=64, plants=False)
    for name in ("Apple M4", "Apple M5", "Apple M5 Max"):
        selected = chain.resolve(Device(Backend.METAL, True, name))
        assert selected.snowdrift(name, **settings).tile == (name == "Apple M5 Max")
        assert selected.snowdrift(name, **(settings | dict(plants=True))) == MetalPlan()


def test_project_overrides_only_the_selected_kernel_policy():
    class Small(CudaPolicy):
        def block_size(self, optical):
            return 64 if optical else 128

    class Build(OptixPolicy):
        def fast_trace(self, optical):
            return False

    class Custom(WaxworksConfig):
        def get_cuda_policy_class(self):
            return Small

        def get_optix_policy_class(self):
            return Build

    custom = build_injector(Custom()).inject(NvidiaPolicies)
    assert custom.defines("cuda", True) == b"#define WW_BLOCK_SIZE 64\n"
    assert custom.defines("cuda", False) == b"#define WW_BLOCK_SIZE 128\n"
    assert b"PREFER_FAST_BUILD" in custom.defines("optix", True)
    assert b"PREFER_FAST_TRACE" in build_injector().inject(NvidiaPolicies).defines(
        "optix", True
    )


def test_project_cpu_selection_survives_auto():
    from waxworks.actions import RenderActions
    from waxworks.rendering.material_study import study_request
    from waxworks.rendering.python_renderer import PythonRenderer

    class Reference(WaxworksConfig):
        def get_renderer_class(self):
            return PythonRenderer

    result = (
        build_injector(Reference()).inject(RenderActions).render(study_request(size=8))
    )
    assert result.image.backend == "python" and result.fallback is None


def test_local_optical_selection_is_concrete_before_checkpointing(tmp_path):
    from waxworks.rendering.devices import Discovery, NvidiaTarget, Selection
    from waxworks.rendering.optical_batch import OpticalExecution

    class Inventory(Discovery):
        def probe(self, backend):
            return Device(backend, True, "NVIDIA GB10")

    class Fixture(WaxworksConfig):
        def get_discovery_class(self):
            return Inventory

    engine = build_injector(Fixture()).inject(OpticalExecution)
    headers = tmp_path / "archive"
    policy = Selection(target=NvidiaTarget(headers=headers))
    assert engine.select(policy).backend == Backend.CUDA
    headers.touch()
    assert engine.select(policy).backend == Backend.OPTIX
    assert engine.select(Selection(Backend.CUDA)).backend == Backend.CUDA
    with pytest.raises(ValueError):
        Selection(target=NvidiaTarget(host="remote"))


def test_explicit_desktop_gl_when_available():
    from waxworks.actions import RenderActions
    from waxworks.rendering.devices import Discovery, Selection
    from waxworks.rendering.material_study import study_request

    device = Discovery().probe(Backend.OPENGL)
    if not device.detected:
        pytest.skip(device.detail)
    actions = build_injector().inject(RenderActions)
    request = study_request(size=32)
    desktop = actions.render(request, Selection(Backend.OPENGL)).image
    cpu = actions.render(request, Selection(Backend.CPU)).image
    assert desktop.backend == "opengl"
    assert max(abs(a - b) for a, b in zip(desktop.rgba, cpu.rgba, strict=True)) <= 2


def test_browser_transparency_preserves_face_order_and_uvs(tmp_path):
    """Exercise real buffer generation with a recording GL context, no browser required."""
    import shutil
    import subprocess
    from importlib.resources import files

    node = shutil.which("node")
    jxa = shutil.which("osascript")
    if not (node or jxa):
        pytest.skip("Requires Node or macOS JavaScriptCore")
    renderer = (
        files("waxworks.mesh_preview").joinpath("material_renderer.js").read_text()
    )
    functions = renderer[
        renderer.index("  function upload(") : renderer.index("  return {draw(")
    ]
    harness = """
function test(indexedTransparency,extension,large){
const buffers=new WeakMap(),data={indexedTransparency};
let uploads=[],num=0;
const gl={createBuffer:()=>++num,bindBuffer:()=>{},getExtension:()=>extension,
  bufferData:(t,a,h)=>{uploads.push(a.slice())},UNSIGNED_SHORT:2,UNSIGNED_INT:4};
__FUNCTIONS__
const tri=[[0,1,2],[3,4,5]];
if(large)while(tri.length<21846)tri.push([0,1,2]);
const mesh={vertices:[[0,1,0],[1,1,0],[0,1,1],[0,2,0],[1,2,0],[0,2,1]],
triangles:tri,uvs:Array.from({length:tri.length*3},(_,i)=>[i,0])};
const b=buffer(mesh,0,0,true);
if(uploads.length!==2)throw Error('first upload');
buffer(mesh,0,0,true);
if(uploads.length!==2)throw Error('reuploaded');
buffer(mesh,Math.PI,0,true);
if(uploads.length!==3)throw Error('camera change');
if(indexedTransparency&&(!large||extension)){
 if(uploads[1][0]!==3||uploads[2][0]!==0||b.type!==(large?4:2))throw Error('indices');
}else if(uploads[1][6]!==3||uploads[2][6]!==0)throw Error('seam');
}
test(true,false,false);test(false,false,false);test(true,false,true);test(true,true,true);
"passed"
"""
    script = tmp_path / "webgl.js"
    script.write_text(renderer + "\n" + harness.replace("__FUNCTIONS__", functions))
    runtime = [node] if node else [jxa, "-l", "JavaScript"]
    subprocess.run([*runtime, str(script)], check=True, timeout=10)


def test_optimization_inventory_tracks_owners_and_published_writeups():
    from pathlib import Path

    guide = (Path(__file__).parents[1] / "docs/sphinx/renderer-optimizations.rst").read_text()
    for handler in BackendChain.handlers:
        entries = handler.supported_optimizations()
        for key, owner in entries.items():
            assert issubclass(handler, owner)
            assert key in vars(owner)["local_optimizations"]
            assert guide.count(f".. _{key}:\n") == 1
        entries.clear()
        assert handler.local_optimizations == () or handler.supported_optimizations()

    assert M5Backend.supported_optimizations()["metal-refit"] is MetalBackend
    assert "snow-tiles" not in MetalBackend.supported_optimizations()
    assert GB10Backend.supported_optimizations()["optical-batch"] is CudaBackend
    assert OptixBackend.supported_optimizations()["optical-batch"] is CudaBackend
    assert "gb10-optix" not in OptixBackend.supported_optimizations()
