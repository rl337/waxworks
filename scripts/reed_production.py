"""Shared UHD renderer for absolute timeline requests and motion delivery."""

from hashlib import sha256

from reed_draft import ROOT, SIZE, STORM_PLATE, plate, still, with_weather
from reed_exposure import DELIVERY, expose, integrate, wings

from waxworks.environment.meadow_scene import MeadowScene

FPS = DELIVERY.output_fps
FRAMES = 228 * FPS
WIDE, GROWTH, VISITS, RETURN, BLEND = (s * FPS for s in (29, 38, 128, 198, 222))


def delivery_workers(frames, default):
    """Select CPU concurrency for a recognised SparkStation production shot.

    On GB10, four to eight lanes took 29.54 to 23.75 seconds across the
    corrected meadow and entry excerpts, and 10.28 to 6.83 on the dry
    return. Bee visits regressed from 24.26 to 27.84. These are encoded
    segment times, excluding remote setup. Keep mixed jobs, storm blends,
    serial overrides and unknown devices on their normal host budget.
    """
    if default != 4 or not (
        GROWTH <= min(frames) and max(frames) < VISITS
        or RETURN <= min(frames) and max(frames) < BLEND
    ):
        return default
    from waxworks.rendering.devices import Backend, Discovery

    return 8 if Discovery().probe(Backend.CUDA).profile == "gb10" else default


def with_cycle(levels, frames, work, *, session_size=2, local_cuda=False,scene=MeadowScene(),workers=None,output_size=None,hdr_sky=False):
    """Prepare only the requested scenes, keeping the storm pool alive during work."""
    if len(levels) != FRAMES or not frames or any(not 0 <= f < FRAMES for f in frames):
        raise ValueError("Invalid production schedule")

    def run(weather):
        cycle = Cycle(levels, frames, weather,scene=scene,output_size=output_size,hdr_sky=hdr_sky)
        from contextlib import ExitStack

        from reed_samples import lanes, samples

        if workers is not None and (workers not in (4, 8) or lanes() < 4):
            raise ValueError("Expected a supported parallel host and four or eight workers")
        budget = workers or delivery_workers(frames, lanes())
        cycle.shutter_workers = budget
        with ExitStack() as stack:
            if any(GROWTH <= f < VISITS for f in frames):
                from reed_growth import acceleration, delivery_passes

                stack.enter_context(acceleration(cycle.take, delivery_passes(), workers=budget))
            if any(f >= VISITS for f in frames):
                stack.enter_context(samples(cycle, budget))
            return work(cycle)

    if (
        hdr_sky or min(frames) < GROWTH
        or max(frames) >= BLEND
        or (
            any(WIDE <= f < VISITS for f in frames)
            and not (ROOT / STORM_PLATE).exists()
        )
    ):
        options = {} if output_size is None else dict(output_size=output_size)
        if hdr_sky:
            options["hdr_sky"] = True
        return with_weather(run, session_size=session_size, local_cuda=local_cuda, **options)
    return run(None)


def visit_board(size,scene=MeadowScene()):
    """Match field topology, smooth camera, fur and the seed clearing on every board."""
    from bee_motion import stabilise
    from bench_bee_patch import Patch
    from reed_return import Landing

    patch = Patch(size=tuple(2 * x for x in size), density=2.0, strand_grid=4,scene=scene)
    patch.landing = Landing(patch)
    stabilise(patch)
    return patch


