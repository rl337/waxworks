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
    Mineral rock=mineral(0), stained=mineral(1), quartz=mineral(2);
    float path=optical_path(.65f,.3f,rock.depth_ratio);
    assert(rock.depth_ratio==quartz.depth_ratio && rock.value==quartz.value);
    assert(mineral_scatter(-1,path,rock.clarity,1)==0);
    assert(mineral_scatter(-1,path,stained.clarity,1)>0);
    assert(mineral_scatter(-1,path,quartz.clarity,1)>
           mineral_scatter(-1,path,stained.clarity,1));
    assert(mineral_scatter(-1,path,quartz.clarity,1)>
           mineral_scatter(-1,2*path,quartz.clarity,1));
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
    v.eye.x=0;
    v.pool=0;
    v.pupil=.1f;
    v.focus=2;
    sand_detail(&v, 1);
    for (int i=0; i<64; ++i) assert(rgb[i].x==.408f);
    v.focus=4;
    sand_detail(&v, 1);
    for (int i=0; i<64; ++i) assert(fabsf(rgb[i].x-prior[i].x)<1e-5f);
    // Outer shoulder stays registered during a one-pixel camera move.
    v.f=8192;
    v.eye.x=12;
    for (int pass=0; pass<3; pass++) {
        for(int i=0;i<64;i++)rgb[i]=(Vec){.408f,.274f,.169f};
        v.eye.x=12+pass*4/v.f;
        v.focus=pass==2 ? 2 : 4;
        sand_detail(&v,1);
        float lo=1,hi=0;
        for(int i=0;i<64;i++){
            if(!pass)prior[i]=rgb[i];
            if(pass==1 && i<63)assert(fabsf(rgb[i].x-prior[i+1].x)<1e-5f);
            if(pass==2)assert(rgb[i].x==.408f);
            assert(z[i]==4);
            lo=fminf(lo,rgb[i].x);
            hi=fmaxf(hi,rgb[i].x);
        }
        if(pass<2)assert(hi-lo>.05f);
    }
    v.eye.x=0;
    v.focus=4;
    // A change in terrain tessellation must not move the mineral pattern.
    Ground patch[17*17];
    v.eye.x=12;
    for(int count=2;count<=17;count+=15) {
        for(int j=0;j<count;j++)for(int i=0;i<count;i++)
            patch[j*count+i]=(Ground){.p={11+2.f*i/(count-1),-1+2.f*j/(count-1),0},
                .rgb={.408f,.274f,.169f},.n={0,0,1}};
        for(int i=0;i<64;i++)z[i]=1e8f;
        terrain(&v,count,count,patch);
        for(int i=0;i<64;i++){
            assert(fabsf(z[i]-4)<1e-5f);
            if(count==2)prior[i]=rgb[i];
            else assert(fabsf(prior[i].x-rgb[i].x)<1e-4f);
        }
    }
    v.eye.x=0;
    // A stone beyond the short contact search casts onto bare pigment,
    // not onto the foreground. Reversing the light reverses its shadow.
    float bed[321],surface[321],caster[321]={0},shade[321]={0};
    for(int i=0;i<321;i++)bed[i]=surface[i]=12;
    for(int i=150;i<=170;i++)surface[i]=caster[i]=11.7f;
    View light={.w=321,.h=1,.f=12000,.depth=surface,.front={0,0,-1},
                .right={1,0,0},.up={0,1,0},.sun={.96f,0,.28f}};
    surface[31]=11;
    rock_shadows(&light,shade,caster,bed);
    assert(shade[30]>.95f && shade[31]==0 && shade[290]==0 && shade[160]==0);
    light.sun.x=-.96f;
    rock_shadows(&light,shade,caster,bed);
    assert(shade[290]>.95f);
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
    View bed={.sun={.8f,0,.6f}};
    Vec left={-16,0,0},right={16,0,0};
    assert(landmark_visibility(&bed,left)==1);
    bed.rock_center=(Vec){0,0,2};
    bed.rock_radius=(Vec){15,10,6};
    assert(landmark_visibility(&bed,left)<.65f);
    assert(landmark_visibility(&bed,right)>.95f);
    bed.sun.x=-.8f;
    assert(landmark_visibility(&bed,right)<.65f);
    assert(landmark_visibility(&bed,left)>.95f);
    bed.sun.z=-.2f;
    assert(landmark_visibility(&bed,right)==1);
    Vertex a={{-.6f,0,.8f},{-.6f,0,.8f}}, b={{.6f,0,.8f},{.6f,0,.8f}};
    Vertex m=worn_mid(a,b,1), reversed=worn_mid(b,a,1);
    Vertex flat=worn_mid(a,b,0), half=worn_mid(a,b,.5f);
    assert(flat.p.z==.8f && flat.c.z==.8f);
    assert(fabsf(half.p.z-(flat.p.z+m.p.z)*.5f)<1e-6f);
    assert(m.p.z>.93f && m.p.z==reversed.p.z);
    assert(m.c.z==1 && m.c.x==0);
    Vec n={0,0,1};
    assert(cavities((Vec){.36f+.28f*jitter(1),.36f+.28f*jitter(2),
                          .36f+.28f*jitter(3)},1,&n)<.5f);
    View v={.w=1,.h=1,.eye={0,0,4},.front={0,0,-1},.sun={0,0,1},.f=128,.wet=1};
    Stone s={.center={0,0,0},.rgb={.04f,.03f,.02f},.scale=9};
    Vec c=stone_light(&v,&s,n,0,0,3);
    assert(c.x>.04f && c.x<.056f);
    // Larger wet rock reflects the sky. Turning the key or drying it
    // removes the highlight without painting it into the mineral.
    s.scale=.6f;
    Vec wet=stone_light(&v,&s,n,0,0,3);
    v.sun=(Vec){1,0,0};
    Vec side=stone_light(&v,&s,n,0,0,3);
    v.sun=(Vec){0,0,1};
    v.wet=0;
    Vec dry=stone_light(&v,&s,n,0,0,3);
    assert(wet.z>dry.z+.14f && wet.z>side.z+.14f);
    assert(dry.x<c.x && wet.x>c.x+.11f);
    s.scale=9;
    v.wet=1;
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


def test_terrain_haze_respects_daylight_and_distance(tmp_path):
    compiler = shutil.which("clang") or shutil.which("cc")
    if not compiler:
        pytest.skip("Native terrain requires a C compiler")
    probe = tmp_path / "haze.c"
    probe.write_text("""
#include "bench_camera.c"
#include <assert.h>
int main(void) {
    Vec field = {.08f, .20f, .04f}, weights = {.2126f,.7152f,.0722f};
    Vec near = terrain_air(field, 4500, 1);
    assert(near.x == field.x && near.y == field.y && near.z == field.z);
    Vec mid = terrain_air(field, 165000, 1);
    Vec far = terrain_air(field, 4000000, 1);
    assert(field.z < mid.z && mid.z < far.z && far.z < .52f);
    Vec dark = terrain_air((Vec){0}, 4000000, 0);
    assert(dot(dark, weights) == 0);
    Vec night = terrain_air(field, 4000000, 0);
    assert(night.z > field.z && night.z < far.z);
    assert(fabsf(dot(night,weights)/dot(field,weights)-1) < .01f);
}
""")
    exe = tmp_path / "haze"
    scripts = Path(__file__).resolve().parents[1] / "scripts"
    subprocess.run(
        [compiler, "-O2", "-I", str(scripts), str(probe), "-lm", "-pthread", "-o", str(exe)],
        check=True,
    )
    subprocess.run([str(exe)], check=True)
