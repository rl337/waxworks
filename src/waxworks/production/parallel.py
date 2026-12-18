"""Run two disjoint delivery schedules without sharing mutable scene state."""

from multiprocessing import get_context


def _local(worker, tasks, stop):
    try:
        worker(tasks, stop)
    except BaseException:
        stop.set()
        raise


def parallel_delivery(worker, local, remote):
    """Keep remote ownership on the caller and isolate CPU work in a fresh process.

    Tasks are unique output indices. The picklable worker receives its own
    ordered tuple and a stop event. Check it between bounded units of work.
    Failure on either side stops subsequent units. Publish a final movie
    only after both workers complete. No child is needed for a single queue.
    """
    from waxworks.rendering.nvidia import delivery_retries

    local, remote = tuple(local), tuple(remote)
    if len(set(local + remote)) != len(local) + len(remote):
        raise ValueError("Duplicate delivery output")
    ctx = get_context("spawn")
    stop = ctx.Event()
    if not (remote and local):
        if remote:
            with delivery_retries(stop):
                worker(remote, stop)
        elif local:
            worker(local, stop)
        return
    child = ctx.Process(target=_local, args=(worker, local, stop))
    child.start()
    try:
        with delivery_retries(stop):
            worker(remote, stop)
    except BaseException:
        stop.set()
        raise
    finally:
        child.join()
    if child.exitcode or stop.is_set():
        raise RuntimeError("Concurrent delivery failed")
