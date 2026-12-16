"""Check the macro blade contact response in the actual native preview."""

import shutil
import subprocess
from pathlib import Path

import pytest


def test_blade_deflection_across_grid_boundary(tmp_path):
    compiler = shutil.which("clang") or shutil.which("cc")
    if not compiler:
        pytest.skip("A C compiler is needed for the native preview")
    probe = tmp_path / "contact.c"
    probe.write_text(
        """
#include "bench_camera.c"
#include <assert.h>
int main(void) {
    Canopy *c = calloc(1, sizeof(*c));
    Vec stem[] = {{-.05f,-1,2}, {-.05f,1,2}};
    float radii[] = {.25f,.25f};
    Vec tip = {.08f,0,2}, prior = {.4f,0,2};
    assert(deflect(c,tip,.15f,prior,1).x == 0);
    remember(c,stem,radii,1);
    Vec moved = deflect(c,tip,.15f,prior,1);
    assert(moved.x > .3f && moved.y == 0 && moved.z == 0);
    // A crossing step should return to the approach side.
    Vec crossed = {-.12f,0,2};
    assert(deflect(c,crossed,.15f,prior,1).x > .07f);
    // Screen overlap alone cannot cause contact.
    tip.z += 1;
    assert(deflect(c,tip,.15f,prior,1).x == 0);
    free(c->items);
    free(c);
}
"""
    )
    exe = tmp_path / "contact"
    scripts = Path(__file__).resolve().parents[1] / "scripts"
    subprocess.run(
        [compiler, "-O2", "-I", str(scripts), str(probe), "-lm", "-o", str(exe)],
        check=True,
    )
    subprocess.run([str(exe)], check=True)


def test_meadow_spans_preserve_depth_and_colour(tmp_path):
    """Exercise the production edge tolerance, both windings and clipped blades."""
    compiler = shutil.which("clang") or shutil.which("cc")
    if not compiler:
        pytest.skip("A C compiler is needed for the native preview")
    probe = tmp_path / "spans.c"
    probe.write_text(
        """
#include "bench_camera.c"
#include <assert.h>
#include <string.h>
enum { W=103, H=67, N=W*H };
static Vec colour[2][N];
static float depth[2][N];
static void check(Vertex a, Vertex b, Vertex c) {
    for (int mode=0; mode<2; ++mode) {
        memset(colour[mode], 0, sizeof(colour[mode]));
        for (int i=0; i<N; ++i) depth[mode][i] = i%7 ? 100 : 1;
        View view = {.w=W,.h=H,.rgb=colour[mode],.depth=depth[mode]};
        raster_surface(&view,a,b,c,NULL,mode);
    }
    assert(!memcmp(colour[0],colour[1],sizeof(colour[0])));
    assert(!memcmp(depth[0],depth[1],sizeof(depth[0])));
}
int main(void) {
    Vertex a={{-35.5f,-20.5f,2},{1,0,0}};
    Vertex b={{140.5f,88.5f,4},{0,1,0}};
    Vertex c={{0,0,6},{0,0,1}};
    for(int i=0;i<500;i++) {
        c.p.x = (i%151)-20.5f;
        c.p.y = (i%83)-9.5f;
        check(a,b,c);
        check(c,b,a);
        check(b,a,c);
    }
    // Thin, nearly horizontal and degenerate cases.
    a.p=(Vec){0.5f,0.5f,3};
    b.p=(Vec){99.5f,2.5f,3};
    c.p=(Vec){50.f,1.5f,3};
    check(a,b,c);
    c.p.y+=0.0001f;
    check(a,b,c);
    b.p.y=0.5f;
    check(a,b,c);
}
"""
    )
    exe = tmp_path / "spans"
    scripts = Path(__file__).resolve().parents[1] / "scripts"
    subprocess.run(
        [
            compiler,
            "-O3",
            "-ffast-math",
            "-I",
            str(scripts),
            str(probe),
            "-lm",
            "-o",
            str(exe),
        ],
        check=True,
    )
    subprocess.run([str(exe)], check=True)
