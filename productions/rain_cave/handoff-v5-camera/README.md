# Riverbed — camera-following audio edition

216s, stereo 48kHz/24-bit. Original title and cave-named filenames are historical: the setting is an open field along a riverbed.

master.wav replaces the movie soundtrack at t=0 with no offset. listen.wav is the audition. Direct glass/tins/wind/rain follow the accepted film camera and actual source locations. The wet-sand rain remains underneath the music. outdoor_reflections.wav is a quiet diffuse ground/support reflection layer, replacing the old cave reverberation entirely. Sum all five stems at unity; no additional reverb.

The original composition is retained byte-equivalent as data. All mono source audio was verified against decoded v4 dry stems before camera processing within original TPDF quantization tolerance. Impacts remain at their exact sample frames; no acoustic propagation delay or Doppler. No new river-water ambience was invented.

spatial-mix.json documents panning, softened distance law and artistic distance floor. Sound continues off camera. Camera focal length and shallow depth of field do not control loudness. The camera basis matches the renderer. spatial-controls.npz carries source gains at 240Hz, tested against dense direct evaluation; rain is evaluated per sample. animation-timeline.json uses accepted contact and release positions. inputs/ retains the exact camera, layout, cues, parent score, source archive and verified film fingerprint. The original accepted video remains untouched in Waxworks.

Source command: .venv/bin/python local-music/songs/cave-of-small-hours/spatial_remix.py. Preserve exclusive output folders and use a new run path for revisions. Spatial rendering is a cinematic stereo approximation, not a calibrated acoustic or terrain-occlusion simulation.
