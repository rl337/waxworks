# Riverbed Resonance CUDA study

Run from the Waxworks root with the existing frame 192 scene exports under
`build/scenes/rain_cave`, the project's Python dependencies and a C++17 compiler.

```sh
.venv/bin/python productions/rain_cave/native_experiments/cuda/run.py --width 64
.venv/bin/python productions/rain_cave/native_experiments/cuda/run.py --host USER@HOST --width 512
```

Use the SSH option only during a free GPU window. It checks for resident compute
processes before unpacking and again before rendering. This check cannot reserve
the GPU. SSH must already trust the host. The destination needs Linux, tar,
timeout, sha256sum, nvidia-smi and /usr/local/cuda/bin/nvcc with a host compiler.
A temporary directory holds the source, packed geometry, compiler files and RGB
output. Shell exit cleanup is best effort if the OS or connection fails.
Only the local output directory under build/probes is retained on normal exit.

CPU and CUDA share the same 24-interface tracer, linear accumulation and tone
mapping. The 128 disk, film and shutter samples drive camera interpolation at
eight seconds. Geometry is static. The environment, lighting, materials and
background selection are approximations. This is a standalone study with one
path per camera sample. Compare the two lossless outputs at matching widths.
Provisional absolute channel error limits are mean 1 and 99th percentile 8
in 8-bit RGB. Inspect glass edges separately. These limits apply only to the
paired implementations, not the published Metal still. Timings exclude scene
construction, transfers, compilation, tone mapping and encoding.

### PERF-12 offline regression

From the checkout root run `mkdir -p build && c++ -std=c++17 -O2 productions/rain_cave/native_experiments/cuda/robustness.cpp -o build/robustness && build/robustness`.
This exercises the shared integrator on the host. The two closed grids previously
missed 512 perimeter points because zero times an infinite reciprocal gave NaN.
Parallel rays now test closed slab membership directly. Recheck device code and
timings separately before adopting the change in a production renderer.

### Packed probe validation

From this directory, run `python3 validate.py --simulate` with C++17 to
exercise the packed scene offsets, 128-thread block indexing, partial final
block and RGB comparison on CPU. This cannot emulate GPU arithmetic, races,
driver failures or OptiX. Run `python3 validate.py --host USER@SPARK` for
actual GB10 CUDA evidence. Both use 8,460 probes and an absolute linear RGB
limit of 1e-5 against the direct host path, alongside analytic red checks.

The Spark path targets sm_121, checks the ComfyUI queue, memory and GPU
activity before launch, and allows the idle ComfyUI process on port 8188.
It verifies input and report hashes and cleans the temporary directory on
shell exit. No fallback. Successful reports live under build/river-validation
in the outer checkout. Test coverage is limited to the Riverbed traversal.

## PERF-16 optical sequence

Run from the checkout root with Waxworks, NumPy, Pillow and resvg_py.
Use the existing Riverbed export containing camera.json, the optical nodes,
triangles, label atlas and background buffers. Supply the pinned OptiX archive
described in the native rendering guide. No dependency or SDK is downloaded.

```sh
python productions/rain_cave/native_experiments/cuda/sequence.py \
    --scene build/scenes/rain_cave --backend optix --headers build/headers.tar.gz \
    --host USER@HOST --width 3840 --start 192 --stop 193
```

Use --backend cuda without --headers for CUDA. Use --local instead of --host
on a Linux NVIDIA machine. Stop is exclusive. Try 288 to 291 at width 512
to sample actual camera motion. Frames 192 and 193 have identical cameras.
The background crop is specific to this neighbourhood. Optical faces take
priority only over exact ordered fallback duplicates. Do not generalise that
rule to intentionally coincident surfaces. Moving debris, rain and final
Metal lighting are not reproduced.

Outputs are under build/productions/riverbed-resonance/optics/verified.
Use --resume with identical inputs to verify and reuse successful frames.
The lock directory protects one writer. Only remove a stale lock after
checking that its writer is gone. Device timing excludes local export,
PNG encoding and receipt writes. Batch overhead includes SSH and queue checks.
Frame 192 at 4K uses provisional CUDA vs OptiX RGB limits of mean 0.00025,
peak 4 and 80 pixels above one level. Review motion separately.
