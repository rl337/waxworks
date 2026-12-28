"""Distant clusters shared by the growth and visit studies."""

from functools import lru_cache

import numpy as np

from waxworks.environment.california_poppy import GREEN, UP, Poppy, divided_leaf
from waxworks.environment.grassland import Grassland
from waxworks.environment.pimpernel import ramp
from waxworks.models.detail import DetailContext, DetailLevel, SceneRole


def stand(floor, land=Grassland()):
    rng = np.random.default_rng([448, land.seed])
    xy = rng.uniform([-900, 85], [2900, 3100], (5800, 2))
    chance = land.poppy_probability(*(xy.T / 1000))
    keep = (rng.random(len(xy)) < chance) & (
        np.linalg.norm(xy - [465, 53], axis=1) > 85
    )
    x, y = xy[keep].T
    base = np.c_[x, y, floor(x, y)]
    return base, rng.uniform([-26, -16, 90], [26, 22, 194], base.shape)


@lru_cache(maxsize=96)
def _flower(p,age,light,level):
    return tuple(p.flower(age,light,level))


def _groups(p, tips, view, role):
    if view is None:
        yield DetailLevel.DISTANT,tips
        return
    rel=tips-np.asarray(view.eye)
    z=rel@np.asarray(view.front)
    # Bound the whole fruit, including the falling hood and petals.
    margin=170
    visible=(z>-margin)&(np.abs(rel@np.asarray(view.right))<=z*(view.w/2/view.f)+margin)&(np.abs(rel@np.asarray(view.up))<=z*(view.h/2/view.f)+margin)
    groups={}
    for i in np.flatnonzero(visible):
        ctx=DetailContext.project(p.length,max(.001,z[i]),view.f,view.focus,view.pupil)
        groups.setdefault(p.detail_for(ctx,role),[]).append(i)
    for level,indices in groups.items():
        yield level,tips[indices]


def flowering_age(poppy, day):
    """The visit board and the rendered field must use the same branch."""
    start = poppy.bloom_day
    for delay in (7, 16):
        if poppy.bloom_day + delay <= 142:
            start = poppy.bloom_day + delay
    return day - start


def batches(layout, day, light, *, view=None,role=SceneRole.AUTO, foliage=True, heads=True):
    if day <= 5:
        return
    roots, vectors = layout
    for k in range(20):
        base = roots[k::20]
        p = Poppy.sample(k)
        age = flowering_age(p, day)
        size = ramp(day, 5 + k % 4, 65 + k)
        if size <= 0:
            continue
        def instances(organs, pos):
            tri = np.concatenate([o.triangles for o in organs])
            rgb = np.concatenate([o.colors for o in organs])
            return (tri + pos[:, None, None, :]).reshape(-1, 3, 3), np.tile(
                rgb, (len(pos), 1)
            )

        if foliage:
            parts = [
                next(divided_leaf(UP * 0.4, i * 2.4 + k, 44, GREEN, 1, size, False))
                for i in range(3)
            ]

            for i, part in enumerate(parts):
                leaves = list(p.foliage([part], day, i, UP * 0.4))
                if leaves:
                    yield instances(leaves, base)
        bolt = ramp(age, -55, -2)
        if not bolt:
            continue
        tips = base + vectors[k::20] * bolt
        if foliage:
            # Closed six-sided supports remain visible from every camera azimuth.
            theta = np.arange(6)*np.pi/3
            ring = np.c_[np.cos(theta),np.sin(theta),np.zeros(6)]*bolt
            lo=base[:,None,:]+ring
            hi=tips[:,None,:]+ring*.8
            right=np.roll(lo,-1,1)
            end=np.roll(hi,-1,1)
            yield np.stack([lo,right,hi,hi,right,end],axis=2).reshape(-1,3,3),p.stem_color(day)
        if heads:
            for level,positions in _groups(p,tips,view,role):
                organs=_flower(p,age,light,level)
                if organs:
                    for start in range(0,len(positions),16):
                        yield instances(organs,positions[start:start+16])
