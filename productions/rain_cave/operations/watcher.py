"""User-started Mac task watcher for this local production.

Only registered production and reference subcommands execute; request data is never shell code. Start in
Terminal to grant this worker the same Metal access as the successful preflight.
No service installation, git operations or automatic login startup.
"""

from waxworks.paths import repo_root
from waxworks.production.manager import ProductionManager
from waxworks.production.project import ProductionWorkspace
import argparse
import fcntl
import json
import os
from pathlib import Path
import re
import signal
import subprocess
import time
import uuid

ROOT = repo_root()
NATIVE = ProductionManager(ProductionWorkspace(ROOT)).source(
    "riverbed-resonance", "native"
)
QUEUE = ROOT / "build/ci/metal"
STOP = False


def atomic(path, data):
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_text(json.dumps(data, indent=2) + "\n")
    temp.replace(path)


def command(request):
    if (
        not isinstance(request, dict)
        or not {"id", "task"} <= set(request)
        or set(request) - {"id", "task", "args", "timeout_seconds"}
    ):
        raise ValueError("Expected id/task, optional args/timeout_seconds")
    ident = request["id"]
    task = request["task"]
    if not isinstance(ident, str) or not re.fullmatch(
        r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,63}", ident
    ):
        raise ValueError("Invalid job ID")
    if not isinstance(task, str) or not re.fullmatch(r"[a-z][a-z0-9-]{0,63}", task):
        raise ValueError("Invalid subcommand")
    if task == "watch":
        raise ValueError("Start the watcher directly, not as its own queued job")
    args = request.get("args", [])
    if (
        not isinstance(args, list)
        or len(args) > 64
        or any(not isinstance(a, str) or len(a) > 4096 or "\x00" in a for a in args)
    ):
        raise ValueError("Invalid argument vector")
    if any(a == "--job-id" or a.startswith("--job-id=") for a in args):
        raise ValueError("Job ID is owned by the watcher")
    budget = request.get("timeout_seconds", 7 * 24 * 3600)
    if type(budget) is not int or not 1 <= budget <= 7 * 24 * 3600:
        raise ValueError("Timeout must be 1..604800 seconds")
    if task in REFERENCE_TASKS:
        if (
            len(args) not in (3, 4)
            or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", args[0])
            or args[1] != "--revision"
            or not re.fullmatch(r"[0-9a-f]{64}", args[2])
            or args[3:] not in ([], ["--apply"])
            or (task == "reference-verify" and args[3:])
        ):
            raise ValueError("Expected PACKAGE --revision SHA256 and optional --apply")
        return [
            str(ROOT / "build/bin/waxworks"),
            "projects", "references", REFERENCE_TASKS[task], *args,
        ], budget
    return [
        str(ROOT / ".venv/bin/python"),
        "-m",
        "waxworks.cli",
        "production",
        task,
        "--job-id",
        ident,
        *args,
    ], budget


def stop(*_):
    global STOP
    STOP = True


MAC_TASKS = frozenset({"preflight", "tissue-comparison"})
REFERENCE_TASKS = {
    "reference-push": "push",
    "reference-verify": "verify-remote",
    "reference-cleanup": "cleanup",
}
CLEANUP_TASKS = frozenset({"storage-cleanup", *REFERENCE_TASKS})
ALL = frozenset({"mac", "spark"})


def reservation(request):
    if request["task"] in CLEANUP_TASKS:
        return frozenset({"cleanup"})
    if request["task"] in MAC_TASKS:
        return frozenset({"mac"})
    args = request.get("args", [])
    if (
        request["task"] == "reed-draft"
        and args[:2] == ["--mode", "spark-preview"]
        and all(
            item in ("--height", "--seconds") or item.isdecimal() for item in args[2:]
        )
    ):
        return frozenset({"spark"})
    return ALL


def slots(request, queue):
    if request["task"] == "idle-preview":
        try:
            state = json.loads((queue / "preview-state.json").read_text())
            if (
                isinstance(state, dict)
                and state.get("job") == request["id"]
                and state.get("slot") == "spark"
            ):
                return frozenset({"spark"})
        except (OSError, ValueError):
            pass
    return reservation(request)


def terminate(child):
    if child.poll() is not None:
        return
    try:
        os.killpg(child.pid, signal.SIGTERM)
        try:
            child.wait(timeout=10)
        except subprocess.TimeoutExpired:
            os.killpg(child.pid, signal.SIGKILL)
            child.wait()
    except ProcessLookupError:
        child.wait()


def finish(queue, active, record):
    record["updated"] = time.time()
    atomic(queue / "results" / active.name, record)
    atomic(queue / "latest.json", record)
    active.unlink(missing_ok=True)


