"""Measured Metal choices for Waxworks renderers.

Read with `python -m pydoc waxworks.rendering.metal_optimization`. No Metal
import, device discovery, file access, compilation or scene mutation occurs
here. The application injector supplies MetalOptimizationPolicy to renderers.
Override WaxworksConfig.get_metal_optimization_class to compare another
policy. Keep the reference and the experiments independent of that selection.
"""

from dataclasses import dataclass

from waxworks.rendering.hardware import profile


@dataclass(frozen=True)
class MetalPlan:
    """Immutable inputs to shader compilation, geometry preparation and dispatch.

    ``lanes`` is the number of cooperating threads per pixel. ``threads`` is
    the preferred total per threadgroup, subject to the compiled pipeline.
    ``tile`` maps a 32-pixel block to 8 by 4 pixels without changing seeds.
    ``any_hit_ao`` permits first-blocker termination for binary ambient
    occlusion only. Transparent shadows still need ordered distances.
    ``snow_only`` removes growth, plant shading and camera branches and
    requires a guaranteed zero plant count. ``pose_once`` computes a crystal
    transform once before expanding its 504 vertices. Keep the original
    triangle order, arithmetic, full build at the first frame and rebuild
    every fourth frame thereafter. The plan never selects instancing,
    approximate sampling, rejection grids or ray queues.

    A plan owns no buffers. Replan on changes to device, shader features,
    dimensions or sample count. Compile separate pipelines when shader
    defines change. Never reuse geometry solely because a plan matches.
    """

    lanes: int = 1
    threads: int = 32
    tile: bool = False
    any_hit_ao: bool = False
    snow_only: bool = False
    pose_once: bool = False

    def snowdrift_defines(self) -> str:
        """Return the Metal preprocessor header for direct, expanded Snowdrift.

        Feed this header to the v1 kernel before compilation. Keep fast math
        off and accumulate samples in ascending order. The kernel supports
        power-of-two lane counts up to 32. Raise ValueError for any other
        count. No diagnostic omissions or approximations can be activated
        by this header.

        >>> from waxworks.rendering.metal_optimization import MetalPlan
        >>> MetalPlan().snowdrift_defines().splitlines()[-1]
        '#define SNOW_ONLY 0'
        """
        if self.lanes not in (1, 2, 4, 8, 16, 32):
            raise ValueError("Invalid Snowdrift lane count")
        return (
            f"#define LANES {self.lanes}\n#define INSTANCED 0\n"
            f"#define TILE {int(self.tile)}\n#define EARLY_AO {int(self.any_hit_ao)}\n"
            f"#define SNOW_ONLY {int(self.snow_only)}\n"
        )

    def group_size(self, simd_width: int, maximum: int) -> int:
        """Return a legal number of threads for a compiled direct pipeline.

        Both inputs are hardware counts, not bytes or occupancy measurements.
        Cooperating lanes cannot cross SIMD boundaries. Round down to a
        whole SIMD group. A scalar kernel may use a smaller hardware limit.
        Raise ValueError for inconsistent limits or unsupported lane layouts.

        >>> from waxworks.rendering.metal_optimization import MetalPlan
        >>> MetalPlan(lanes=32, threads=1024).group_size(32, 500)
        480
        >>> MetalPlan().group_size(32, 16)
        16
        """
        if min(simd_width, maximum, self.threads, self.lanes) < 1:
            raise ValueError("Positive Metal thread counts required")
        if self.lanes & (self.lanes - 1) or simd_width % self.lanes:
            raise ValueError("Sample lanes must be a power of two dividing SIMD width")
        cap = min(self.threads, maximum)
        if cap < simd_width:
            if self.lanes != 1:
                raise ValueError("Cooperative sampling requires a full SIMD group")
            return cap
        return cap - cap % simd_width


class M5Tuning:
    """Measured Metal specialisation. Keep the Max-only gate inside the family."""

    def snowdrift(self, device, width, height, samples, plants):
        """Apply the proven shader only to the exact M5 Max workload."""
        if (" ".join(device.split()).casefold(), width, height, samples) != (
            "apple m5 max",
            1280,
            720,
            64,
        ) or plants is not False:
            return MetalPlan()
        return MetalPlan(
            lanes=32,
            threads=1024,
            tile=True,
            any_hit_ao=True,
            snow_only=True,
            pose_once=True,
        )


