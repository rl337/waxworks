"""Reed Bed per-frame HALF archives and registered SDR fallbacks."""

import hashlib
import json
import os
import re

import numpy as np

WIDTH = {480: 856, 1080: 1920, 2160: 3840}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read_frame(path, index, height):
    import OpenEXR

    image = OpenEXR.File(str(path))
    header = image.header()
    rgb = image.channels()["RGB"].pixels
    source = header["waxworksSource"]
    if (
        header["frameIndex"] != index
        or source not in ("scene-linear", "sdr-derived")
        or rgb.shape != (height, WIDTH[height], 3)
        or not np.isfinite(rgb).all()
    ):
        raise ValueError("Invalid cached frame")
    return rgb, source


def receive(stream, limit, frames, folder, height):
    """Verify the bounded MP4 envelope, then one checksummed half RGB frame at a time."""
    import OpenEXR

    from waxworks.rendering.nvidia import _verified

    checksum = stream.readline(100)
    meta = stream.readline(4_000_000)
    report = json.loads(meta)
    rows = report["rows"]
    size = sum(part["bytes"] for part in report["segments"])
    if not 0 < size < limit or [r["frame"] for r in rows] != list(frames):
        raise ValueError("Invalid archive envelope")
    result = checksum + meta + stream.read(size)
    _verified(result)
    width = WIDTH[height]
    length = width * height * 6
    if os.fstat(stream.fileno()).st_size - stream.tell() != len(rows) * length:
        raise ValueError("Incomplete archive payload")
    for row in rows:
        f = row["frame"]
        data = stream.read(length)
        if digest(data) != row["pixel_hash"]:
            raise ValueError("Frame checksum mismatch")
        pixels = np.frombuffer(data, "<f2").reshape(height, width, 3)
        path = folder / f"{f:06d}.exr"
        OpenEXR.File(
            dict(
                frameIndex=f,
                waxworksSource=row["source"],
                compression=OpenEXR.ZIP_COMPRESSION,
            ),
            {"RGB": pixels},
        ).write(str(path))
        decoded, source = read_frame(path, f, height)
        if source != row["source"] or not np.array_equal(pixels, decoded):
            raise ValueError("EXR round trip mismatch")
    return result


def install(stage, folder, rows, height, atomic, epoch=0):
    folder.mkdir(parents=True, exist_ok=True)
    for row in rows:
        f = row["frame"]
        path = stage / f"{f:06d}.exr"
        dest = folder / path.name
        checksum = digest(path.read_bytes())
        path.replace(dest)
        atomic(
            dest.with_suffix(".json"),
            dict(
                frame=f,
                height=height,
                fps=24,
                epoch=epoch,
                source=row["source"],
                sha256=checksum,
                mtime=dest.stat().st_mtime_ns,
                size=dest.stat().st_size,
            ),
        )


def inventory(folder, height, epochs=None):
    """Receipts commit frames. Rehash changed files without rereading hundreds of GB per batch."""
    found = {}
    for receipt in folder.glob("??????.json"):
        try:
            row = json.loads(receipt.read_text())
            f = int(receipt.stem)
            path = receipt.with_suffix(".exr")
            stat = path.stat()
            if (
                0 <= f < 5472
                and f == row["frame"]
                and height == row["height"]
                and row["source"] in ("scene-linear", "sdr-derived")
                and stat.st_size == row["size"]
                and (
                    stat.st_mtime_ns == row["mtime"]
                    or digest(path.read_bytes()) == row["sha256"]
                )
            ):
                if epochs is not None:
                    epochs[f] = int(row.get("epoch", 0))
                found[f] = row["source"]
        except (ValueError, TypeError, KeyError, OSError):
            continue
    return found


def legacy(root, key, cached):
    """Only a deliberately registered predecessor may provide editorial coverage."""
    clips, stills = {}, {}
    index = root / key / "legacy.json"
    if index.exists():
        info = json.loads(index.read_text())
        old = info["key"]
        if not re.fullmatch("[0-9a-f]{64}", old):
            raise ValueError("Invalid legacy revision")
        for height in WIDTH:
            folder = root / old / f"{height}p"
            for second in cached(folder):
                clips[second] = folder / f"take-{second:03d}.mp4"
        for name, checksum in info.get("stills", {}).items():
            if re.fullmatch("[0-9]{6}.png", name):
                path = root.parent / "quality" / name
                if path.is_file() and digest(path.read_bytes()) == checksum:
                    stills[int(path.stem)] = path
    for height in WIDTH:
        folder = root / key / f"{height}p"
        for second in cached(folder):
            clips[second] = folder / f"take-{second:03d}.mp4"
    return clips, stills


