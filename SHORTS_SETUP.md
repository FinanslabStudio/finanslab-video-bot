# FinansLab Studio Shorts Engine

## What this adds

- Keeps the existing crypto-product promo renderer (`make_video.py`, `data.json`, and `render.yml`) unchanged.
- Adds `shorts.json` with the first 2027 fees-and-costs Shorts storyboard.
- Adds `shorts_video.py` to render a vertical MP4 with locally generated Turkish AI narration, burned-in captions, animated financial graphics, and optional Pexels portrait photos.
- Uses `yazgi-tts-1` with the `male-01` voice. It runs locally inside the GitHub Actions runner and does not need a paid TTS API or API secret.
- Adds a separate GitHub Actions workflow that uploads `finanslab_shorts.mp4` as the `finanslab-shorts` artifact.

## Cost policy

The Shorts renderer does not call ElevenLabs, Azure, Google Cloud, or any paid inference endpoint. The TTS model and its inference code are downloaded as open-source files and run on the GitHub Actions runner. Do not add billing-enabled API providers without the owner's prior approval.

Pexels photo lookup is optional. If no `PEXELS_API_KEY` is configured, the renderer falls back to its own animated financial-chart backgrounds. A Pexels API key can be obtained without a paid subscription; still respect Pexels' current API and media license terms.

Optional music can be placed at `assets/music.mp3`. Use only music with a license that permits the intended YouTube use. If it is absent, the video renders with narration only.

## Voice model and attribution

The Turkish male voice is `male-01` from `erkamk/yazgi-tts-1`. The model card states Apache-2.0 for the code and weights and lists training-data attributions. Include the following credit in the YouTube description:

`Turkish AI narration: yazgı-tts-1 by erkamk (Apache-2.0). Training-data acknowledgements: Alania Turkish Synthetic Speech (PatientDesk AI, CC BY 4.0), YODAS2, Common Voice, MediaSpeech and FLEURS. Model and attribution details: https://huggingface.co/erkamk/yazgi-tts-1`

Review the model card and attribution file again before redistributing model files or making material licensing changes.

## How to render

1. Open the repository's Actions tab.
2. Select `Render FinansLab Shorts`.
3. Choose `Run workflow` on the `feature/shorts-video-engine` branch, or push a change to `shorts.json` on that branch.
4. When the run completes, open the run and download the `finanslab-shorts` artifact. The ZIP contains `finanslab_shorts.mp4`.

No ElevenLabs API key or paid TTS subscription is required. The previously created ElevenLabs key is not used by this workflow; it can be revoked in ElevenLabs if it was created solely for this project.

## Local rendering

Requires Python 3.11+, FFmpeg, Pillow, SoundFile, PyTorch CPU, and the yazgi-tts package:

```bash
python -m pip install pillow soundfile
python -m pip install --index-url https://download.pytorch.org/whl/cpu torch
python -m pip install "yazgi-tts[hub] @ https://huggingface.co/erkamk/yazgi-tts-1/resolve/main/dist/yazgi_tts-0.1.0-py3-none-any.whl"
python shorts_video.py --input shorts.json
```

## Output

- 1080 x 1920, 9:16
- 30 FPS H.264 MP4 with AAC audio
- Turkish male AI narration generated locally
- Burned-in Turkish captions
- Artifact name: `finanslab-shorts`

## Editorial caution

The fee figures in `shorts.json` are editorial input and must be checked against the relevant official 2027 notices immediately before publication. The renderer does not fact-check numbers or calculate legal fees.
