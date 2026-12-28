"""Deterministic foraging routes through the open poppies of the visit board."""

from dataclasses import dataclass
from math import atan2, cos, pi, sin

import numpy as np
from bee_route import pollen_work
from poppy_stand import flowering_age

from waxworks.environment.bumblebee import BeePose, pitch
from waxworks.environment.california_poppy import Poppy
from waxworks.environment.flower_load import yaw
from waxworks.environment.pimpernel import ramp

DAY = 141.87


@dataclass(frozen=True)
class Stop:
    site: int
    tip: np.ndarray
    heading: float
    feet: np.ndarray
    arrival: float
    departure: float


@dataclass(frozen=True)
class Forager:
    stops: tuple[Stop, ...]
    beat: float

    def sample(self, t):
        """Hold each feeding perch, turn on climb, cross above the canopy, then brake."""
        a = self.stops[0]
        center = a.tip.copy()
        heading = a.heading
        airborne = 0.
        for b in self.stops[1:]:
            if t <= a.departure:
                break
            if t < b.arrival:
                u = (t - a.departure) / (b.arrival - a.departure)
                travel = ramp(u, .12, .85)
                center += travel * (b.tip - a.tip)
                height = max(a.tip[2], b.tip[2], 210) + 32
                center[2] += (height - center[2]) * ramp(u, 0, .33) * (1 - ramp(u, .67, 1))
                turn = (b.heading - a.heading + pi) % (2 * pi) - pi
                heading += turn * ramp(u, .04, .29)
                airborne = ramp(u, 0, .15) * (1 - ramp(u, .88, 1))
                if u >= .5:
                    a = b
                break
            a = b
            center = a.tip.copy()
            heading = a.heading
        # Unfold wings before lifting, then fold after the legs carry the load.
        beat = max(airborne, ramp(t, a.departure - .19, a.departure),
                   1 - ramp(t, a.arrival, a.arrival + .18))
        work = (1 - airborne) * (.5 + .5 * sin(4*t + self.beat))
        attitude = pitch(.68 + .04 * work - .73 * airborne)
        center += np.array([-5 + 5 * airborne, 0, 11.4 - .5 * work]) @ yaw(heading)
        rotation = attitude @ yaw(heading)
        origin = center - 5.5 * rotation[2]
        feet = (a.feet - origin) @ rotation.T + [-.12, 0, .086]
        tuck = np.array([(x, sign * 2.5, 1) for sign in (-1, 1) for x in (3.4, .4, -3.)])
        feet = (1 - airborne) * feet + airborne * tuck
        pose = BeePose(spread=.14 + .83 * beat, stroke=.54 * beat * sin(2*pi*t*self.beat),
                       gather=1, curl=-.26, nod=.13, feet=tuple(map(tuple, feet*.001)))
        return pollen_work(t + self.beat, pose, rotation, origin, 1 - beat)


def routes(layout, clearings, count=24, seed=90):
    """Reserve real open heads. Nearby choices favour onward travel over backtracking."""
    roots, vectors = layout
    tips = roots + vectors
    plants = [Poppy.sample(i) for i in range(20)]
    open_head = np.array([.55 <= flowering_age(p, DAY) <= 4.2 for p in plants])
    free = open_head[np.arange(len(tips)) % 20]
    free &= (tips[:, 0] > 300) & (tips[:, 0] < 1900) & (tips[:, 1] > 170) & (tips[:, 1] < 1800)
    for point in clearings:
        free &= np.linalg.norm(tips[:, :2] - point[:2], axis=1) > 135
    rng = np.random.default_rng(seed)
    # Reserve sites only after a route spans the entire visit sequence.
    workers = []
    for i in range(min(count, int(free.sum()) // 5)):
        start = rng.uniform([510, 210, 0], [1450, 1320, 0])
        stops = []
        heading = rng.uniform(-pi, pi)
        arrive = rng.uniform(14, 21)
        available = free.copy()
        while arrive < 78:
            delta = tips[:, :2] - start[:2]
            distance = np.linalg.norm(delta, axis=1)
            options = np.flatnonzero(free & available & (distance > 65) & (distance < 570))
            if not len(options):
                break
            score = distance[options] - .32 * (delta[options] @ [cos(heading), sin(heading)])
            site = int(options[np.argmin(score * rng.uniform(.85, 1.15, len(options)))])
            if stops:
                heading = atan2(delta[site, 1], delta[site, 0])
                arrive += .85 + distance[site] / rng.uniform(145, 220)
            tip = tips[site]
            plant = plants[site % 20]
            feet = tip + plant.landing_sites(heading) @ yaw(heading)
            leave = arrive + rng.uniform(3.1, 6.3)
            stops.append(Stop(site, tip, heading, feet, arrive, leave))
            available[site] = False
            start, arrive = tip, leave
        if stops and stops[-1].departure >= 70:
            free[[s.site for s in stops]] = False
            workers.append(Forager(tuple(stops), rng.uniform(158, 183)))
    return tuple(workers)
