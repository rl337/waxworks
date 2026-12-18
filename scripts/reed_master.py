"""Audit or encode a silent Reed Bed edition from validated per-frame EXRs."""

import argparse
import json
from collections import Counter
from contextlib import contextmanager
from dataclasses import asdict
from itertools import groupby

from picture_delivery import encode
from reed_cache import digest, portrait_track, read_frame, reframe
from reed_idle import CACHE, fingerprint
from reed_revisions import locked, scan

from waxworks.production.delivery import ExportTarget
from waxworks.production.mastering import AutoExposure, Look, PictureProfile


def select(root, profile, start, stop, proof):
    """Proofs can use smaller sources. No tier permits stale pixels or SDR to HDR."""
    if not 0 <= start < stop <= 5472:
        raise ValueError("Choose a range inside the picture clock")
    available, current, _, _ = scan(root)
    width, height = profile.target.size
    minimum = 2160 if width < height else height
    blocked = []
    selected = {}
    for f in range(start, stop):
        choices = [h for h in sorted(current, reverse=True) if f in current[h]]
        if not choices:
            blocked.append(
                (
                    f,
                    "stale"
                    if any(f in pool for pool in available.values())
                    else "missing-exr",
                )
            )
            continue
        if profile.hdr:
            choices = [h for h in choices if current[h][f] == "scene-linear"]
            if not choices:
                blocked.append((f, "sdr-derived"))
                continue
        h = choices[0]
        if not proof and h < minimum:
            blocked.append((f, "undersampled"))
            continue
        path = root / f"{h}p" / f"{f:06d}.json"
        row = json.loads(path.read_text())
        selected[f] = (h, current[h][f], row["sha256"])
    gaps = []
    for _, group in groupby(
        enumerate(blocked), lambda item: (item[1][0] - item[0], item[1][1])
    ):
        rows = [v for _, v in group]
        gaps.append(dict(start=rows[0][0], stop=rows[-1][0] + 1, reason=rows[0][1]))
    return selected, gaps


def master(
    root,
    profile,
    look,
    start,
    stop,
    *,
    proof=False,
    audit=False,
    check_source=None,
    auto=AutoExposure(),
):
    size = profile.target.size
    track = portrait_track() if size[0] < size[1] else None
    if not 0 <= start < stop <= 5472:
        raise ValueError("Choose a range inside the picture clock")
    # Only opening weather drives this modifier. Let any final envelope decay
    # naturally across the transition without metering the growth sequence.
    weather_stop = 38 * 24
    if auto and start >= weather_stop + auto.duration:
        auto = None
    first = max(0, start - auto.history) if auto else start
    with locked(root):
        selected, gaps = select(root, profile, first, stop, proof)
    counts = Counter(
        f"{h}p {source}" for f, (h, source, _) in selected.items() if f >= start
    )
    report = dict(
        start=start,
        stop=stop,
        counts=dict(counts),
        blocked=gaps,
        meter_start=first if auto else None,
    )
    if audit:
        return report
    if gaps:
        raise ValueError(f"Unavailable picture ranges: {gaps[:8]}")
    source = dict(
        key=root.name,
        frames={f: v for f, v in selected.items() if f >= start},
        pre_roll={f: v for f, v in selected.items() if f < start},
        auto_exposure=asdict(auto) if auto else None,
        proof=proof,
        framing=asdict(track) if track else None,
        working_space="linear Rec.709 D65",
        clock=24,
    )

    def image(f):
        h, kind, sha = selected[f]
        path = root / f"{h}p" / f"{f:06d}.exr"
        rgb, actual = read_frame(path, f, h)
        if kind != actual or digest(path.read_bytes()) != sha:
            raise ValueError(f"Source changed at {f}")
        return reframe(rgb.astype("f"), f, size, track)

    def images():
        for f in range(start, stop):
            rgb = image(f)
            if auto:
                rgb *= 2 ** source["exposure_ev"][f]
            yield f, rgb

    @contextmanager
    def check():
        with locked(root):
            if check_source and check_source() != root.name:
                raise ValueError("Render settings changed")
            if track and portrait_track() != track:
                raise ValueError("Framing changed")
            # Higher tiers can arrive during an encode. Only the chosen
            # sources and their invalidations affect this edition.
            current = scan(root)[1]
            for f, (height, kind, sha) in selected.items():
                path = root / f"{height}p" / f"{f:06d}.json"
                if (
                    current[height].get(f) != kind
                    or json.loads(path.read_text())["sha256"] != sha
                ):
                    raise ValueError(f"Picture revision changed at frame {f}")
            yield

    recipe = dict(source=source, profile=asdict(profile), look=asdict(look), version=3)
    identity = digest(json.dumps(recipe, sort_keys=True).encode())[:16]
    name = f"{profile.target.value}-{'hlg' if profile.hdr else 'sdr'}-{'proof' if proof else 'picture'}-{start}-{stop}-{identity}"
    output = root / "masters" / name
    if output.exists():
        with check():
            pass
    else:
        if auto:
            readings = {
                f: auto.meter(image(f)) for f in range(first, min(stop, weather_stop))
            }
            curve = auto.curve(readings, hdr=profile.hdr)
            source["exposure_ev"] = {f: curve.get(f, 0.0) for f in range(start, stop)}
        encode(
            output,
            profile,
            look,
            images(),
            start=start,
            stop=stop,
            size=size,
            fps=24,
            provenance=source,
            check=check,
            track=track,
            loop=start == 0 and stop == 5472,
        )
    receipt = json.loads((output / "receipt.json").read_text())
    if receipt["output"]["sha256"] != digest_file(output / "picture.mp4"):
        raise ValueError("Corrupt cached picture")
    report.update(
        folder=str(output),
        flags=dict(Counter(flag for q in receipt["quality"] for flag in q["flags"])),
    )
    return report


def digest_file(path):
    import hashlib

    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("audit", "encode"))
    parser.add_argument("target", type=ExportTarget, choices=list(ExportTarget))
    parser.add_argument("--start", type=int)
    parser.add_argument("--stop", type=int)
    parser.add_argument("--hdr", action="store_true")
    parser.add_argument(
        "--proof", action="store_true", help="Allow upsampling current EXRs"
    )
    parser.add_argument(
        "--auto-exposure", action=argparse.BooleanOptionalAction, default=True
    )
    for key, value in asdict(AutoExposure()).items():
        options = dict(type=type(value), default=value)
        if key == "region":
            options.update(
                type=float, nargs=4, metavar=("LEFT", "TOP", "RIGHT", "BOTTOM")
            )
        parser.add_argument("--ae-" + key.replace("_", "-"), **options)
    for key, value in asdict(Look()).items():
        parser.add_argument("--" + key, type=float, default=value)
    parser.set_defaults(highlight_fade=0.96)
    args = parser.parse_args()
    start, stop = (
        (2880, 3840) if args.target.size[0] < args.target.size[1] else (0, 5472)
    )
    try:
        result = master(
            CACHE / fingerprint(),
            PictureProfile(args.target, args.hdr),
            Look(**{k: getattr(args, k) for k in asdict(Look())}),
            start if args.start is None else args.start,
            stop if args.stop is None else args.stop,
            proof=args.proof,
            audit=args.mode == "audit",
            check_source=fingerprint,
            auto=AutoExposure(
                **{k: getattr(args, "ae_" + k) for k in asdict(AutoExposure())}
            )
            if args.auto_exposure
            else None,
        )
        print(json.dumps(result, indent=2))
    except (OSError, ValueError, RuntimeError) as exc:
        parser.error(str(exc))