class MetalOptimizationPolicy:
    """Choose conservative or measured plans without probing hardware.

    Evidence and scope
    ------------------
    Snowdrift v1 on Apple M5 Max, 14 December 2026. Frames 96 through 103
    inclusive at 24 fps, 1280 by 720, 64 samples per pixel, seed 337.
    Six thousand crystals yield 1,008,000 triangles. Haze, transparent
    shadows, reflection, transmission and aperture sampling stay enabled.
    Four counterbalanced passes per job follow a warm-up per pipeline.
    Times below are mean milliseconds per completed frame, from pose
    preparation through pixel readback. Compilation, file I/O, comparison,
    encoding and transport are outside that interval. GPU timestamps include
    acceleration work. Compare within jobs, since load and clocks vary.

    A candidate must pass both the OptiX residual test and exact Metal
    RGBA comparison against its control. Peak and flicker limits are eight
    levels, with at most one connected pixel or consecutive frame over the
    three-level threshold. Also compare to the original expanded hashes.
    Passing against an instanced control alone does not restore that parity.

    Reproducing the injected comparison
    -----------------------------------
    With the private production and its pinned OptiX reference available,
    submit the following from a checkout with a running local watcher.
    The watcher starts a fresh process and no remote execution is needed.

    .. code-block:: shell

        .venv/bin/python productions/rain_cave/operations/watcher.py --submit snow-benchmark --timeout-seconds 360 -- --optimized

    The fixed controls are base (original triangle expansion), hoisted
    (one pose per crystal), and warp (one pose plus parallel samples, tiles
    and binary AO). Only selected comes from the injected policy. Compare
    the recorded plan and actual dispatch group in report.json with the
    per-frame timings and hashes in frames.jsonl. Each job uses a fresh
    directory below build/productions/snowdrift/benchmarks. These files
    are disposable evidence and never inputs to policy selection.

    In two complete jobs the original took 215.67 and 225.60 ms, hoisted
    took 162.80 and 164.81, warp took 119.94 and 120.41 and the injected
    plan took 99.41 and 100.36. Its GPU intervals were 89.40 and 89.81 ms.
    All 256 measured outputs, including 64 from the selected path, matched
    the original expanded hashes and passed the reference residual checks.
    The scene-specific result says nothing about unrelated film throughput.

    What transferred
    ----------------
    The two tiling trials took 214.61 and 216.59 ms with linear lanes,
    197.94 and 199.87 with 8 by 4 tiles, 214.18 and 215.38 with early AO
    alone, and 196.28 and 198.97 combined. Computing one pose per crystal
    reduced 199.92 to 163.92 and 213.69 to 167.42 without a pixel change.

    Adjacent SIMD lanes share one pixel. Each of 32 lanes evaluates two
    of the 64 samples. The writing lane sums in original sample order.
    Expanded trials went from 164.53 and 163.10 to 121.60 and 120.97.
    Compiling out unused plant logic brought a paired 121.09 and 120.59
    to 103.18 and 103.31. Delaying normals alone gave 121.02 and 120.55.
    The 32 versus 1024 thread dispatch trials measured 104.30 versus
    101.53 and 102.17 versus 99.54. Both used identical kernel text.
    The larger dispatch is specific to direct, expanded M5 Max rendering.

    Experiments kept out of the default
    -----------------------------------
    Reusing a static acceleration structure saved GPU work on 512-ray
    probes. Reducing the polling delay helped those probes but the full
    scene took 224.36 versus 224.59 ms. Never extrapolate probe latency
    to film throughput. A moving mesh invalidates static reuse.

    Instancing three meshes cut position uploads from 36,288,000 bytes
    to 402,144 bytes including transforms. Rebuilding the top level every
    frame took about 148 ms versus 152 with refits. Two pixels exceeded
    three levels versus expanded geometry. Full expanded rebuilds also
    moved individual channels by one level. Both missed exact parity.

    Omitting haze shadows saved about 40 ms in a diagnostic run, but
    changed the picture. A conservative 512 grid rejected 36.3 percent
    of 2,040,214,689 sunlight samples. Only 7.5 percent belonged to fully
    skippable active groups. No missed attenuation was observed. The grid
    increased 114.26 to 123.53 ms. Precomputed masks still lost time.
    Packing five steps into a per-pixel queue preserved pixels. Reducing
    storage from 4480 to 1920 bytes per group helped, yet the smallest
    layout cost about 161 ms versus 115 direct. No bandwidth counters
    were available. After specialisation and delaying normals, direct
    traversal took 103.38 and 103.31, the grid 113.64 and 113.70 and the
    compact queue 152.53 and 152.60. Keep these paths experimental.

    Useful negative controls
    ------------------------
    Replace the watcher option --optimized with --shader-cost for
    diagnostic omissions. At one lane the control took 147.91 ms versus
    73.69 without haze, 67.48 without direct shadows and 128.25 without
    mirrors. At 32 lanes --shadow-cost measured 114.19 ms versus 73.73
    without haze shadows, 90.93 without surface shadows and 56.34 without
    either. These alter the image. Their savings overlap and cannot be
    added. No omission is available in the selected plan.

    Use --instances and --tlas for geometry, --shader and --wide for sample
    parallelism, --expanded-shader for parity, --shadow-grid, --shadow-mask
    and --shadow-audit for rejection, and --compact-layout for queue costs.
    Use --pressure-expanded to isolate the plant branch from delayed
    normals and --pressure-large for the dispatch sweep. The two
    --pressure-retest jobs above reused the same optical work for all
    traversal choices. None of those experiments changes a default.

    Limits of the measurements
    --------------------------
    Only timestamp counters were accessible. A compiler ceiling of 32
    versus 1024 produced identical Apple GPU kernel text for direct,
    grid and compact paths. Actual dispatch size did affect timing.
    Register counts, spills and live occupancy remain unmeasured. Neither
    code size nor a pipeline limit proves occupancy. Recheck other devices,
    scene features and growth frames before transferring these choices.
    """

    def __init__(self, m5: M5Tuning = None):
        self.m5 = m5 if m5 is not None else M5Tuning()

    def inspection(self) -> MetalPlan:
        """Preserve one thread per inspection pixel and the 32-thread cap.

        The inspection shader uses neither aperture cooperation nor the
        Snowdrift material model. Its caller retains 16-row cancellation
        checkpoints. No shader features are inferred from device names.
        """
        return MetalPlan()

    def snowdrift(
        self, device: str, *, width: int, height: int, samples: int, plants: bool
    ) -> MetalPlan:
        """Select a plan for the fixed Snowdrift v1 optical kernel.

        Pass Metal's device name, positive dimensions in pixels, samples
        per pixel and whether any frame may use plant geometry. Unknown
        features, other devices or sizes use the scalar reference. Raise
        ValueError for nonpositive dimensions or counts. This selector
        assumes the v1 6000-crystal mesh and four-frame rebuild schedule.
        The caller must check the compiled limits with MetalPlan.group_size.

        >>> from waxworks.rendering.metal_optimization import MetalOptimizationPolicy
        >>> policy = MetalOptimizationPolicy()
        >>> settings = dict(width=1280, height=720, samples=64)
        >>> plan = policy.snowdrift("Apple M5 Max", **settings, plants=False)
        >>> plan.lanes, plan.group_size(32, 1024), plan.snow_only
        (32, 1024, True)
        >>> policy.snowdrift("Apple M5 Max", **settings, plants=True).snow_only
        False
        >>> policy.snowdrift("Other GPU", **settings, plants=False).lanes
        1
        """
        if min(width, height, samples) < 1:
            raise ValueError("Positive dimensions and sample count required")
        if profile("metal", device) != "m5":
            return MetalPlan()
        return self.m5.snowdrift(device, width, height, samples, plants)
