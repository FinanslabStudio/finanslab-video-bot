#!/usr/bin/env python3
"""Render a vertical FinansLab Studio Shorts video with ElevenLabs narration."""

import argparse
import json
import math
import os
import re
import subprocess
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageEnhance

ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / "assets"
SCENE_ASSETS = ASSETS / "scenes"
FRAMES = ROOT / "shorts_frames"
OUTPUT = ROOT / "finanslab_shorts.mp4"
VOICE_FILE = ROOT / "shorts_voice.mp3"
W, H = 1080, 1920
RENDER_FPS = 15
OUTPUT_FPS = 30

NAVY = "#071426"
PANEL = "#101D36"
WHITE = "#FFFFFF"
YELLOW = "#F5C542"
RED = "#E55353"
GREEN = "#39B980"
MUTED = "#B8C5D8"

FONT_BOLD_CANDIDATES = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf",
]
FONT_REG_CANDIDATES = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf",
]


def load_font(candidates, size):
    for candidate in candidates:
        if Path(candidate).exists():
            return ImageFont.truetype(candidate, size=size)
    return ImageFont.load_default()


FONT_BRAND = load_font(FONT_BOLD_CANDIDATES, 36)
FONT_KICKER = load_font(FONT_BOLD_CANDIDATES, 26)
FONT_TITLE = load_font(FONT_BOLD_CANDIDATES, 72)
FONT_SUBTITLE = load_font(FONT_REG_CANDIDATES, 34)
FONT_LABEL = load_font(FONT_BOLD_CANDIDATES, 30)
FONT_VALUE = load_font(FONT_BOLD_CANDIDATES, 64)
FONT_CAPTION = load_font(FONT_BOLD_CANDIDATES, 38)
FONT_FOOTER = load_font(FONT_REG_CANDIDATES, 25)


def run(command):
    subprocess.run(command, cwd=ROOT, check=True)


def wrap_words(text, max_chars=22):
    words = str(text).split()
    lines, current = [], ""
    for word in words:
        candidate = f"{current} {word}".strip()
        if len(candidate) > max_chars and current:
            lines.append(current)
            current = word
        else:
            current = candidate
    if current:
        lines.append(current)
    return lines


def draw_centered(draw, text, y, font, fill, max_chars=22, line_gap=16):
    lines = wrap_words(text, max_chars)
    for line in lines:
        box = draw.textbbox((0, 0), line, font=font, stroke_width=0)
        x = (W - (box[2] - box[0])) // 2
        draw.text((x, y), line, font=font, fill=fill)
        y += box[3] - box[1] + line_gap
    return y


def download_pexels_photo(query, destination, api_key):
    if not api_key or destination.exists():
        return destination if destination.exists() else None
    params = urllib.parse.urlencode({
        "query": query,
        "orientation": "portrait",
        "per_page": 5,
    })
    request = urllib.request.Request(
        f"https://api.pexels.com/v1/search?{params}",
        headers={"Authorization": api_key, "User-Agent": "FinansLabStudio-Shorts/1.0"},
    )
    try:
        with urllib.request.urlopen(request, timeout=25) as response:
            payload = json.loads(response.read().decode("utf-8"))
        photos = payload.get("photos", [])
        if not photos:
            return None
        source = photos[0].get("src", {}).get("large2x") or photos[0].get("src", {}).get("large")
        if not source:
            return None
        with urllib.request.urlopen(source, timeout=30) as response:
            destination.write_bytes(response.read())
        return destination
    except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, ValueError) as exc:
        print(f"UYARI: Pexels görseli alınamadı ({query}): {exc}")
        return None


def prepare_scene_images(scenes):
    SCENE_ASSETS.mkdir(parents=True, exist_ok=True)
    api_key = os.getenv("PEXELS_API_KEY", "").strip()
    images = []
    for index, scene in enumerate(scenes, start=1):
        local = SCENE_ASSETS / f"scene_{index:02d}.jpg"
        image_path = local if local.exists() else download_pexels_photo(
            scene.get("visual_query", scene.get("headline", "finance")),
            local,
            api_key,
        )
        if image_path:
            try:
                images.append(Image.open(image_path).convert("RGB"))
                print(f"Görsel hazır: {image_path.name}")
                continue
            except OSError:
                pass
        images.append(None)
        print(f"Bilgi: Sahne {index} için fotoğraf bulunamadı; hareketli grafik arka planı kullanılacak.")
    return images