def plan(ready, clips, stills, levels, choose, satisfied=None, dirty=None):
    timeline = set(range(len(levels)))
    covered = set(stills).union(*ready.values())
    covered.update(f for s in clips for f in range(s * 24, s * 24 + 24))
    groups = [(480, timeline - covered)]
    for h in WIDTH:
        if dirty:
            groups.append((h, dirty[h]))
        groups.append((h, timeline - set((satisfied or ready)[h])))
    for h, missing in groups:
        if missing:
            return (
                h,
                choose({f // 24 for f in missing}, levels, h),
                len(timeline & covered),
            )
    return None, [], len(timeline)


def review_mark(image, source_height, media, *, stale=False):
    """Burn source information into the SDR review only, after scaling."""
    import cv2

    height, width = image.shape[:2]
    scale = min(height / 480, width / 360)
    label = f"{source_height}p  |  {media}"
    if source_height < height:
        label += "  |  UPSCALED"
    if stale:
        label += "  |  STALE"
    font = cv2.FONT_HERSHEY_SIMPLEX
    weight = max(1, round(scale))
    size = 0.48 * scale
    (w, h), baseline = cv2.getTextSize(label, font, size, weight)
    margin, pad = round(14 * scale), round(9 * scale)
    right, bottom = width - margin, height - margin
    x, y = right - w - 2 * pad, bottom - h - baseline - 2 * pad
    panel = image[y:bottom, x:right]
    panel[:] = panel * 0.24
    panel[:, : round(3 * scale)] = (255, 178, 70) if stale else (117, 219, 200)
    cv2.putText(
        image,
        label,
        (x + pad, y + pad + h),
        font,
        size,
        (255, 255, 255),
        weight,
        cv2.LINE_AA,
    )
    return image


def portrait_track():
    """Load shot decisions from the selected production, independent of the EXR cache."""
    from waxworks.di import build_injector
    from waxworks.production.framing import PortraitTrack
    from waxworks.production.manager import ProductionManager

    manager = build_injector().inject(ProductionManager)

    def load(name):
        return json.loads(manager.source("reed-bed", name).read_text())

    return PortraitTrack.from_shots(
        load("shot-framing.json"), load("timing.json")["sections"]
    )


def reframe(image, frame, size, track):
    """Sample the authored full-height window before resizing and display conversion."""
    import cv2

    h, w = image.shape[:2]
    if track is not None:
        center = (track.center(frame) * w - 0.5, (h - 1) / 2)
        image = cv2.getRectSubPix(image, (round(h * 9 / 16), h), center)
    if image.shape[:2] == size[::-1]:
        return image
    return cv2.resize(
        image, size, interpolation=cv2.INTER_AREA if h > size[1] else cv2.INTER_LINEAR
    )


def assemble(root, key, cached, height, start, stop, *, target=None):
    """Resolve best available frames and encode a uniform-size SDR review."""
    import cv2
    from reed_draft import encode
    from reed_lens import tone_map

    if not 0 <= start < stop <= 5472:
        raise ValueError("Invalid frame range")
    clips, stills = legacy(root, key, cached)
    folders = {h: root / key / f"{h}p" for h in WIDTH}
    from reed_revisions import scan

    ready, current, _, dirty = scan(root / key)

    def images():
        cap = last = None
        try:
            for f in range(start, stop):
                h = next(
                    (
                        h
                        for pool in (current, ready)
                        for h in reversed(WIDTH)
                        if f in pool[h]
                    ),
                    None,
                )
                if h:
                    path = folders[h] / f"{f:06d}.exr"
                    if (
                        digest(path.read_bytes())
                        != json.loads(path.with_suffix(".json").read_text())["sha256"]
                    ):
                        raise ValueError(f"Corrupt frame {f}")
                    rgb, source = read_frame(path, f, h)
                    rgb = rgb.astype("f")
                    rgb = reframe(rgb, f, size, track)
                    display = (
                        tone_map(rgb)
                        if source == "scene-linear"
                        else np.rint(255 * np.clip(rgb, 0, 1) ** 0.455).astype("u1")
                    )
                    media = (
                        "EXR linear" if source == "scene-linear" else "EXR SDR-derived"
                    )
                    yield review_mark(display, h, media, stale=f not in current[h])
                    continue
                if f in stills:
                    bgr = cv2.imread(str(stills[f]))
                else:
                    path = clips.get(f // 24)
                    if path is None:
                        raise ValueError(f"No coverage for frame {f}")
                    if last != f - 1 or f % 24 == 0:
                        if cap is not None:
                            cap.release()
                        cap = cv2.VideoCapture(str(path))
                        if f % 24:
                            cap.set(cv2.CAP_PROP_POS_FRAMES, f % 24)
                    _, bgr = cap.read()
                    last = f
                if bgr is None:
                    raise ValueError(f"Unreadable fallback at {f}")
                display = reframe(bgr, f, size, track)[:, :, ::-1].copy()
                yield review_mark(
                    display,
                    bgr.shape[0],
                    "PNG SDR" if f in stills else "MP4 SDR",
                    stale=f in dirty.get(bgr.shape[0], ()),
                )
        finally:
            if cap is not None:
                cap.release()

    size = target.size if target else (WIDTH[height], height)
    track = portrait_track() if size[0] < size[1] else None
    label = target.value if target else f"{height}p"
    out = root / key / f"review-{start}-{stop}-{label}.mp4"
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix(".part.mp4")
    try:
        encode(start // 24, images(), path=tmp, expected=stop - start, size=size)
        tmp.replace(out)
    finally:
        tmp.unlink(missing_ok=True)
    return out
