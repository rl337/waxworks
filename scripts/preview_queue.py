"""One bounded idle batch across trusted, active production timelines."""

import json
import os
import time

from waxworks.di import ProjectConfigs, TimelineRenderer
from waxworks.production.manager import ProductionManager
from waxworks.production.project import ProductionWorkspace

# Temporary operator policy: keep automatic preview storage at HD or below.
# Manual delivery renders and existing UHD caches retain their identities.
MAX_AUTOMATIC_PREVIEW_HEIGHT = 1080


def select(manager, configs, last):
    """Return the next adapter and report, rotating ties by stable ID."""
    jobs = {}
    report = {}
    for row in manager.discover():
        if not row.get("active") or row["visibility"] == "external":
            continue
        ident = row["id"]
        try:
            manager.get(ident)
            if configs.load(ident).get_timeline_renderer_class() is None:
                raise ValueError("No timeline renderer")
            timeline = configs.injector(ident).inject(TimelineRenderer)
            if timeline.project_id != ident:
                raise ValueError("Timeline identity mismatch")
            adapter = timeline.idle_preview()
            if adapter is None:
                raise ValueError("Timeline has no idle preview adapter")
            height = adapter.next_height()
            if height is not None:
                if height not in (480, 1080, 2160):
                    raise ValueError("Unsupported preview resolution")
                if height > MAX_AUTOMATIC_PREVIEW_HEIGHT:
                    report[ident] = f"Paused by preview policy: {height}p exceeds {MAX_AUTOMATIC_PREVIEW_HEIGHT}p"
                    continue
                jobs[ident] = (height, adapter)
            report[ident] = height or "complete"
        except Exception as exc:
            report[ident] = str(exc)
    if not jobs:
        return None, None, report
    ident = min(jobs, key=lambda i: (jobs[i][0], i <= last, i))
    return ident, jobs[ident][1], report


def run_batch(root, queue, priority, atomic):
    """Refresh selection after each batch or idle poll. Isolate job errors."""
    manager = ProductionManager(ProductionWorkspace(root))
    configs = ProjectConfigs(manager)
    path = queue / "preview-state.json"
    try:
        last = json.loads(path.read_text())["last"]
    except (OSError, ValueError, KeyError, TypeError):
        last = ""
    ident, adapter, report = select(manager, configs, last)
    state = dict(
        last=ident or last, selected=ident, projects=report, updated=time.time(),
        max_preview_height=MAX_AUTOMATIC_PREVIEW_HEIGHT,
    )
    if ident == "reed-bed" and getattr(adapter, "preview_slot", None) == "spark":
        state.update(job=os.environ.get("WAXWORKS_SLOT_JOB"),slot="spark")
    atomic(path, state)
    if not ident:
        return False
    priority.current = lambda: manager.get(ident)["active"]
    if not priority.is_set():
        adapter.render_batch(priority)
    return True