def create_voice(data):
    api_key = os.getenv("ELEVENLABS_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError(
            "ELEVENLABS_API_KEY bulunamadı. GitHub repository Settings > Secrets and variables > Actions bölümüne "
            "ELEVENLABS_API_KEY secret'ını ekleyin."
        )

    voice = data.get("voice", {})
    voice_id = voice.get("voice_id", "").strip()
    if not voice_id:
        raise RuntimeError("shorts.json içindeki voice.voice_id alanı boş.")

    narration = " ".join(scene.get("narration", "").strip() for scene in data["scenes"]).strip()
    model_id = voice.get("model_id", "eleven_multilingual_v2")
    url = (
        f"https://api.elevenlabs.io/v1/text-to-speech/{urllib.parse.quote(voice_id)}"
        "?output_format=mp3_44100_128"
    )
    body = json.dumps({
        "text": narration,
        "model_id": model_id,
        "voice_settings": {
            "stability": 0.48,
            "similarity_boost": 0.82,
            "style": 0.18,
            "use_speaker_boost": True,
        },
    }).encode("utf-8")
    request = urllib.request.Request(
        url,
        data=body,
        headers={
            "xi-api-key": api_key,
            "Content-Type": "application/json",
            "Accept": "audio/mpeg",
            "User-Agent": "FinansLabStudio-Shorts/1.0",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=180) as response:
            VOICE_FILE.write_bytes(response.read())
    except urllib.error.HTTPError as exc:
        details = exc.read().decode("utf-8", errors="replace")[:1200]
        raise RuntimeError(f"ElevenLabs seslendirme hatası HTTP {exc.code}: {details}") from exc
    if not VOICE_FILE.exists() or VOICE_FILE.stat().st_size < 1000:
        raise RuntimeError("ElevenLabs geçerli bir ses dosyası döndürmedi.")
    print(f"AI seslendirme hazır: {VOICE_FILE.stat().st_size:,} bayt")


def probe_duration(path):
    result = subprocess.run(
        [
            "ffprobe", "-v", "error", "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1", str(path),
        ],
        cwd=ROOT, check=True, capture_output=True, text=True,
    )
    return float(result.stdout.strip())


def background_for_scene(photo, scene_index, scene_time):
    if photo is None:
        image = Image.new("RGB", (W, H), NAVY)
        draw = ImageDraw.Draw(image)
        # Subtle animated financial grid and rising bars.
        for x in range(40, W, 90):
            draw.line((x, 250, x, H - 260), fill="#112743", width=2)
        for y in range(300, H - 240, 100):
            draw.line((40, y, W - 40, y), fill="#112743", width=2)
        values = [0.18, 0.28, 0.24, 0.42, 0.38, 0.58, 0.52, 0.76, 0.88]
        base_y = 1300
        for idx, value in enumerate(values):
            x = 110 + idx * 105
            bar_h = int(420 * value)
            draw.rounded_rectangle(
                (x, base_y - bar_h, x + 54, base_y),
                radius=14, fill=("#F5C542" if idx == len(values)-1 else "#24466B"),
            )
        draw.line(
            [(70 + i * 110, 1180 - int(values[i] * 300)) for i in range(len(values))],
            fill=YELLOW, width=7,
        )
    else:
        zoom = 1.04 + 0.04 * min(1.0, scene_time)
        target_ratio = W / H
        img_ratio = photo.width / photo.height
        if img_ratio > target_ratio:
            new_h = int(H * zoom)
            new_w = int(new_h * img_ratio)
        else:
            new_w = int(W * zoom)
            new_h = int(new_w / img_ratio)
        resized = photo.resize((new_w, new_h), Image.Resampling.LANCZOS)
        left = max(0, (new_w - W) // 2)
        top = max(0, (new_h - H) // 2)
        image = resized.crop((left, top, left + W, top + H))
    # Dark transparent wash makes text readable.
    overlay = Image.new("RGBA", (W, H), (4, 13, 28, 132))
    image = Image.alpha_composite(image.convert("RGBA"), overlay).convert("RGB")
    return image


def scene_caption_chunks(text, max_words=5):
    words = re.findall(r"\S+", text.strip())
    if not words:
        return []
    return [" ".join(words[i:i + max_words]) for i in range(0, len(words), max_words)]


def draw_metric_cards(draw, metrics, y):
    if not metrics:
        return
    count = min(len(metrics), 2)
    gap = 22
    card_w = (W - 120 - gap * (count - 1)) // count
    for idx, metric in enumerate(metrics[:2]):
        x = 60 + idx * (card_w + gap)
        draw.rounded_rectangle(
            (x, y, x + card_w, y + 245),
            radius=28, fill=PANEL, outline="#355273", width=3,
        )
        draw.text((x + 28, y + 30), metric.get("label", ""), font=FONT_LABEL, fill=MUTED)
        value = str(metric.get("value", ""))
        value_font = FONT_VALUE if len(value) < 13 else load_font(FONT_BOLD_CANDIDATES, 50)
        draw_centered(draw, value, y + 112, value_font, YELLOW, max_chars=16, line_gap=8)


def render_frame(scene, scene_index, scene_count, photo, local_progress, caption):
    image = background_for_scene(photo, scene_index, local_progress)
    draw = ImageDraw.Draw(image)

    # Brand lockup and progress indicator.
    draw.rounded_rectangle((54, 58, 1026, 132), radius=24, fill=(7, 20, 38, 210))
    draw.text((82, 76), data_brand, font=FONT_BRAND, fill=YELLOW)
    draw.text((870, 82), f"{scene_index + 1:02d}/{scene_count:02d}", font=FONT_KICKER, fill=WHITE)
    progress_width = int(940 * ((scene_index + local_progress) / scene_count))
    draw.rounded_rectangle((70, 158, 1010, 169), radius=5, fill="#34465F")
    draw.rounded_rectangle((70, 158, 70 + progress_width, 169), radius=5, fill=YELLOW)

    kicker = scene.get("type", "analysis").upper()
    draw_centered(draw, kicker, 255, FONT_KICKER, YELLOW, max_chars=30)
    y = draw_centered(draw, scene.get("headline", ""), 340, FONT_TITLE, WHITE, max_chars=20, line_gap=18)

    subtitle = scene.get("subheadline")
    if subtitle:
        draw_centered(draw, subtitle, y + 8, FONT_SUBTITLE, MUTED, max_chars=30)
    elif scene.get("metrics"):
        draw_metric_cards(draw, scene["metrics"], max(850, min(1180, y + 50)))
    elif scene.get("type") == "context":
        # Percentage centerpiece.
        draw_centered(draw, "2027", 930, FONT_VALUE, WHITE, max_chars=12)
        draw_centered(draw, "%27,83", 1040, FONT_VALUE, YELLOW, max_chars=12)
        draw_centered(draw, "Yeniden değerleme oranı", 1150, FONT_SUBTITLE, MUTED, max_chars=32)
    elif scene.get("type") == "cta":
        draw_centered(draw, "YORUMLARDA BULUŞALIM", 1050, FONT_LABEL, YELLOW, max_chars=28)

    # Bottom subtitle panel.
    draw.rounded_rectangle((54, 1510, 1026, 1742), radius=30, fill=(7, 20, 38, 238), outline="#314D6B", width=2)
    if caption:
        draw_centered(draw, caption, 1570, FONT_CAPTION, WHITE, max_chars=34, line_gap=10)
    draw_centered(draw, "EKONOMİYİ BİRLİKTE ANLAMAYA DEVAM EDİYORUZ", 1810, FONT_FOOTER, MUTED, max_chars=48)
    return image


def build_caption_schedule(scene, start, end):
    chunks = scene_caption_chunks(scene.get("narration", ""))
    if not chunks:
        return []
    word_counts = [max(1, len(chunk.split())) for chunk in chunks]
    total = sum(word_counts)
    cursor = start
    schedule = []
    for chunk, count in zip(chunks, word_counts):
        duration = (end - start) * count / total
        schedule.append((cursor, cursor + duration, chunk))
        cursor += duration
    return schedule


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", default="shorts.json", help="Shorts content JSON file")
    args = parser.parse_args()

    config_path = ROOT / args.input
    if not config_path.exists():
        raise FileNotFoundError(f"İçerik dosyası bulunamadı: {config_path}")
    with config_path.open("r", encoding="utf-8") as handle:
        data = json.load(handle)

    global data_brand
    data_brand = data.get("brand", "FinansLab Studio")
    scenes = data.get("scenes", [])
    if not scenes:
        raise ValueError("shorts.json en az bir sahne içermeli.")

    for item in scenes:
        if not item.get("narration") or not item.get("headline"):
            raise ValueError("Her sahnede narration ve headline alanları zorunludur.")

    print("1/4 - Türkçe AI seslendirme hazırlanıyor...")
    create_voice(data)
    audio_duration = probe_duration(VOICE_FILE)
    target_duration = float(data.get("format", {}).get("target_duration_seconds", 58))
    final_duration = max(target_duration, audio_duration + 1.0)
    duration_weights = [
        max(0.1, float(scene.get("end", i + 1)) - float(scene.get("start", i)))
        for i, scene in enumerate(scenes)
    ]
    weight_total = sum(duration_weights)
    cursor = 0.0
    scene_ranges = []
    caption_schedule = []
    for scene, weight in zip(scenes, duration_weights):
        scene_end = cursor + final_duration * weight / weight_total
        scene_ranges.append((cursor, scene_end))
        caption_schedule.extend(build_caption_schedule(scene, cursor, scene_end))
        cursor = scene_end

    print("2/4 - Sahne görselleri hazırlanıyor...")
    photos = prepare_scene_images(scenes)
    FRAMES.mkdir(parents=True, exist_ok=True)
    for old in FRAMES.glob("frame_*.jpg"):
        old.unlink()

    total_frames = math.ceil(final_duration * RENDER_FPS)
    print("3/4 - Dikey grafikler, altyazılar ve animasyonlar oluşturuluyor...")
    scene_index = 0
    caption_index = 0
    for frame_no in range(total_frames):
        current_time = frame_no / RENDER_FPS
        while scene_index < len(scene_ranges) - 1 and current_time >= scene_ranges[scene_index][1]:
            scene_index += 1
        scene_start, scene_end = scene_ranges[scene_index]
        local_progress = (current_time - scene_start) / max(0.01, scene_end - scene_start)
        while caption_index < len(caption_schedule) - 1 and current_time >= caption_schedule[caption_index][1]:
            caption_index += 1
        caption = ""
        if caption_schedule and caption_schedule[caption_index][0] <= current_time < caption_schedule[caption_index][1]:
            caption = caption_schedule[caption_index][2]

        frame = render_frame(
            scenes[scene_index], scene_index, len(scenes), photos[scene_index],
            max(0.0, min(1.0, local_progress)), caption,
        )
        frame.save(FRAMES / f"frame_{frame_no:05d}.jpg", quality=88, optimize=True)
        if frame_no % 150 == 0:
            print(f"  Kare {frame_no}/{total_frames}")

    print("4/4 - MP4 dosyası birleştiriliyor...")
    music_path = ASSETS / "music.mp3"
    base_command = [
        "ffmpeg", "-y",
        "-framerate", str(RENDER_FPS),
        "-i", str(FRAMES / "frame_%05d.jpg"),
        "-i", str(VOICE_FILE),
    ]
    if music_path.exists():
        command = base_command + [
            "-stream_loop", "-1", "-i", str(music_path),
            "-filter_complex",
            "[1:a]volume=1.0[voice];[2:a]volume=0.10[music];"
            "[voice][music]amix=inputs=2:duration=first:dropout_transition=2[audio]",
            "-map", "0:v", "-map", "[audio]",
        ]
    else:
        command = base_command + ["-map", "0:v", "-map", "1:a"]

    command += [
        "-vf", f"fps={OUTPUT_FPS},format=yuv420p",
        "-c:v", "libx264", "-preset", "medium", "-crf", "20",
        "-c:a", "aac", "-b:a", "192k",
        "-af", f"apad=pad_dur={max(0.0, final_duration - audio_duration + 0.2):.2f}",
        "-t", f"{final_duration:.2f}",
        "-movflags", "+faststart",
        str(OUTPUT),
    ]
    run(command)

    if not OUTPUT.exists() or OUTPUT.stat().st_size < 100_000:
        raise RuntimeError("MP4 oluşturulamadı veya dosya beklenenden küçük.")
    print(f"Tamamlandı: {OUTPUT.name} ({OUTPUT.stat().st_size:,} bayt)")
    print(f"Süre: {final_duration:.1f} sn | Çözünürlük: {W}x{H} | FPS: {OUTPUT_FPS}")


if __name__ == "__main__":
    main()
