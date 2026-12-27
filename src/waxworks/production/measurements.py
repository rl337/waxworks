"""Distribution reports for measured completed work, never GPU utilisation."""
from __future__ import annotations

import math
from collections import defaultdict
from statistics import mean


def distribution(values: list[float]) -> dict:
    """Report p50/p95 by linear interpolation for finite nonnegative seconds."""
    if not values or any(not math.isfinite(v) or v < 0 for v in values):
        raise ValueError('Expected nonempty finite nonnegative measurements')
    ordered = sorted(values)

    def percentile(fraction):
        position = fraction * (len(ordered) - 1)
        lo = int(position)
        hi = min(lo + 1, len(ordered) - 1)
        return ordered[lo] + (ordered[hi] - ordered[lo]) * (position - lo)

    return {'count': len(values), 'mean': mean(values), 'p50': percentile(.5),
            'p95': percentile(.95), 'maximum': max(values)}


def summarize(rows: list[dict], *, section_frames: int = 576) -> dict:
    """Summarize completed frame times by section, retaining unavailable counters.

    Sections default to 24 seconds at 24 fps. Estimates are observed p50/p95
    bounds, not confidence intervals or a promise about unseen sections.
    """
    if section_frames < 1:
        raise ValueError('section_frames must be positive')
    sections = defaultdict(list)
    stages = defaultdict(list)
    for row in rows:
        sections[str(row['frame'] // section_frames)].append(row['seconds'])
        for name, value in row.get('stages', {}).items():
            if name.endswith('_seconds') and isinstance(value, (float, int)):
                stages[name].append(value)
    return {'sections': {k: distribution(v) for k, v in sections.items()},
            'stages': {k: distribution(v) for k, v in stages.items()},
            'gpu_utilisation': None, 'peak_system_memory_bytes': None,
            'note': 'Wait is not utilisation; allocated device bytes are not peak system RAM.'}


def estimate_duration(section_frames: dict[str, int], measurements: dict[str, list[float]]) -> dict:
    """Weight representative section measurements; refuse unmeasured sections.

    p50/p95 are observed planning scenarios, not statistical confidence bounds.
    Setup/encoding time is outside this frame-only estimate and must be budgeted
    separately. Different quality configurations must never share measurements.
    """
    if not section_frames or any(type(n) is not int or n <= 0 for n in section_frames.values()):
        raise ValueError('Expected positive frame counts for each section')
    if set(section_frames) - measurements.keys():
        raise ValueError('Every scheduled section needs representative measurements')
    summaries = {name: distribution(measurements[name]) for name in section_frames}
    return {'p50_seconds': sum(n * summaries[k]['p50'] for k, n in section_frames.items()),
            'p95_seconds': sum(n * summaries[k]['p95'] for k, n in section_frames.items()),
            'sections': summaries, 'scope': 'frame work only; observed planning scenarios'}
