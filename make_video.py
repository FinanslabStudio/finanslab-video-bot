import json
import os
import subprocess
from PIL import Image, ImageDraw, ImageFont

# 1. Veriyi JSON'dan oku
with open("data.json", "r", encoding="utf-8") as f:
    data = json.load(f)

W, H = 1080, 1920  # 9:16 dikey video
FPS = 30
OUT_DIR = "frames"
os.makedirs(OUT_DIR, exist_ok=True)

# Font yükleme (Linux runner'daki fontlar + güvenli fallback)
font_candidates_bold = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
]
font_candidates_reg = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
]

def pick_font(paths, size):
    for p in paths:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()

font_title = pick_font(font_candidates_bold, 68)
font_sub = pick_font(font_candidates_reg, 38)
font_label = pick_font(font_candidates_bold, 48)
font_val = pick_font(font_candidates_bold, 62)
font_chg = pick_font(font_candidates_bold, 42)
font_footer = pick_font(font_candidates_reg, 32)

items = data.get("items", [])
duration_sec = 8
total_frames = FPS * duration_sec

for i in range(total_frames):
    t = i / FPS
    img = Image.new("RGB", (W, H), "#0B1120")
    draw = ImageDraw.Draw(img)

    # Üst şerit
    draw.rectangle([0, 0, W, 16], fill="#38BDF8")

    # Başlık alanı
    draw.text((80, 120), str(data.get("brand", "FİNANSLAB STUDIO")), font=font_sub, fill="#38BDF8")
    draw.text((80, 185), str(data.get("title", "Haftalık Piyasa Özeti")), font=font_title, fill="#F8FAFC")
    draw.text((80, 285), str(data.get("subtitle", "")), font=font_sub, fill="#94A3B8")

    # Kartlar
    y_start = 460
    card_h = 220
    gap = 40

    for idx, item in enumerate(items):
        appear_t = 0.3 + idx * 0.45
        if t < appear_t:
            continue
        progress = min(1.0, (t - appear_t) / 0.4)
        offset_x = int((1 - progress) * 120)

        y = y_start + idx * (card_h + gap)
        draw.rounded_rectangle(
            [80 + offset_x, y, W - 80 + offset_x, y + card_h],
            radius=28,
            fill="#1E293B",
            outline="#334155",
            width=3,
        )

        name = str(item.get("name", ""))
        val = str(item.get("value", ""))
        chg = str(item.get("change", ""))

        draw.text((130 + offset_x, y + 40), name, font=font_label, fill="#CBD5E1")
        draw.text((130 + offset_x, y + 115), val, font=font_val, fill="#FFFFFF")

        is_pos = chg.strip().startswith("+")
        badge_color = "#10B981" if is_pos else "#EF4444"
        draw.text((W - 330 + offset_x, y + 85), chg, font=font_chg, fill=badge_color)

    # Alt bilgi
    draw.text((80, H - 150), str(data.get("footer", "@FinansLabStudio")), font=font_footer, fill="#64748B")
    draw.text((80, H - 105), "Yatırım tavsiyesi değildir.", font=font_footer, fill="#475569")

    img.save(f"{OUT_DIR}/frame_{i:04d}.png")

# 2. FFmpeg ile MP4'e çevir
out_file = "finanslab_video.mp4"
subprocess.run([
    "ffmpeg", "-y",
    "-framerate", str(FPS),
    "-i", f"{OUT_DIR}/frame_%04d.png",
    "-c:v", "libx264",
    "-pix_fmt", "yuv420p",
    "-movflags", "+faststart",
    out_file
], check=True)

if not os.path.exists(out_file) or os.path.getsize(out_file) == 0:
    raise RuntimeError("finanslab_video.mp4 olusturulamadi veya bos.")

print(f"Video hazir: {out_file} ({os.path.getsize(out_file)} bayt)")
