# Rain-cave MP4 export

The accepted WebGL preview can export a deterministic 216-second, 24 fps,
960×540 image sequence at 256 optical/shutter samples per frame. Audio is the
unaltered stereo 48 kHz `listen.wav` from the Submediant v4 handoff; encoding
maps it explicitly into AAC at 256 kbit/s alongside H.264 CRF 18 video.
The output has 5,184 frames and a 216-second duration.

Start the localhost receiver with the project virtualenv (do not resolve the
Python symlink outside the virtualenv):

```
.venv/bin/python local-assets/productions/rain_cave/export_server.py
```

`imageio-ffmpeg==0.8.2` supplies the local macOS ARM FFmpeg executable. Pillow
validates incoming PNG dimensions and integrity. The service binds only to
127.0.0.1:8773, accepts same-origin frame uploads, and rejects out-of-order or
oversized frames. It prevents idle system sleep while running.

Open http://127.0.0.1:8773/export.html and use **Start / resume MP4 render**.
Keep the browser tab open and the laptop awake; closing the lid or suspending
the browser interrupts rendering. **Pause export** stops between sample batches;
only complete frames are saved. Reloading and resuming starts at the first
missing frame. A restarted receiver scans the existing consecutive PNG files.
Do not change scene files or rendering settings while resuming this version.

The exporter reads completed pixels before the WebGL drawing buffer is discarded,
flips the rows into image order, and saves lossless PNG checkpoints. It uses
scene time (frame / 24), not wall-clock time or audio playback. Thus slow rendering
does not change music synchronisation or omit animation frames.

Artifacts: `build/renders/rain-cave-v11/frames/`, `status.json`,
`render-manifest.json`, and eventually `rain-cave.mp4`. Once every frame exists,
the receiver automatically encodes the video and attaches the soundtrack.
`http://127.0.0.1:8773/export/status` reports state; `/export.mp4` serves the
finished movie. Encoding failures retain frames and an `encode.log` for retry.

Validation: local H.264/AAC mux and decode smoke test passed, including 48 kHz
stereo audio and 24 fps video. Full-movie acceptance remains pending until all
frames render and final decode/duration/synchronisation checks complete.
