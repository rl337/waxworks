"""Shot-scoped acceleration of the normal growth frame. No new render entry point."""

import ctypes as ct
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack, contextmanager

import numpy as np


def shutter_workers():
    """Budget CPU shutter samples per production cycle, independent of GPU API.

    On an 18-core, 128 GiB Apple Silicon host, four versus eight workers
    took 5.57 vs 3.97 s for meadow frame 2964, 4.48 vs 2.96 s for bee
    frame 3996 and 3.86 vs 2.48 s for dry return frame 5268. All twelve
    runs matched serial RGB. Peak process memory reached 10.6 GiB. Reserve
    additional headroom for concurrent hybrid delivery and native buffers.

    Linux ARM defaults to four. The production cycle can raise this for
    measured shots on a verified GB10 host.
    Unsupported hosts and unknown memory sizes use serial rendering. Set
    WAXWORKS_REED_SERIAL=1 to reproduce the reference on any host.
    """
    import platform

    if os.getenv("WAXWORKS_REED_SERIAL") == "1":
        return 1
    if (sys.platform, platform.machine()) not in {
        ("darwin", "arm64"),
        ("linux", "aarch64"),
    }:
        return 1
    try:
        memory = os.sysconf("SC_PHYS_PAGES") * os.sysconf("SC_PAGE_SIZE")
    except (AttributeError, ValueError, OSError):
        return 1
    cores = os.cpu_count() or 1
    if memory < 64 * 1024**3 or cores < 8:
        return 1
    if sys.platform == "darwin" and cores >= 16 and memory >= 128 * 1024**3:
        return 8
    return 4


def delivery_passes():
    """Enable the exact parallel CPU passes on supported hosts."""
    if shutter_workers() == 1:
        return ()
    return ("shadow", "post", "parallel")