def schedule(queue, launch, stopped):
    jobs = {}
    try:
        while not stopped() or jobs:
            used = set()
            for key, (child, request, deadline, record) in list(jobs.items()):
                phase = (
                    "cancelled"
                    if stopped()
                    else "timed_out"
                    if time.monotonic() >= deadline
                    else None
                )
                if child.poll() is None and phase:
                    terminate(child)
                if child.poll() is not None:
                    record.update(
                        phase=phase
                        or ("passed" if child.returncode == 0 else "failed"),
                        exit_code=child.returncode,
                    )
                    finish(queue, queue / "running" / key, record)
                    del jobs[key]
                else:
                    used.update(slots(request, queue))
            # Process jobs in order. A waiting mixed task reserves both compute slots.
            for src in sorted((queue / "pending").glob("*.json")):
                if stopped() or used == ALL | {"cleanup"}:
                    break
                request = None
                try:
                    request = json.loads(src.read_text())
                    argv, budget = command(request)
                    if src.stem != request["id"]:
                        raise ValueError("Job filename mismatch")
                    if (queue / "results" / src.name).exists() or src.name in jobs:
                        raise ValueError("Duplicate job")
                    # New previews reserve both until selection in the child.
                    required = reservation(request)
                    if used.intersection(required):
                        used.update(required)
                        continue
                    active = queue / "running" / src.name
                    src.replace(active)
                except (OSError, ValueError) as exc:
                    if src.exists():
                        dest = (
                            queue
                            / "results"
                            / ("refused-" + uuid.uuid4().hex + ".json")
                        )
                        atomic(
                            dest,
                            dict(
                                phase="refused",
                                error=str(exc),
                                updated=time.time(),
                                source=src.name,
                            ),
                        )
                        src.unlink(missing_ok=True)
                    continue
                log = queue / "results" / (src.stem + ".log")
                record = dict(request=request, log=str(log), started=time.time())
                try:
                    env = dict(os.environ, WAXWORKS_SLOT_JOB=request["id"])
                    with log.open("w") as output:
                        child = launch(
                            argv,
                            cwd=ROOT,
                            stdout=output,
                            stderr=subprocess.STDOUT,
                            start_new_session=True,
                            env=env,
                        )
                except OSError as exc:
                    finish(queue, active, dict(record, phase="failed", error=str(exc)))
                    continue
                jobs[src.name] = (child, request, time.monotonic() + budget, record)
                used.update(required)
            running = [
                dict(
                    child_pid=c.pid,
                    task=r["task"],
                    id=r["id"],
                    started=rec["started"],
                    slots=sorted(slots(r, queue)),
                )
                for c, r, _, rec in jobs.values()
            ]
            atomic(
                queue / "heartbeat.json",
                dict(
                    pid=os.getpid(),
                    phase="running" if jobs else "idle",
                    updated=time.time(),
                    jobs=running,
                    **(running[0] if running else {}),
                ),
            )
            if not stopped():
                time.sleep(0.25)
    finally:
        for child, *_ in jobs.values():
            terminate(child)


def run(start_quality=False):
    for name in ["pending", "running", "results"]:
        (QUEUE / name).mkdir(parents=True, exist_ok=True)
    lock = (QUEUE / "watcher.lock").open("a")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        raise SystemExit("A watcher is already running")
    signal.signal(signal.SIGINT, stop)
    signal.signal(signal.SIGTERM, stop)
    # No automatic rerun after a worker crash: preserve the interrupted request.
    for old in (QUEUE / "running").glob("*.json"):
        result = QUEUE / "results" / old.name
        if not result.exists():
            atomic(
                result,
                {
                    "phase": "interrupted",
                    "request": json.loads(old.read_text()),
                    "updated": time.time(),
                },
            )
        old.unlink()
    if start_quality:
        submit("references-quality")
    if (QUEUE / "preview.enabled").exists():
        subprocess.run(
            [
                str(ROOT / ".venv/bin/python"),
                str(ROOT / "scripts/reed_idle.py"),
                "enable",
            ],
            cwd=ROOT,
            check=True,
        )
    print(
        f"Watching {QUEUE}/pending; Ctrl-C stops the worker and its active task.",
        flush=True,
    )
    try:
        schedule(QUEUE, subprocess.Popen, lambda: STOP)
    finally:
        atomic(
            QUEUE / "heartbeat.json",
            {"pid": os.getpid(), "phase": "stopped", "updated": time.time()},
        )
        lock.close()


def submit(task, args=None, timeout_seconds=604800):
    ident = time.strftime("%Y%m%d-%H%M%S") + "-" + uuid.uuid4().hex[:8]
    request = {
        "id": ident,
        "task": task,
        "args": args or [],
        "timeout_seconds": timeout_seconds,
    }
    command(request)
    if task == "render-to-mastering":
        if any(a in ("--plan-only", "--expect-plan") or a.startswith("--expect-plan=") for a in request["args"]):
            raise ValueError("The watcher owns render-delivery planning")
        planned = subprocess.run(
            [str(ROOT / "build/bin/waxworks"), "production", "render-to-mastering", "--plan-only", "--job-id", ident, *request["args"]],
            check=True, capture_output=True, text=True, timeout=180,
        )
        digest = json.loads(planned.stdout)["plan_sha256"]
        if not re.fullmatch("[0-9a-f]{64}", digest):
            raise ValueError("Invalid render-delivery plan receipt")
        request["args"] += ["--expect-plan", digest]
        command(request)
    (QUEUE / "pending").mkdir(parents=True, exist_ok=True)
    atomic(QUEUE / "pending" / (ident + ".json"), request)
    print(json.dumps(request))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--submit", metavar="SUBCOMMAND")
    parser.add_argument("--timeout-seconds", type=int, default=604800)
    parser.add_argument("command_args", nargs=argparse.REMAINDER)
    parser.add_argument("--status", action="store_true")
    parser.add_argument(
        "--start-quality",
        action="store_true",
        help="Start the watcher and queue five 256-sample reference frames",
    )
    args = parser.parse_args()
    if args.submit:
        submit(
            args.submit,
            args.command_args[1:]
            if args.command_args[:1] == ["--"]
            else args.command_args,
            args.timeout_seconds,
        )
    elif args.status:
        p = QUEUE / "heartbeat.json"
        if p.exists():
            record = json.loads(p.read_text())
            record["age_seconds"] = time.time() - record["updated"]
            print(json.dumps(record, indent=2))
        else:
            print("Watcher has not been started")
    else:
        run(start_quality=args.start_quality)
