# Classic Train 🚂

Fully automated 3D train Shorts: every day a new procedurally generated
episode (train vs bumpy / broken / zigzag / rollercoaster track) is rendered
with Blender (bpy, Cycles CPU) on GitHub Actions, scored with procedural
sound, and optionally uploaded to YouTube.

Every episode comes from a **seed** (default: today's date), which picks:

| Thing | Options |
|---|---|
| Track | `waves`, `big_dip`, `zigzag`, `rollercoaster` |
| Loco | WDM red diesel, WAP blue electric (with OHE poles), steam black, WDP orange |
| Coaches | ICF blue, LHB red, Rajdhani, vintage green, maroon classic (5–8 coaches) |
| Scene | green fields, desert, sunset plains, autumn |
| Hook text, speed, bump size, horn timing | random |

Shots (18 s, 24 fps, 1080×1920):
1. 0–6 s — front chase cam, loco coming at you
2. 6–12 s — wide side view, whole train riding the waves
3. 12–18 s — trackside cam, train blasts past + horn

All audio is synthesized (no samples) and all models are built in code, so
there is no third-party copyright in the output.

## Run locally

```bash
pip install -r requirements.txt          # Python 3.13 (bpy 5.3 wheel)
# quick preview: every 54th frame, small
python render.py --seed 7 --step 54 --width 360 --height 640 --samples 8 --out preview
# full episode
python render.py --seed 7 --out frames
python make_video.py --seed 7 --frames frames --out out
```

## GitHub Actions

`.github/workflows/daily.yml` runs daily at 14:37 PKT (and on manual
dispatch with an optional seed). It splits the 432 frames over 8 parallel
jobs, then assembles the video. The mp4 + `metadata.json` (title,
description, tags) are committed to the `videos` branch (one folder per seed) and also kept as a workflow artifact for 30 days.

### YouTube auto-upload (optional)

1. Google Cloud Console → enable **YouTube Data API v3** → OAuth client
   (Desktop app) → download `client_secret.json`.
2. On your PC: `pip install google-auth-oauthlib && python get_refresh_token.py client_secret.json`
3. Add repo secrets `YT_CLIENT_ID`, `YT_CLIENT_SECRET`, `YT_REFRESH_TOKEN`.

Without the secrets, the upload step is skipped and you download the
video from the run's artifacts.

## Layout

```
ct/config.py   seed -> episode choices (pure python)
ct/track.py    track centreline profile per style
ct/scene.py    bpy scene: track, embankment, trees, poles, loco, coaches, cameras
ct/audio.py    procedural rumble / clacks / horn
render.py      render a frame range
make_video.py  frames + audio + hook text -> mp4, metadata.json
upload_youtube.py
```