class Cycle:
    def __init__(self, levels, frames, weather,*,scene=MeadowScene(),output_size=None,hdr_sky=False):
        size = output_size or SIZE
        self.levels = tuple(levels)
        self.hdr_sky = hdr_sky
        self.weather = weather
        self.stats = {}
        self.inputs = {}
        self.opening = None
        if any(WIDE <= f < VISITS for f in frames):
            from bench_take import Take

            if hdr_sky:
                # Recreate the transition plate at native precision and resolution.
                key = []
                weather([911 / FPS], lambda _, rgb: key.append(rgb))
                if len(key) != 1 or key[0].dtype.kind != "f":
                    raise ValueError("Missing float transition plate")
                self.inputs["plate_sha256"] = sha256(key[0].tobytes()).hexdigest()
                self.take = Take(plate_factory=lambda: key,size=size,ss=2,scene=scene,linear_output=True)
            else:
                path = ROOT / STORM_PLATE
                if not path.exists():
                    ROOT.mkdir(parents=True, exist_ok=True)
                    weather([911 / FPS], lambda _, rgb: still(911, rgb))
                self.inputs["plate_sha256"] = sha256(path.read_bytes()).hexdigest()
                self.take = Take(plate_factory=plate, size=size, ss=2,scene=scene)
            # The exact float64 implementation is the delivery path. Compile
            # once for the whole growth section, including arbitrary seeks.
            # Explicit device trials replace this binding within their own cycle.
            from functools import partial

            from waxworks.environment.draba_temporal import DrabaLeaves

            blades = DrabaLeaves()
            self.take.temporal_leaves = partial(
                blades.generate, blades.transform.evaluate
            )
        if any(VISITS - 5 * FPS <= f < RETURN for f in frames):
            self.patch = visit_board(size,scene)
            if any(VISITS - 5 * FPS <= f < VISITS for f in frames):
                self.take.approach = Approach(self.take, self.patch)
        if max(frames) >= RETURN:
            from reed_return import Return

            self.closing = Return(size=tuple(2 * x for x in size),scene=scene)
        if max(frames) >= BLEND:
            # Same uncompressed first pose for a random seek and the movie.
            self.opening = self.storm_frames([0])[0]
            self.inputs["opening_sha256"] = sha256(self.opening.tobytes()).hexdigest()

    def storm_frames(self, frames):
        """Use the identical CUDA sampler in single-frame and paired delivery jobs."""
        times = [t for f in frames for t in DELIVERY.times(f, self.levels[f])]
        images = []
        pending = []

        def collect(t, image):
            f = frames[len(images)]
            pending.append(self.take.composite_wide(image, t) if f >= WIDE else image)
            count = 1 << self.levels[f]
            if len(pending) == count:
                images.append(integrate(pending, count))
                pending.clear()

        batches = self.weather(times, collect)
        if pending or len(images) != len(frames):
            raise ValueError("Missing CUDA shutter samples")
        self.stats["cuda_batches"] = batches
        return images

    def frame(self, f):
        """Render one absolute frame, including each shutter sample and readback."""
        level = self.levels[f]
        self.stats = dict(scene_samples=1 << level, backend="native-cpu")
        if f < GROWTH:
            self.stats.update(section="storm", backend="cuda-volume+native-cpu")
            return self.storm_frames([f])[0]
        if f < VISITS:
            self.stats["section"] = "growth"
            fast = getattr(self.take, "growth", None)
            if fast:
                self.stats["growth_passes"] = list(fast.flags)
            if fast and "parallel" in fast.flags and level:
                return fast.expose(f, level)
            self.take.organ_cache = {} if level else None
            try:
                return expose(self.take.frame, f, level)
            finally:
                self.take.organ_cache = None
        from reed_samples import parallel_frame

        concurrent = level and getattr(self, "sample_pool", None)
        if f < RETURN:
            self.stats.update(section="pollinators", wing_samples=1 << (4 - level))
            wings(self.patch, level)
            if concurrent:
                return parallel_frame(self, f, level, self.patch, 128)
            self.patch.body_cache = {} if level else None
            try:
                return expose(lambda t: self.patch.render(t - 128), f, level)
            finally:
                self.patch.body_cache = None
        self.stats["section"] = "return"
        if concurrent:
            return parallel_frame(self, f, level, self.closing, 198, closing=True)
        return expose(lambda t: self.closing.shot(t - 198, self.opening), f, level)


class Approach:
    """Express the growth camera in the loaded flower's local coordinates."""

    def __init__(self, take, patch):
        import numpy as np

        from waxworks.environment.pimpernel_fruit import flower_frame

        path, x, y, z = flower_frame(1, 5)
        stem, rotation = patch.first.frame(0)
        self.origin = take.rooted(path[-1])
        self.basis = take.rot.T @ np.stack([x, y, z], axis=1) @ rotation
        from bench_bee_sequence import VISIT_KEY

        self.key = VISIT_KEY @ self.basis.T
        self.tip = stem[-1] * 1000
        self.patch = patch

    def prepare(self):
        """Reuse the first pose through the blend. Camera and focus still move.

        The incoming board always sees time zero while the outgoing meadow
        advances. Only cache world-space flower geometry. Compute projection,
        screen-dependent detail, wings, shading and depth for each shutter.
        """
        from copy import copy

        self.patch = copy(self.patch)
        self.patch.fast_field = True
        self.patch.entry_geometry = tuple(self.patch.flower_geometry(0))

    def optics(self, take, t):
        import numpy as np
        from bee_route import UP, mix
        from bench_take import rotation

        from waxworks.environment.pimpernel import ramp

        target, d, tilt, yaw, focal = take.framing(t, take.draba, take.landing)
        front = np.array([0, np.cos(tilt), -np.sin(tilt)]) @ rotation(yaw)
        target = self.tip + (target - self.origin) @ self.basis
        eye = target - d * (front @ self.basis)
        dest, look = self.patch.camera(0, np.zeros(3))
        w = ramp(t, 126.85, 128)
        # Follow an arc at logarithmic distance so the lens cannot cut
        # through the petals or accelerate abruptly on the way out.
        end = np.linalg.norm(dest - look)
        radial = mix((eye - target) / d, (dest - look) / end, w)
        aim = mix(target, look, w)
        return (
            aim + radial / np.linalg.norm(radial) * d * (end / d) ** w,
            aim,
            mix(UP @ self.basis, UP, w),
            mix(focal, 1.12, w),
        )

    def render(self, take, t, growth=None):
        from copy import copy

        import cv2

        from waxworks.environment.pimpernel import ramp

        # Isolate depth, view and wing state for each concurrent shutter.
        patch = copy(self.patch)
        wings(patch, 0)
        patch.object_costs = getattr(take,"object_costs",None)
        patch.approach_seconds = t
        patch.shutter_pose = self.optics(take, min(128,t+1/60))
        visit = patch.render(0, optics=self.optics(take, t))
        weight = ramp(t, 126.55, 126.85)
        if growth is None:
            return visit
        return cv2.addWeighted(growth, 1 - weight, visit, weight, 0)
