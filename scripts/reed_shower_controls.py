"""Host controls for the separate morning shower and the actual opening view."""

import ctypes as ct
import subprocess
from dataclasses import asdict
from pathlib import Path

import cv2
import numpy as np
import storm_study as storm
from PIL import Image, ImageChops
from reed_film_review import bt
from storm_cuda import bow_table

OUT = bt.OUT / "review-3-35"


def compile_bow():
    source = Path(__file__).parent
    kernel = (
        (source / "storm_cuda.cu")
        .read_text()
        .split("#ifdef MORNING", 1)[1]
        .split("#endif", 1)[0]
    )
    code = (
        """
#include "storm_volume.c"
#define __device__
#define __global__
#define MORNING
typedef struct {int x,y;} Pair;
static Pair blockIdx,blockDim={1,1},threadIdx;
#include "storm_air.cuh"
"""
        + kernel
        + """
void inspect(const float *g,const float *lut,const Storm *cfg,uint8_t *out,const float *table,const uint8_t *mask,float t,int w,int h){
 for(blockIdx.y=0;blockIdx.y<h;blockIdx.y++)
 for(blockIdx.x=0;blockIdx.x<w;blockIdx.x++)
 rainbow(g,lut,cfg,out,table,mask,t,w,h);
}
"""
    )
    lib = OUT / "bow.so"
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
    fn.argtypes = [ct.c_void_p] * 6 + [ct.c_float, ct.c_int, ct.c_int]
    fn.restype = None
    return fn


class Morning:
    morning = True

    def __init__(self):
        self.kernel = compile_bow()
        self.table = bow_table()
        self.fields = list(asdict(storm.StormApproach().initial))
        self.fields.remove("seed")

    def capture(self, grid, lut, block, source, t, samples, coverage):
        w, h = 960, 540
        mask = cv2.resize(coverage, (w // 4, h // 4), interpolation=cv2.INTER_AREA)
        base = Image.new("RGB", (w, h), (72, 87, 104))
        for control in ("lit", "rain", "sun_strength"):
            cfg = type(block).from_buffer_copy(block)
            if control != "lit":
                cfg[self.fields.index(control)] = 0
            buf = np.zeros((h, w, 3), np.uint8)
            self.kernel(
                grid.ctypes.data,
                lut.ctypes.data,
                cfg,
                buf.ctypes.data,
                self.table.ctypes.data,
                mask.ctypes.data,
                t,
                w,
                h,
            )
            im = ImageChops.screen(base, Image.fromarray(buf))
            delta = np.asarray(ImageChops.difference(im, base))
            print(self.frame, control, delta.max(), np.count_nonzero(delta), flush=True)
            if control != "lit":
                assert not delta.any()
            else:
                self.peak = max(self.peak, int(delta.max()))
                im.save(OUT / f"bow-{self.frame}.png")


def review(render, rate):
    test = Morning()
    test.peak = 0
    for test.frame in (397, 565, 722, 840, 911):
        render(test.frame * rate / 24, samples=432, seek=True, capture=test.capture)
    assert test.peak > 0


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True, parents=True)
    a = storm.StormApproach()
    storm.run(
        True,
        True,
        a.initial,
        "bow-review",
        approach=a,
        cluster="opening",
        charged=True,
        schedule=review,
        uhd=True,
    )
