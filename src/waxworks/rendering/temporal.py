"""Fixed-topology temporal surfaces. NumPy and device bindings load on demand."""

from bisect import bisect_right
from contextlib import contextmanager
from dataclasses import dataclass
from math import isfinite


@dataclass(frozen=True)
class LocalClock:
    """Map an absolute timestamp to local age. Negative age means prebirth.

    >>> LocalClock(2, 3).age(1)
    -3.0
    >>> LocalClock(2, 3).ramp(3, 0, 6)
    0.5
    """

    origin: float = 0
    rate: float = 1

    def age(self, time):
        """Seek directly without accumulating frame-to-frame drift."""
        value = float((time - self.origin) * self.rate)
        if not isfinite(value):
            raise ValueError("Invalid local time")
        return value

    def ramp(self, time, start, end):
        """Smoothly interpolate from zero to one on the specified age interval."""
        if not isfinite(start) or not isfinite(end) or end <= start:
            raise ValueError("Invalid interval")
        u = min(1.0, max(0.0, (self.age(time) - start) / (end - start)))
        return u * u * (3 - 2 * u)


@dataclass(frozen=True)
class ParameterTrack:
    """Sample a scalar channel in local time with exact event boundaries.

    Keys are strictly increasing (age, value) pairs. Each outgoing segment
    may be linear, smooth or hold. Clamp outside the keyed range. Use hold
    to switch attachment states at the next key without blending the event.
    This interpolates parameters, never unrelated vertex arrays.

    >>> latch = ParameterTrack(((0, 1), (3, 0)), ("hold",))
    >>> [latch.sample(t) for t in (2.99, 3, 1)]
    [1, 0, 1]
    """

    keys: tuple[tuple[float, float], ...]
    modes: tuple[str, ...] = ()
    clock: LocalClock = LocalClock()

    def __post_init__(self):
        keys = tuple((t, v) for t, v in self.keys)
        modes = tuple(self.modes) or ("linear",) * (len(keys) - 1)
        if (
            not keys
            or any(not isfinite(t) or not isfinite(v) for t, v in keys)
            or any(b[0] <= a[0] for a, b in zip(keys, keys[1:]))
            or len(modes) != len(keys) - 1
            or any(m not in ("hold", "smooth", "linear") for m in modes)
        ):
            raise ValueError("Invalid parameter track")
        object.__setattr__(self, "keys", keys)
        object.__setattr__(self, "modes", modes)

    def sample(self, time):
        """Seek a global timestamp and return a scalar for the pose buffer."""
        t = self.clock.age(time)
        i = bisect_right(self.keys, t, key=lambda k: k[0]) - 1
        if i < 0:
            return self.keys[0][1]
        a, x = self.keys[i]
        if i == len(self.modes) or self.modes[i] == "hold":
            return x
        b, y = self.keys[i + 1]
        u = (t - a) / (b - a)
        if self.modes[i] == "smooth":
            u = u * u * (3 - 2 * u)
        return x * (1 - u) + y * u


class _Value:
    def __init__(self, lines, name):
        self.lines = lines
        self.name = name

    def _binary(self, other, op, reverse=False):
        if isinstance(other, _Value):
            if other.lines is not self.lines:
                raise ValueError("Cannot mix temporal surfaces")
            rhs = other.name
        else:
            value = float(other)
            if not isfinite(value):
                raise ValueError("Invalid literal")
            rhs = repr(value) + "{suffix}"
        a, b = (rhs, self.name) if reverse else (self.name, rhs)
        name = f"v{len(self.lines)}"
        if len(self.lines) >= 4096:
            raise ValueError("Temporal program too large")
        self.lines.append(f"{{scalar}} {name}={a}{op}({b});")
        return _Value(self.lines, name)

    def __add__(self, x):
        return self._binary(x, "+")

    __radd__ = __add__

    def __sub__(self, x):
        return self._binary(x, "-")

    def __rsub__(self, x):
        return self._binary(x, "-", True)

    def __mul__(self, x):
        return self._binary(x, "*")

    __rmul__ = __mul__

    def __bool__(self):
        raise TypeError("Use a pose channel for conditional values")


