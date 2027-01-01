# FinansLab Studio Shorts Engine

## What this adds

- Keeps the existing crypto-product promo renderer (`make_video.py`, `data.json`, and `render.yml`) unchanged.
- Adds a separate vertical 9:16 renderer driven by `shorts.json`.
- Generates Turkish narration through the ElevenLabs Text-to-Speech API.
- Uses Pexels portrait photos when `PEXELS_API_KEY` is configured; otherwise it falls back to animated financial graphics.
- Burns captions into the video and uploads the finished MP4 as a GitHub Actions artifact.

## Required GitHub Actions secret

Add this repository secret before running the workflow:

- `ELEVENLABS_API_KEY`: an API key from the ElevenLabs account that owns or can use the selected voice.

Open: Settings > Secrets and variables > Actions > New repository secret.
Never paste an API key into `shorts.json`, source code, an issue, or a chat message.

## Optional image secret

- `PEXELS_API_KEY`: a Pexels API key. If omitted, the renderer uses its own animated financial-chart backgrounds. For the intended mixed real-footage + graphics look, add this secret.

Place optional music at `assets/music.mp3`. Keep the track licensed for commercial YouTube use. If it is absent, the video renders with narration only.

## How to render

1. Add the required `ELEVENLABS_API_KEY` secret (and optionally `PEXELS_API_KEY`).
2. Open the Actions tab.
3. Select `Render FinansLab Shorts`.
4. Choose `Run workflow` on the `feature/shorts-video-engine` branch, or push a change to `shorts.json` on that branch.
5. When the run completes, open the run and download the `finanslab-shorts` artifact. The ZIP contains `finanslab_shorts.mp4`.

## Local rendering

Requires Python 3.11+, FFmpeg, Pillow, and the same environment variables:

```bash
python -m pip install pillow
python shorts_video.py --input shorts.json
```

## Current content caution

The fee figures in `shorts.json` are editorial input and must be checked against the relevant official 2027 notices immediately before publication. The renderer does not fact-check numbers or calculate legal fees.

## Output

- 1080 x 1920, 9:16
- 30 FPS H.264 MP4 with AAC audio
- Turkish AI narration
- Burned-in Turkish captions
- Artifact name: `finanslab-shorts`