class Growth:
    def __init__(self, take, pool, flags, stack, workers):
        from bench_take import native

        if "parallel" in flags:
            if set(flags) - {"shadow", "post", "parallel", "compare"}:
                raise ValueError("Concurrent exposures require independent CPU passes")
            # Explicit parallel diagnostics can run on serial-only hosts.
            self.workers = workers if workers is not None else max(4, shutter_workers())
            if self.workers not in (4, 8):
                raise ValueError("Expected four or eight growth workers")
            self.exposures = stack.enter_context(
                ThreadPoolExecutor(max_workers=self.workers)
            )
        self.pool = pool
        self.flags = flags
        self.n = native(growth=True)
        p, i = ct.c_void_p, ct.c_int
        self.n.shadow_rows.argtypes = [p, p, i, i]
        self.n.shadow_rows.restype = None
        self.n.depth2.argtypes = [p, p, i, i, i]
        self.n.depth2.restype = None

        self.take = take
        if "gpu" in flags or "clock" in flags:
            from waxworks.rendering.backends import (
                GB10Backend,
                GenericRendererBackend,
                M5Backend,
            )

            backend = M5Backend if sys.platform == "darwin" else GB10Backend
            if "gpu" not in flags:
                backend = GenericRendererBackend
        if "clock" in flags:
            from waxworks.di import build_injector
            from waxworks.rendering.temporal import TemporalCompiler, shoot_clocks

            attrs = np.empty((len(take.sites), 12), "f")
            self.n.tuft_bindings.argtypes = [i, p, p]
            self.n.tuft_bindings.restype = None
            self.n.timed_meadow.argtypes = [p, i, p, p, p]
            self.n.timed_meadow.restype = None
            self.n.tuft_bindings(len(attrs), take.sites.ctypes.data, attrs.ctypes.data)
            compiler = build_injector().inject(TemporalCompiler)
            self.clock = stack.enter_context(
                compiler.bind(
                    shoot_clocks(
                        attrs[:, :10], expansion=attrs[:, 10], lean=attrs[:, 11]
                    ),
                    backend,
                )
            )
        if "gpu" in flags and "shadow" in flags:
            self.n.shadow_pose.argtypes = [p, p]
            self.n.shadow_pose.restype = None
            self.kernel = ShadowKernel(take, stack, backend)

    def expose(self, frame, level):
        """Share immutable terrain and sites, isolate camera, cache and z-buffer.

        Native contact updates still run in site order within each exposure.
        The executor returns samples in input order, keeping integration exact.
        Each active 2x UHD sample needs over 500 MiB just for RGB and depth.
        """
        from copy import copy

        from reed_exposure import DELIVERY, integrate

        times = DELIVERY.times(frame, level)

        def render(t):
            local = copy(self.take)
            # Divide the four-band budget across simultaneous shutters.
            local.sand_bands = max(1, getattr(self.take, "sand_bands", 1) // len(times))
            local.organ_cache = None
            return local.frame(t)

        return integrate(self.exposures.map(render, times), len(times))

    def meadow(self, v, count, sites, rocks):
        if "clock" not in self.flags:
            return self.n.meadow(v, count, sites, rocks)
        times = np.ascontiguousarray(self.clock([[self.take.view.age]]), dtype="f")
        self.n.timed_meadow(v, count, sites, rocks, times.ctypes.data)

    def rows(self, h, fn):
        jobs = [self.pool.submit(fn, j, min(j + 96, h)) for j in range(0, h, 96)]
        for job in jobs:
            job.result()

    def shadows(self, v, out, depth):
        if "gpu" in self.flags:
            k = self.kernel
            self.n.shadow_pose(ct.byref(v), k.pose.ctypes.data)
            k.pose[6:] = depth.ravel()
            out[:] = k.launch(k.pose).reshape(out.shape)
            return
        self.rows(
            v.h, lambda a, b: self.n.shadow_rows(ct.byref(v), out.ctypes.data, a, b)
        )

    def depth(self, depth):
        h, w = depth.shape
        out = np.empty((h // 2, w // 2), "f")
        self.rows(
            h // 2,
            lambda a, b: self.n.depth2(
                depth.ctypes.data, out.ctypes.data, w // 2, a, b
            ),
        )
        return out

    def tone(self, rgb, noise):
        out = np.empty(rgb.shape, "u1")

        def block(a, b):
            from reed_lens import tone_map

            out[a:b] = tone_map(rgb[a:b], noise[a:b])

        self.rows(len(out), block)
        return out

    def focus(self, frame, out, blur):
        result = np.empty_like(frame)

        def block(a, b):
            f = blur[a:b, :, None]
            result[a:b] = np.uint8(frame[a:b] * (1 - f) + out[a:b] * f)

        self.rows(len(out), block)
        return result


@contextmanager
def acceleration(take, flags, *, workers=None):
    if not flags:
        yield
        return
    if "clock" in flags and "grass" not in flags:
        raise ValueError("clock requires grass")
    if "gpu" in flags and not {"clock", "shadow"}.intersection(flags):
        raise ValueError("gpu requires clock or shadow")
    with ThreadPoolExecutor(max_workers=8) as pool, ExitStack() as stack:
        previous = getattr(take, "growth", None)
        take.growth = Growth(take, pool, flags, stack, workers)
        previous_bands = getattr(take, "sand_bands", 1)
        # A single near-bank frame spent ~0.62s on grit. Four independent
        # row bands preserved RGB and cut total time from 1.46s to 1.02s.
        # Only enable on the Apple delivery path with libdispatch available.
        if sys.platform == "darwin" and "parallel" in flags:
            take.sand_bands = 4
        try:
            if "parallel" in flags and getattr(take, "approach", None) is not None:
                from copy import copy

                stack.callback(setattr, take, "approach", take.approach)
                take.approach = copy(take.approach)
                take.approach.prepare()
                take.approach.patch.post = take.growth
            yield
        finally:
            take.sand_bands = previous_bands
            take.growth = previous


class ShadowKernel:
    """Evaluate the production depth march on device, one ray per pixel.

    Retain the depth staging allocation and device pipeline. The transfer of
    resolved depth and mask is part of the shadow measurement. A different
    rounding decision at a pixel boundary can redirect a ray, so qualification
    requires the integrated image as well as the mask.
    """

    def __init__(self, take, stack, backend):
        from waxworks.rendering.temporal_device import _cuda, _metal

        self.count = int(np.prod(take.size))
        self.pose = np.empty(self.count + 6, "f")
        engine = {"metal": _metal, "cuda": _cuda}[backend.temporal_engine]
        self.launch = stack.enter_context(
            engine(self, np.array([1.37], "f"), self.pose.nbytes, 4 * self.count)
        )

    def source(self, scalar):
        return """
        int W=int(p[0]), H=int(p[1]), col=int(i)%W, row=int(i)/W;
        float f=p[2],sx=p[3],sy=p[4],sz=p[5],z=p[i+6],shade=0.f;
        if(z<=1.e7f){
          for(float d=2.f;d<85.f;d*=a[0]){
            float w=1.f+sz*d/f;
            int x=int(col+.5f+(sx-sz*(col-W*.5f)/f)*d/w);
            int y=int(row+.5f+(sy-sz*(row-H*.5f)/f)*d/w);
            if(x<0||x>=W||y<0||y>=H)break;
            float delta=(z*w-p[6+y*W+x])/z;
            float u=fmin(1.f,fmax(0.f,(delta-.002f)*130.f));
            float v=fmin(1.f,fmax(0.f,(.34f-delta)*6.f));
            shade=fmax(shade,u*u*(3.f-2.f*u)*(v*v*(3.f-2.f*v))*(1.f-d/96.f));
          }
        }
        out[i]=shade;
        """
