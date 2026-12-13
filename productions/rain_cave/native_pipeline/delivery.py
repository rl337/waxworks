"""Verified atomic film delivery; audio identity is pinned before rendering."""
import json, subprocess, wave, time
from pathlib import Path
import imageio_ffmpeg
from waxworks.production.checkpoints import atomic_json, file_digest


def audio_identity(path, duration):
    if not Path(path).is_file():
        raise FileNotFoundError(f"Rebuild the soundtrack from Submediant sources or pass --audio. Missing {path}")
    with wave.open(str(path),'rb') as sound:
        info={'sha256':file_digest(path),'sample_rate':sound.getframerate(),
              'channels':sound.getnchannels(),'sample_frames':sound.getnframes()}
    if info['sample_rate']!=48000 or info['channels']!=2:
        raise ValueError('Production audio must be 48 kHz stereo WAV')
    if info['sample_frames']/info['sample_rate'] < duration:
        raise ValueError('Soundtrack shorter than declared frame range')
    return info


def deliver(store, output, audio, expected_audio, count, fps, size):
    store.require(range(count))
    if audio_identity(audio,count/fps)!=expected_audio:
        raise ValueError('Soundtrack identity changed before encoding')
    ffmpeg=imageio_ffmpeg.get_ffmpeg_exe()
    temp=output/'rain-cave.partial.mp4';movie=output/'rain-cave.mp4'
    started=time.monotonic()
    with (output/'encode.log').open('a') as log:
        subprocess.run([ffmpeg,'-y','-framerate',str(fps),'-i',str(store.root/'frames/%06d.png'),
                        '-i',str(audio),'-map','0:v:0','-map','1:a:0','-c:v','libx264','-preset','slow',
                        '-crf','18','-pix_fmt','yuv420p','-c:a','aac','-b:a','320k',
                        '-t',str(count/fps),'-movflags','+faststart',str(temp)],check=True,stdout=log,stderr=log)
        # Decode every video frame and validate the actual delivered dimensions/FPS.
        reader=imageio_ffmpeg.read_frames(str(temp),pix_fmt='rgb24')
        metadata=next(reader);decoded=sum(1 for _ in reader)
        if decoded!=count or tuple(metadata['size'])!=size or abs(metadata['fps']-fps)>.001:
            raise ValueError(f'Video metadata/count mismatch: {metadata}, {decoded}')
        decoded_audio=output/'decoded-audio.partial.wav'
        try:
            subprocess.run([ffmpeg,'-y','-v','error','-i',str(temp),'-map','0:a:0','-c:a','pcm_s16le',str(decoded_audio)],check=True,stdout=log,stderr=log)
            with wave.open(str(decoded_audio),'rb') as sound:
                seconds=sound.getnframes()/sound.getframerate()
                if sound.getnchannels()!=2 or sound.getframerate()!=48000 or abs(seconds-count/fps)>1024/48000+.002:
                    raise ValueError('Encoded audio stream format or duration mismatch')
        finally:decoded_audio.unlink(missing_ok=True)
    report={'video_frames':decoded,'fps':fps,'size':size,'duration_seconds':count/fps,
            'decoded_audio_seconds':seconds,'audio':expected_audio,'sha256':file_digest(temp),
            'encode_and_verify_seconds':time.monotonic()-started,'full_decode':'passed',
            'musical_sync_review':'pending','visual_acceptance':'pending'}
    temp.replace(movie);atomic_json(output/'delivery.json',report)
    return report
