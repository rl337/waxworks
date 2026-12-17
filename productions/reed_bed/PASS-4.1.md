# 4.1 · Full draft continuity and current spot checks

The 228 one-second UHD segments date from December 15. Run PYTHONPATH=src:scripts .venv/bin/python scripts/reed_continuity_scan.py from the repository root. This checks 24 frames per segment at 24 fps and scores all 5,471 consecutive pairs at 320×180. The last-to-first check uses 160×90. Outputs stay in build/productions/reed-bed/take/continuity-4.

Nine incoming frames exceed twice the local 17-edge median plus the noise allowance (mean change divided by one plus the median exceeds two). Frames 397, 398, 400, 565, 566 and 568 surround the known lightning flashes. The other three were reviewed below. This diagnostic ranks surprises and does not independently establish visual quality.

| Time | Earlier mean absolute RGB change | Current observation |
| --- | ---: | --- |
| 00:29 | 6.90 | 1.24, between 1.46 and 1.07 in a fresh 144-sample UHD CPU storm series. The foreground blend starts at 36 seconds. |
| 00:38 | 0.38 | No cut in the fixed final Spark plate test. See 3.29 for moving weather. |
| 02:08 | 29.78 | 2.11. The pimpernel remains aligned across the change of renderer. |
| 03:18 | 6.13 | 0.95. The flower and surrounding grass stay aligned. |

Current growth, visit and return frames use 640×360 with the delivery shutter plan. Compare at 320×180. The draft and current renders differ in sampling and focus, so the numbers do not isolate a single cause. Five-frame windows centred at 3448, 3593 and 4482 show continuous flight or camera movement. The strong change near 5402 is a gradual horizon reveal. The last four frames use the draft opening as the target of the current closing blend. Frame 5471 matches that supplied plate exactly.

Proceed to a fresh render. Recheck all edges on the actual new output, including the wrap, before delivery. The old segments cannot certify the latest scene or serve as final footage.
