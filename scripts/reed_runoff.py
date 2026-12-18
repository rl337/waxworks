"""A shallow sheet on a fixed grid. Depth and fines are per unit cell area."""

from functools import lru_cache

import numpy as np


class SplashGrain:
    """Fork shoulder impact at 27 s. Cell indices are (row, column)."""

    depth = np.pi / 6 * 0.02**3 / 0.25**2

    def __init__(self, source, landing):
        self.source = source
        self.path = [landing]

    def position(self, axis, seconds):
        """World x, y and clearance above the bed in mm, on the study clock."""
        start = axis[list(self.source[::-1])]
        elapsed = max(0, seconds - 27)
        if elapsed <= 0.02:
            u = elapsed / 0.02
            xy = start + u * (axis[list(self.path[0][::-1])] - start)
            return (*xy, 4905 * elapsed * (0.02 - elapsed))
        step = min((elapsed - 0.02) * 24, len(self.path) - 1)
        i = int(step)
        a, b = self.path[i], self.path[min(i + 1, len(self.path) - 1)]
        return (
            *((1 - step + i) * axis[list(a[::-1])] + (step - i) * axis[list(b[::-1])]),
            0,
        )

    def follow(self, flows):
        # Follow the strongest face able to carry this volume. A stalled
        # grain settles permanently. Never cross two faces in one step.
        j, i = self.path[-1]
        choices = []
        for axis, flow in enumerate(flows):
            for sign in (-1, 1):
                dest = [j, i]
                dest[axis] += sign
                edge = (j, i) if sign > 0 else tuple(dest)
                if 0 <= edge[axis] < flow.shape[axis]:
                    choices.append((sign * flow[edge], tuple(dest)))
        amount, cell = max(choices, default=(0, None))
        if amount < self.depth:
            return False
        self.path.append(cell)
        return True


def spill(bed, water, fines, steps=8, *, grain=None):
    """Route a rain pulse to adjacent cells, retaining fines when flow stops.

    The outer boundary is closed. Four faces share a cell's available depth.
    A raised neighbour admits only water above its surface. Fluxes use the
    same pre-step state, so an isolated pool cannot drain through a divide.
    """
    water = np.array(water, dtype=float, copy=True)
    fines = np.array(fines, dtype=float, copy=True)
    if bed.shape != water.shape or water.shape != fines.shape or water.ndim != 2:
        raise ValueError("Expected matching two-dimensional grids")
    if np.any(water < 0) or np.any(fines < 0):
        raise ValueError("Depth and sediment must be nonnegative")
    moving = grain is not None
    for _ in range(steps):
        flows = []
        level = bed + water
        available = 0.24 * water
        suspended = np.minimum(fines, water * 0.08)
        concentration = suspended / np.maximum(water, 1e-12)
        for a, b in ((np.s_[:-1, :], np.s_[1:, :]), (np.s_[:, :-1], np.s_[:, 1:])):
            delta = (level[a] - level[b]) * 0.20
            amount = np.clip(delta, -available[b], available[a])
            load = amount * np.where(amount >= 0, concentration[a], concentration[b])
            if moving:
                flows.append(load)
            water[a] -= amount
            water[b] += amount
            fines[a] -= load
            fines[b] += load
        if moving:
            moving = grain.follow(flows)
    return water, fines


