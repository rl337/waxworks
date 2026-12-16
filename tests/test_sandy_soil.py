"""Exercise the germination material through the native terrain renderer."""

import shutil
import subprocess
from pathlib import Path

import pytest


def test_sand_tracks_soil_and_preserves_dry_pigment(tmp_path):
    compiler = shutil.which("clang") or shutil.which("cc")
    if not compiler:
        pytest.skip("A C compiler is needed for the native preview")
    probe = tmp_path / "sand.c"
    probe.write_text(
        """
#include "bench_camera.c"
#include <assert.h>

int main(void) {
    Vec rgb[64], prior[64];
    float z[64];
    View v = {.w=64, .h=1, .eye={0,0,4}, .front={0,0,-1},
              .right={1,0,0}, .up={0,1,0}, .sun={0,0,1},
              .f=2048, .rgb=rgb, .depth=z, .day=1};
    for (int pass=0; pass<3; ++pass) {
        for (int i=0; i<64; ++i) {
            rgb[i]=(Vec){.408f,.274f,.169f};
            z[i]=4;
        }
        v.eye.x=pass*4/v.f;
        v.pool=pass==2;
        sand_detail(&v, 1);
        float lo=1, hi=0;
        for (int i=0; i<64; ++i) {
            assert(z[i]==4);
            assert(fabsf(rgb[i].x*.169f-rgb[i].z*.408f)<1e-6f);
            if (!pass) prior[i]=rgb[i];
            if (pass==1 && i<63) assert(fabsf(rgb[i].x-prior[i+1].x)<1e-5f);
            if (pass==2) assert(rgb[i].x==.408f);
            lo=fminf(lo,rgb[i].x);
            hi=fmaxf(hi,rgb[i].x);
        }
        if (pass<2) assert(hi-lo>.1f);
    }
    // The cut shows lower contrast packed earth in both directions,
    // irrespective of the compass direction of its outward normal.
    Vec up={0,0,1}, dark={0};
    for (int axis=0; axis<2; ++axis) {
        Vec wall=axis ? (Vec){1,0,0} : (Vec){0,1,0};
        float lo=1, hi=-1;
        for (int i=-64; i<64; ++i) {
            float h=i*.0028f;
            Vec p=axis ? (Vec){0,.17f,h} : (Vec){.17f,0,h};
            assert(fabsf(bank_grit((Vec){.17f,h,0},up,dark)-(mineral_tile(.17f,h,0,0)-1))<1e-5f);
            float cut=bank_grit(p,wall,dark);
            assert(fabsf(cut-packed_earth(.17f,h))<1e-5f);
            assert(fabsf(cut-bank_grit(p,mul(wall,-1),dark))<1e-5f);
            lo=fminf(lo,cut);
            hi=fmaxf(hi,cut);
        }
        assert(hi-lo>.04f && hi-lo<.35f);
    }
    // A steep face suppresses grid stripes but preserves depth shading.
    Vec wall={1,0,0}, base={.29f,.18f,.12f}, lip={0,0,.32f};
    Vec deep=cut_colour(&v,base,(Vec){0,0,-.9f},wall,1);
    Vec bright=cut_colour(&v,base,lip,wall,1);
    Vec dim=cut_colour(&v,mul(base,.5f),lip,wall,1);
    assert(bright.x>deep.x && bright.x>bright.y && bright.y>bright.z);
    assert(bright.x-dim.x<.02f && bright.x>dim.x);
    assert(cut_colour(&v,base,lip,up,1).x==base.x);
    assert(cut_colour(&v,base,lip,wall,0).x==base.x);
    // Do not carry the far depth across the edge of the crack.
    float edge[]={4,4,12};
    assert(sand_slope(edge+1,1,1,3)==0);
}
"""
    )
    exe = tmp_path / "sand"
    scripts = Path(__file__).resolve().parents[1] / "scripts"
    subprocess.run(
        [
            compiler,
            "-O2",
            "-I",
            str(scripts),
            str(probe),
            "-lm",
            "-pthread",
            "-o",
            str(exe),
        ],
        check=True,
    )
    subprocess.run([str(exe)], check=True)


def test_worn_pebble_curvature_pits_and_satin(tmp_path):
    compiler = shutil.which("clang") or shutil.which("cc")
    if not compiler:
        pytest.skip("A C compiler is needed for the native preview")
    probe = tmp_path / "worn.c"
    probe.write_text(
        """
#include "bench_camera.c"
#include <assert.h>
int main(void) {
    Vertex a={{-.6f,0,.8f},{-.6f,0,.8f}}, b={{.6f,0,.8f},{.6f,0,.8f}};
    Vertex m=worn_mid(a,b), reversed=worn_mid(b,a);
    assert(m.p.z>.93f && m.p.z==reversed.p.z);
    assert(m.c.z==1 && m.c.x==0);
    Vec n={0,0,1};
    assert(cavities((Vec){.36f+.28f*jitter(1),.36f+.28f*jitter(2),
                          .36f+.28f*jitter(3)},1,&n)<.5f);
    View v={.w=1,.h=1,.eye={0,0,4},.front={0,0,-1},.sun={0,0,1},.f=128,.wet=1};
    Stone s={.center={0,0,0},.rgb={.04f,.03f,.02f},.scale=9};
    Vec c=stone_light(&v,&s,n,0,0,3);
    assert(c.x>.04f && c.x<.056f);
    s.detail=1;
    Vec first=stone_light(&v,&s,n,0,0,3);
    v.eye.x=s.center.x=2;
    Vec moved=stone_light(&v,&s,n,0,0,3);
    assert(first.x==moved.x);
}
"""
    )
    exe = tmp_path / "worn"
    scripts = Path(__file__).resolve().parents[1] / "scripts"
    subprocess.run(
        [
            compiler,
            "-O2",
            "-I",
            str(scripts),
            str(probe),
            "-lm",
            "-pthread",
            "-o",
            str(exe),
        ],
        check=True,
    )
    subprocess.run([str(exe)], check=True)
