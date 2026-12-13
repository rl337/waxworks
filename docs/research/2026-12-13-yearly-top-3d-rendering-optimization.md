# Yearly Digest: Key Posts on 3D Rendering, Ray Tracing & Optimization (Dec 2025 – Dec 2026)

Curated selection of the highest-signal / highest-engagement posts and linked research on real-time rendering, ray/path tracing, BVH/acceleration structures, ReSTIR, generative/neural methods, and throughput/optimization. Focus is implementation-level advances rather than pure game benchmarks. Not an exhaustive ranked list of 100; these are the standouts from X searches and related literature.

## Major Research & Technique Advances

### AMD Tetrahedral Cages (BVH Memory & Update Cost)
- Demo: ~25k independently animated plants / ~500M triangles after LOD, 60+ FPS @ 1080p on RX 9070 XT.
- Conventional dense BLAS: up to 80 GB BVH + >300 ms updates.
- Tetrahedral cages: ~1.7 GB BVH + ~3.3 ms updates (~47× memory, ~90× update speedup). Dense geometry + BVH stay static; only coarse cage deforms; rays are transformed into rest-pose for intersection.
- Key post: https://x.com/Brparadox/status/2102077780347457872
- GPUOpen write-up: https://gpuopen.com/learn/how-tetrahedral-cages-significantly-reduce-bvh-memory-usage/
- Follow-up source / API: https://gpuopen.com/learn/amd-worldmotion-tetcageapi/
- Paper: Ray Tracing Massive Amounts of Animated Geometry (Gruen et al.)

### NVIDIA ReSTIR PT Enhanced
- Algorithmic + engineering improvements to ReSTIR path tracing: 2–3× faster, lower visual/numerical error, better robustness.
- Reciprocal neighbor selection halves spatial reuse cost; footprint-based reconnection; duplication maps; unified reservoirs for direct + GI; better disocclusion/color noise handling.
- Key posts: https://x.com/Sebasti66855537/status/2046000636626346451 , https://x.com/ssh4net/status/2046073385395146849
- Paper / page: https://research.nvidia.com/labs/rtr/publication/lin2026restirptenhanced/
- Related: Compatibility-Guided Neighbor Selection for ReSTIR (Best Paper HPG 2026) — http://research.nvidia.com/labs/rtr/publication/junkins2026compatibility/

### NVIDIA RTX Mega Geometry / Microsoft Clustered Geometry / Partitioned TLAS
- Handles massive dynamic scenes; updates up to 100× faster than previous methods; enables full-fidelity path tracing of high-detail geometry (including Nanite-style).
- Microsoft DirectX Raytracing update (Clustered Geometry + Partitioned TLAS): large reductions in rebuild cost and memory (example: ~90% less acceleration structure memory in one sample).
- Key posts: https://x.com/NVIDIAGeForce/status/2031475180057350301 , https://x.com/GeForce_JacobF/status/2031394569527636452
- Coverage: https://www.techspot.com/news/114400-microsoft-directx-update-could-slash-ray-tracing-memory.html

### AMD GenSS: Generative Supersampling for Real-Time Path Tracing
- Generative model (fine-tuned FLUX.2 [klein] 4B, flow matching) initialized from scene normals/geometry rather than noise, steered by sparse path-traced lighting.
- After warm-up, averages ~0.25 spp while recovering high-frequency detail better than compared baselines (PSNR/SSIM/LPIPS) on test scenes.
- SIGGRAPH Asia 2026 Technical Communications.
- Key post: https://x.com/cutetoxicguy/status/2130731707490025850
- GPUOpen: https://gpuopen.com/learn/genss-generative-supersampling-research/
- PDF: https://gpuopen.com/download/genss_generative_supersampling.pdf (DOI 10.1145/3829339.3847815)

### Variable Rate Ray Tracing (Call of Duty: MW4 / SIGGRAPH 2026 Advances in Real-Time Rendering)
- On-screen ray reallocation + load balancing for fixed frame time, reduced disocclusion/lag-on-movement artifacts. Aimed at making RT viable in competitive multiplayer.
- Key post: https://x.com/olej3d/status/2077390751634178084

### Other Notable Techniques
- VoroTracing: co-designed traversal making ray-based view synthesis competitive with rasterization (depth-of-field, distortion). https://arxiv.org/abs/2608.17682v1
- Chinese researchers: ray-tracing algorithm up to 59% faster with <1% extra memory (Wccftech coverage).
- three-mesh-bvh GPU performance doubling: https://x.com/benhouston3d/status/2131113471827648983
- WebGPU / Three.js path tracers and BVH work (multiple indie posts; see also https://c-none.github.io/ray-tracing-on-WebGPU/ and related repos).

## High-Throughput / Practical Implementation Posts

- Massive voxel real-time ray tracing (~1B voxels / 4 km scene at ~4.8 ms / ~200 FPS p100 on 4060 Ti; physics often the bigger bottleneck): multiple posts by @idobbins.
- UE5 custom path-traced lighting (100+ FPS native 1440p on 4080 + DLSS Ray Reconstruction; multi-bounce MC GI/reflections/refraction, photon caustics, dynamic BVH for destruction): @zivnadav.
- GPU instancing bringing 16k mesh copies from ~17 FPS to 60 FPS: @anxuanng.
- WebGL/Three.js optimization playbooks (static batching, vertex-shader animation, time-sliced streaming, gltfpack): various posts.
- Frame generation / Reflex / neural upscaling discussions (Cyberpunk path tracing at high effective FPS, Apex Neural Rendering claims, etc.).
- GTA VI PC port reverse-engineering / optimization work (descriptor caching, mesh shaders, RT improvements on AMD, Hybrid UM, etc.) — numerous technical updates throughout the year.
- Apple Silicon UE5.9 optimizations (core routing, memory, MetalFX, VSM fixes) while keeping Lumen/RT enabled.

## Recurring Themes
- Acceleration structure memory and update cost for dynamic/animated geometry remain a primary bottleneck; proxy/cage, clustered, and Mega Geometry approaches are the main attack vectors.
- Spatiotemporal sample reuse (ReSTIR family) continues to be refined for both quality and raw speed.
- Generative / neural reconstruction (GenSS, ray reconstruction, frame gen) is shifting the sampling budget from pure Monte Carlo toward guided inference.
- Hardware ray tracing + software techniques (BLAS refit, two-level BVH, any-hit, Russian roulette, etc.) are being co-designed for production throughput.
- WebGPU and compute-shader path tracers are maturing; cross-API texture sharing experiments appear.

## Selected Reference Permalinks
- AMD tetrahedral cages: https://gpuopen.com/learn/how-tetrahedral-cages-significantly-reduce-bvh-memory-usage/
- ReSTIR PT Enhanced: https://research.nvidia.com/labs/rtr/publication/lin2026restirptenhanced/
- GenSS: https://gpuopen.com/learn/genss-generative-supersampling-research/
- NVIDIA RTR publications index: http://research.nvidia.com/labs/rtr/publication/
- AMD Advanced Rendering Research: https://gpuopen.com/advanced-rendering-research/

Generated from X keyword/semantic searches covering ~Dec 2025–Dec 2026, prioritizing engagement, research citations, and direct relevance to optimization/throughput. Update by re-running targeted searches for new SIGGRAPH/HPG/EGSR work or high-view posts.
