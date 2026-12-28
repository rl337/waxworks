# Riverbed Resonance CUDA study

Run from the Waxworks root with the existing frame 192 scene exports under
`build/scenes/rain_cave`, the project's Python dependencies and a C++17 compiler.

```sh
.venv/bin/python productions/rain_cave/native_experiments/cuda/run.py --width 64
.venv/bin/python productions/rain_cave/native_experiments/cuda/run.py --host "$(.venv/bin/python src/waxworks/workstations.py sparkstation)" --width 512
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
