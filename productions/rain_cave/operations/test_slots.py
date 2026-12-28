"""RENDER-02 integration tests using disposable queues and bounded child processes."""

import json
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

import watcher


class SlotTests(unittest.TestCase):
    def test_admission(self):
        with tempfile.TemporaryDirectory() as tmp:
            q = Path(tmp)
            self.assertEqual(watcher.reservation(dict(task="storage-cleanup")), {"cleanup"})
            self.assertEqual(watcher.reservation(dict(task="tissue-comparison")), {"mac"})
            request = dict(id="one", task="idle-preview")
            for data in ("{", '{"job":"old","slot":"spark"}', "[]"):
                (q / "preview-state.json").write_text(data)
                self.assertEqual(watcher.slots(request, q), watcher.ALL)
            self.assertEqual(
                watcher.reservation(
                    dict(
                        task="reed-draft",
                        args=["--mode", "spark-preview", "--mode", "hybrid"],
                    )
                ),
                watcher.ALL,
            )
            self.assertEqual(
                watcher.reservation(
                    dict(
                        task="reed-draft",
                        args=["--mode", "spark-preview", "--seconds", "2"],
                    )
                ),
                {"spark"},
            )
            with self.assertRaises(ValueError):
                watcher.command(dict(request, slot="mac"))

    def test_overlap_timeout_and_exclusive(self):
        with tempfile.TemporaryDirectory() as tmp:
            q = Path(tmp)
            for sub in ("pending", "running", "results"):
                (q / sub).mkdir()
            for ident, task in [
                ("a", "idle-preview"),
                ("b", "storage-cleanup"),
                ("c", "preflight"),
                ("d", "benchmark"),
                ("e", "storage-cleanup"),
            ]:
                watcher.atomic(
                    q / "pending" / f"{ident}.json",
                    dict(id=ident, task=task, timeout_seconds=1 if ident == "b" else 8),
                )

            def launch(argv, **kwargs):
                key = kwargs["env"]["WAXWORKS_SLOT_JOB"]
                if key == "a":
                    watcher.atomic(
                        q / "preview-state.json", dict(job=key, slot="spark")
                    )
                return subprocess.Popen(
                    [
                        sys.executable,
                        "-c",
                        f"import time;time.sleep({dict(a=2, b=5, c=0.1, d=0.1, e=0.1)[key]})",
                    ],
                    **kwargs,
                )

            start = time.monotonic()

            def stopped():
                return (q / "results/d.json").exists() or time.monotonic() - start > 10

            watcher.schedule(q, launch, stopped)
            a, b, c, d = [
                json.loads((q / "results" / f"{k}.json").read_text()) for k in "abcd"
            ]
            self.assertEqual(
                [r["phase"] for r in (a, b, c, d)],
                ["passed", "timed_out", "passed", "passed"],
            )
            self.assertLess(b["started"], a["updated"])
            self.assertLess(c["started"], b["updated"])
            self.assertGreaterEqual(d["started"], max(c["updated"], a["updated"]))
            e = json.loads((q / "results/e.json").read_text())
            self.assertEqual(e["phase"], "passed")
            self.assertGreaterEqual(e["started"], b["updated"])
            self.assertLess(e["started"], a["updated"])
            self.assertFalse(list((q / "running").iterdir()))

    def test_reference_tasks(self):
        for task, op in watcher.REFERENCE_TASKS.items():
            args = ["waxworks-study-studies", "--revision", "a" * 64]
            req = dict(id="test", task=task, args=args)
            self.assertEqual(watcher.reservation(req), {"cleanup"})
            self.assertEqual(watcher.command(req)[0][-6:], ["projects", "references", op, *args])
            for extra in (["--library", "/tmp"], ["--apply", "--apply"]):
                with self.assertRaises(ValueError):
                    watcher.command(dict(req, args=args + extra))