class TemporalTransform:
    """Compile arithmetic over static vertex columns and per-part pose columns.

    Supply a rectangular (parts, vertices, attributes) array, the number of
    parameters per part and a pure function of two sequences returning a tuple
    of channels. Use addition, subtraction and multiplication. Compute curves
    and branches once per part in Python. Changing topology needs another
    transform or the procedural route. Metal uses float32. CUDA and CPU
    use float64 and preserve expression order. No interpolation between
    poses is implicit.
    """

    def __init__(self, attributes, parameters, formula):
        import numpy as np

        data = np.array(attributes, dtype="d", copy=True, order="C")
        if (
            data.ndim != 3
            or min(data.shape) < 1
            or data.shape[2] > 128
            or data.size > 32000000
            or not np.isfinite(data).all()
        ):
            raise ValueError("Invalid temporal geometry")
        if type(parameters) is not int or not 1 <= parameters <= 128:
            raise ValueError("Invalid parameter count")
        data.flags.writeable = False
        self.data = data
        self.parameters = parameters
        self.formula = formula
        groups, vertices, width = data.shape
        self.count = groups * vertices
        lines = []
        a = [_Value(lines, f"a[i*{width}+{k}]") for k in range(width)]
        p = [
            _Value(lines, f"p[(i/{vertices})*{parameters}+{k}]")
            for k in range(parameters)
        ]
        outputs = tuple(formula(a, p))
        self.width = len(outputs)
        if not 1 <= self.width <= 128 or any(
            not isinstance(v, _Value) or v.lines is not lines for v in outputs
        ):
            raise ValueError("Expected temporal channels")
        if self.count * self.width > 32000000 or groups * parameters > 32000000:
            raise ValueError("Excessive temporal buffers")
        self._body = "\n".join(
            lines
            + [f"out[i*{self.width}+{k}]={v.name};" for k, v in enumerate(outputs)]
        )

    def source(self, scalar):
        """Emit typed arithmetic, preserving double constants on CUDA."""
        if scalar not in ("float", "double"):
            raise ValueError("Unknown temporal scalar")
        return self._body.format(scalar=scalar, suffix="f" if scalar == "float" else "")

    def evaluate(self, pose):
        """Evaluate one absolute pose as (parts, vertices, output channels)."""
        import numpy as np

        params = self._pose(pose, "d")
        a = self.data.transpose(2, 0, 1)
        p = params.T[:, :, None]
        out = np.stack(
            [np.broadcast_to(x, self.data.shape[:2]) for x in self.formula(a, p)],
            axis=-1,
        )
        if not np.isfinite(out).all():
            raise ValueError("Nonfinite result")
        return out

    def _pose(self, pose, dtype):
        import numpy as np

        v = np.ascontiguousarray(pose, dtype=dtype)
        if v.shape != (len(self.data), self.parameters) or not np.isfinite(v).all():
            raise ValueError("Invalid temporal pose")
        return v


def smooth_growth(x):
    """Saturate a normalised age and ease both endpoints on CPU or device."""
    if isinstance(x, _Value):
        name = f"v{len(x.lines)}"
        x.lines.append(
            f"{{scalar}} {name}=fmin(1.0{{suffix}},fmax(0.0{{suffix}},{x.name}));"
        )
        x = _Value(x.lines, name)
    else:
        import numpy as np

        x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def shoot_clocks(attributes, *, expansion=None, lean=None):
    """Bind each tuft's start, growth rate and shoot delays once per shot.

    Each row represents one site in stable contact order. Pass a single
    absolute field age per shutter sample. A zero first delay gives tuft
    age, negative results identify dormant shoots. Keep those slots so
    visibility and adaptive tessellation never shift the next site's index.
    With per-site expansion durations and lean coefficients the output
    appends two blocks in shoot order, the eased radial growth scale and
    lateral tilt coefficient. The model can override the primary shoot tilt.
    Contact, wind and topology remain the model's responsibility.
    """
    import numpy as np

    sites = np.asarray(attributes, dtype="d")
    if sites.ndim != 2 or sites.shape[1] < 3:
        raise ValueError("Expected start, rate and one or more delays")

    width = sites.shape[1]
    if expansion is not None or lean is not None:
        duration = np.asarray(expansion, dtype="d")
        if (
            duration.shape != (len(sites),)
            or np.shape(lean) != duration.shape
            or not np.all(duration > 0)
            or not np.isfinite(duration).all()
        ):
            raise ValueError("Expected positive durations and one lean per tuft")
        sites = np.column_stack((sites, 1 / duration, lean))

    def pose(a, p):
        age = (p[0] - a[0]) * a[1]
        times = tuple(age - delay for delay in a[2:width])
        if expansion is None:
            return times
        growth = tuple(smooth_growth(t * a[width]) for t in times)
        tilt = tuple(g * a[width + 1] for g in growth)
        return times + growth + tilt

    return TemporalTransform(sites[None], 1, pose)


class TemporalCompiler:
    """Open a serial, shot-scoped evaluator using the selected local backend.

    Keep the context open across all shutter times. Only pose parameters
    change. Results are independent host arrays. A failed explicit GPU request
    raises instead of substituting a CPU measurement. Never reuse a session
    after exit. No device is opened by constructing this service.

    Spring Draba frame 2964 showed why geometry error alone cannot qualify
    a backend. Metal float32 changed 37 pixels while CUDA double precision
    matched the same-host reference exactly. The CUDA leaf stage fell from
    5.83 to 4.73 ms including hair reconstruction, but the whole frame still
    took about 20 seconds. Keep the CPU implementation for delivery until
    end-to-end performance and pixel parity are established per device.
    """

    @contextmanager
    def bind(self, transform: TemporalTransform, backend):
        """Select an inherited implementation and release device storage on exit."""
        engine = backend.temporal_engine
        if engine == "cpu":
            yield transform.evaluate
        else:
            from waxworks.rendering.temporal_device import session

            with session(transform, engine) as evaluate:
                yield evaluate
