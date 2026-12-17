# Waxworks production objects

Original artwork by Richard Lee, CC BY 4.0. Software MIT.
Source and generator documentation at https://github.com/rl337/waxworks and
https://rl337.org/waxworks/api.html. Converted from the authored scene to
indexed GLB and companion data. Open scene.glb with a glTF 2.0 viewer.
Scene metadata is in metres, Z up. GLB uses (x,z,-y). All paths are relative
to the pack root. Manifest dependencies describe direct resource usage.

First Light is the original still before later keepsakes. Its GLB embeds the
Issues sheet. The composed bulb position supersedes the local lamp transform.
Riverbed uses the v1 set and timeline. Scene placement metadata is already
baked into the vertices. Apply the named SVG sheets using the supplied
rotation and vessel dimensions. GLB alone previews static geometry. It does
not simulate glass transport, water, lighting, wind or audio.

For Riverbed, track files live under tracks/. Camera includes the terminal
sample at 216 s. Impact frames use 48000 samples/s. Ground wetness is
433 frames of 64 by 64 unsigned bytes at 2 Hz. For each delta file, using
NumPy and its matching JSON dictionary info, decode losslessly with

    a = np.frombuffer(data, 'u1').reshape(-1, info['frames']).T.copy().view(info['word'])
    for _ in range(2):
        np.cumsum(a, axis=0, dtype=info['word'], out=a)

Check SHA-256 of a.tobytes() against decoded_sha256. View debris words as
little-endian float32 and reshape by frame, particle and stride. Plant pairs
are unsigned bytes scaled by decode_scale/255 plus decode_bias. The fourth
_WIND component indexes the plant track. Motion requires a custom player.
