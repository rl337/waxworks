"""Compare the storm air kernel with water mist disabled at matched film times."""

import ctypes as ct
import subprocess
from dataclasses import asdict
from pathlib import Path

import cv2
import numpy as np
import storm_study as storm
from PIL import Image, ImageChops
from reed_film_review import bt

OUT = bt.OUT / "review-3-36"
FRAMES = (396, 397, 398, 564, 565, 566, 720, 721, 722, 723, 840, 864, 888, 911)


def local_kernel():
    """Compile the same pixel function with host thread coordinates."""
    source = Path(__file__).parent
    lib = OUT / "air.so"
    code = """
#include "storm_volume.c"
#define __device__
#define __global__
typedef struct {int x,y;} Pair;
static Pair blockIdx,blockDim={1,1},threadIdx;
#include "storm_air.cuh"
void inspect(const float *g,const float *lut,const Storm *cfg,uint8_t *out,const uint8_t *mask,float t,int w,int h){
 for(blockIdx.y=0;blockIdx.y<h;blockIdx.y++)
 for(blockIdx.x=0;blockIdx.x<w;blockIdx.x++)
 air(g,lut,cfg,out,mask,t,-1,w,h);
}
"""
    subprocess.run(
        [
            "clang",
            "-O3",
            "-fPIC",
            "-shared",
            "-I",
            str(source),
            "-x",
            "c",
            "-",
            "-o",
            str(lib),
        ],
        input=code,
        text=True,
        check=True,
    )
    fn = ct.CDLL(str(lib)).inspect
    fn.argtypes = [ct.c_void_p] * 5 + [ct.c_float, ct.c_int, ct.c_int]
    fn.restype = None
    return fn


def local(render, rate):
    kernel = local_kernel()
    fields = [k for k in asdict(storm.StormApproach().initial) if k != "seed"]

    def capture(grid, lut, block, source, t, samples, coverage):
        f = round(t * 24 / rate)
        w, h = 480, 270
        mask = cv2.resize(coverage, (w // 2, h // 2), interpolation=cv2.INTER_AREA)
        base = (
            Image.open(OUT.parent / "review-3-27" / f"sky{f}.png")
            .convert("RGB")
            .resize((960, 540))
        )
        images = []
        for label in ("on", "off"):
            cfg = type(block).from_buffer_copy(block)
            if label == "off":
                cfg[fields.index("mist_density")] = 0
            buf = np.zeros((h, w, 4), dtype="uint8")
            kernel(
                grid.ctypes.data,
                lut.ctypes.data,
                cfg,
                buf.ctypes.data,
                mask.ctypes.data,
                t,
                w,
                h,
            )
            scatter = Image.fromarray(buf[:, :, :3]).resize(base.size)
            tr = Image.fromarray(buf[:, :, 3]).resize(base.size).convert("RGB")
            im = ImageChops.add(ImageChops.multiply(base, tr), scatter)
            im.save(OUT / f"local-{f}-{label}.png")
            images.append(np.asarray(im))
        diff = cv2.absdiff(*images)
        print(
            f,
            round(diff.mean(), 3),
            diff.max(),
            int((diff.max(2) > 4).sum()),
            flush=True,
        )

    for f in FRAMES:
        render(f * rate / 24, samples=432, seek=True, capture=capture)


def spark(render, rate):
    """Compare complete UHD composites with the delivery shutter on the project host."""
    from reed_exposure import DELIVERY, integrate, load_plan
    from storm_cuda import StormCuda

    from waxworks.di import ProjectConfigs, TimelineRenderer, build_injector

    graph = build_injector().inject(ProjectConfigs).injector("reed-bed")
    host = graph.inject(TimelineRenderer).spark_host
    if not host:
        raise ValueError("A SparkStation host is required")
    device = StormCuda(graph, host, mist=True)
    device.uhd = True
    fields = [k for k in asdict(storm.StormApproach().initial) if k != "seed"]
    levels = load_plan()
    for f in FRAMES:
        times = [t * rate for t in DELIVERY.times(f, levels[f])]
        images = []
        for label in ("on", "off"):

            def capture(grid, lut, block, source, t, samples, coverage, state=label):
                cfg = type(block).from_buffer_copy(block)
                if state == "off":
                    cfg[fields.index("mist_density")] = 0
                device.capture(grid, lut, cfg, source, t, samples, coverage)

            def frames():
                for batch in device.session.groups(times, device.session_size):
                    for t in batch:
                        render(t, samples=432, seek=True, capture=capture)
                    device.submit()
                    for t in batch:
                        yield np.asarray(
                            render(t, samples=432, seek=True, device=device)
                        )

            im = integrate(frames(), len(times))
            assert im.shape == (2160, 3840, 3)
            images.append(im)
            assert cv2.imwrite(str(OUT / f"spark-{f}-{label}.png"), im[:, :, ::-1])
        delta = cv2.absdiff(*images)
        print(f, device.stats["device"], delta.mean(), delta.max(), flush=True)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--spark", action="store_true")
    args = parser.parse_args()
    OUT.mkdir(exist_ok=True, parents=True)
    a = storm.StormApproach()
    storm.run(
        True,
        True,
        a.initial,
        "mist-review",
        approach=a,
        cluster="opening",
        charged=True,
        schedule=spark if args.spark else local,
        uhd=True,
    )