def shoulder_wash(land, pulse=0.32):
    """Reconstruct one pre-germination wash on a uniform 0.25 mm grid."""
    axis = np.arange(-48, 48.125, 0.25)
    x, y = np.meshgrid(axis / 1000, axis / 1000)
    elevation = land.height(x, y) * 1000
    _, clay = land.fracture(x, y)
    loose = 0.008 + 0.025 * clay
    # Approximate the exposed stone dome using the landmark footprint.
    # Runoff can cross the rim but the rock itself cannot supply sediment.
    sx, sy, rx, ry = land.stone
    footprint = ((x - sx) / rx) ** 2 + ((y - sy) / ry) ** 2
    crest = float(land.height(sx, sy)) * 1000 + 2
    stone = crest + 6 * np.sqrt(np.maximum(0, 1 - footprint))
    exposed = (footprint < 1) & (stone > elevation)
    elevation[exposed] = stone[exposed]
    loose[exposed] = 0
    # Scenario depths in mm. Retain the net change after water drains.
    stock = loose.copy()
    grain = None
    source = (axis.searchsorted(9), axis.searchsorted(7.5))
    landing = (source[0], axis.searchsorted(8.75))
    if (
        np.broadcast_to(pulse, x.shape)[source] > 0
        and stock[source] >= SplashGrain.depth
        and not exposed[landing]
    ):
        grain = SplashGrain(source, landing)
        stock[source] -= grain.depth
    water, retained = spill(elevation, np.full_like(x, pulse), stock, 24, grain=grain)
    if grain is not None:
        retained[grain.path[-1]] += grain.depth
    net = retained - loose
    for layer in (axis, water, net):
        layer.setflags(write=False)
    return (axis, water, net), grain


@lru_cache(maxsize=2)
def fork_history(land):
    """Fixed-pulse control for isolated soil studies. Film views use storm_fork."""
    return shoulder_wash(land)[0]


RAIN_UNIT_MM = 0.07
MAX_RETAINED_MM = 1.1 * RAIN_UNIT_MM


def pore_storage(rain, basin, capacity=0.16):
    """Initial uptake in normalised units before mobile water carries silt."""
    if capacity < 0 or not np.isfinite(capacity):
        raise ValueError("Invalid pore capacity")
    return np.minimum(rain * 0.35, capacity * (0.4 + 0.6 * basin))


def recede(free, stored, basin, seconds):
    """Free water, retained moisture and loss, in the input depth units.

    The final shower trails off during the accelerated 33–38 s interval.
    A depression holds a film longer than the exposed ground. Give the
    upper soil first claim on draining water, capped at field capacity.
    """
    basin = np.clip(basin, 0, 1)
    progress = np.clip((seconds - 33) / (3.1 + 1.7 * basin), 0, 1)
    removed = free * (progress**2 * (3 - 2 * progress))
    uptake = np.minimum(removed, np.maximum(0, 0.75 + 0.35 * basin - stored))
    return free - removed, stored + uptake, removed - uptake


@lru_cache(maxsize=2)
def patch_rain(opening):
    """Replay the opening for standalone growth and return frame requests."""
    import ctypes as ct
    import subprocess
    from dataclasses import asdict
    from pathlib import Path
    from tempfile import TemporaryDirectory

    values = asdict(opening.initial)
    seed = values.pop("seed")
    block = (ct.c_float * len(values))(*values.values())
    distance = list(values).index("distance_km")
    lut = np.random.default_rng(seed).uniform(-1, 1, 128**3).astype("f")
    total = np.zeros((3, 3), "f")
    with TemporaryDirectory() as tmp:
        lib = str(Path(tmp) / "rain.so")
        subprocess.run(
            [
                "clang",
                "-O3",
                "-ffast-math",
                "-shared",
                "-fPIC",
                str(Path(__file__).with_name("storm_volume.c")),
                "-o",
                lib,
                "-lm",
            ],
            check=True,
        )
        native = ct.CDLL(lib)
        native.field_size.restype = ct.c_size_t
        native.rain_patch.argtypes = [ct.c_void_p] * 4 + [ct.c_float] * 2
        native.rain_patch.restype = None
        grid = np.empty(native.field_size(), "f")
        # Horizontal range to the seed at the end of the tilt, in km.
        y0 = 0.00325 * np.cos(np.deg2rad(28))
        for frame in range(24 * opening.duration):
            seconds = frame / 24
            block[distance] = opening.sample(seconds).distance_km
            native.rain_patch(
                lut.ctypes.data,
                block,
                grid.ctypes.data,
                total.ctypes.data,
                y0,
                seconds * opening.rate,
            )
    total.setflags(write=False)
    return total


@lru_cache(maxsize=2)
def storm_fork(land, opening):
    """Route the off-screen catchment before the lens reaches the seed.

    Convert normalised storm units to an estimated mobile layer in mm.
    Return retained water and net sediment in mm on the local quarter-mm grid.
    """
    grid, _, moisture, change = fork_state(land, opening, opening.duration)
    return grid, moisture, change


def fork_state(land, opening, seconds):
    """Fixed final rainfall replay, in mm. Only the recession clock varies."""
    taps = patch_rain(opening)
    axis = np.linspace(-1, 1, 385)
    knots = [-1, 0, 1]
    rows = np.array([np.interp(axis, knots, row) for row in taps])
    rain = np.array([np.interp(axis, knots, col) for col in rows.T]).T
    # Resolve local relief before drainage. Only the mobile fraction moves
    # fines. The pore fraction stays in its original cell.
    x, y = np.meshgrid(axis * 0.048, axis * 0.048)
    basin = land.basin(x, y, land.habitat(x, y)[0])
    stored = pore_storage(rain, basin)
    (grid, routed, change), _ = shoulder_wash(land, (rain - stored) * RAIN_UNIT_MM)
    free, moisture, _ = recede(routed / RAIN_UNIT_MM, stored, basin, seconds)
    retained = moisture * RAIN_UNIT_MM
    retained.setflags(write=False)
    return grid, free * RAIN_UNIT_MM, retained, change


@lru_cache(maxsize=2)
def swelling(land, opening=None):
    """Post-wash change of bank height in mm on the routing grid.

    Hold this correction for the growth board. The return board retains
    a fraction after drying. Never feed displaced heights back into spill.
    """
    axis, water, _ = (
        fork_history(land) if opening is None else storm_fork(land, opening)
    )
    x, y = np.meshgrid(axis, axis)
    lift = bank_lift(land, x, y, water, opening)
    lift.setflags(write=False)
    return lift


def bank_lift(land, x, y, water, opening):
    """Sample moisture on the flow grid and bank curvature at the mesh pitch."""
    depth, _ = land.fracture(x / 1000, y / 1000)
    damp, _ = land.fracture(x / 1000, y / 1000, moisture=1)
    saturation = np.clip(water / (1.4 if opening is None else MAX_RETAINED_MM), 0, 1)
    r = np.hypot(x, y)
    shelf = np.clip((r - 5) / 4, 0, 1) * np.clip((46 - r) / 12, 0, 1)
    return 1000 * (depth - damp) * saturation * shelf


def return_channel(land, x, y, opening=None):
    """Post-storm relief in local millimetres with an undisturbed seed shelf."""
    depth, _ = land.fracture(x / 1000, y / 1000)
    axis, retained, change = (
        fork_history(land) if opening is None else storm_fork(land, opening)
    )

    # Sample the deposit in the same world coordinates on both boards.
    def bracket(pos):
        u = np.interp(pos, axis, np.arange(len(axis)))
        k = np.minimum(u.astype(int), len(axis) - 2)
        return k, u - k

    i, u = bracket(x)
    j, v = bracket(y)

    def sample(layer):
        a = (1 - u) * layer[j, i] + u * layer[j, i + 1]
        b = (1 - u) * layer[j + 1, i] + u * layer[j + 1, i + 1]
        return (1 - v) * a + v * b

    deposit = sample(change)
    deposit *= np.clip((48 - np.maximum(abs(x), abs(y))) / 10, 0, 1)
    r = np.hypot(x, y)
    weight = np.clip((r - 5) / 4, 0, 1) * np.clip((46 - r) / 12, 0, 1)
    lift = bank_lift(land, x, y, sample(retained), opening)
    return weight * (depth * 580 - deposit) - 0.25 * lift, deposit
