import json
import os
import subprocess
from PIL import Image, ImageDraw, ImageFont, ImageOps

with open("data.json", "r", encoding="utf-8") as f:
    data = json.load(f)

W, H = 1080, 1920
FPS = 30
DURATION_SEC = 18
TOTAL_FRAMES = FPS * DURATION_SEC
OUT_DIR = "frames"
os.makedirs(OUT_DIR, exist_ok=True)

def pick_font(paths, size):
    for p in paths:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()

BOLD_PATHS = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
]
REG_PATHS = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
]

f_brand = pick_font(BOLD_PATHS, 36)
f_h1 = pick_font(BOLD_PATHS, 56)
f_sub = pick_font(REG_PATHS, 34)
f_card_t = pick_font(BOLD_PATHS, 42)
f_body = pick_font(REG_PATHS, 36)
f_price = pick_font(BOLD_PATHS, 76)
f_cta = pick_font(BOLD_PATHS, 46)
f_foot = pick_font(REG_PATHS, 28)

poster_path = "poster.png"
has_poster = os.path.exists(poster_path)
if has_poster:
    poster_orig = Image.open(poster_path).convert("RGB")

def draw_header(draw, title, subtitle):
    draw.rectangle([0, 0, W, 18], fill="#22D3EE")
    draw.text((70, 80), data.get("brand", "FİNANSLAB STUDIO"), font=f_brand, fill="#22D3EE")
    draw.text((70, 135), title, font=f_h1, fill="#F8FAFC")
    draw.text((70, 215), subtitle, font=f_sub, fill="#94A3B8")

def draw_footer(draw):
    draw.line([(70, H - 170), (W - 70, H - 170)], fill="#1E293B", width=2)
    draw.text((70, H - 135), data.get("footer", "@FinansLabStudio"), font=f_foot, fill="#94A3B8")

def render_poster_scene(img, draw, local_t, scene_dur):
    if not has_poster:
        draw.text((70, 500), "poster.png bulunamadi", font=f_h1, fill="#EF4444")
        return
    # Hafif Ken Burns yakınlaştırma
    prog = min(1.0, local_t / max(0.001, scene_dur))
    scale = 1.0 + 0.06 * prog
    target_w = int(940 * scale)
    resized = poster_orig.resize((target_w, target_w), Image.Resampling.LANCZOS)
    # Kareyi 940x940'a ortalayarak kırp
    cx = (resized.width - 940) // 2
    cy = (resized.height - 940) // 2
    cropped = resized.crop((cx, cy, cx + 940, cy + 940))
    img.paste(cropped, (70, 320))

    draw.rounded_rectangle([70, 1310, W - 70, 1520], radius=26, fill="#111C33", outline="#22D3EE", width=3)
    draw.text((110, 1345), data.get("product", ""), font=f_card_t, fill="#F8FAFC")
    draw.text((110, 1425), data.get("tagline", ""), font=f_sub, fill="#FACC15")

def render_targets_scene(draw, local_t):
    draw.text((70, 340), "Örnek Plan (LONG • BTCUSDT)", font=f_card_t, fill="#22D3EE")
    s = data.get("sample", {})
    draw.text(
        (70, 405),
        f"Giriş: {s.get('entry','-')}  |  Miktar: {s.get('size','-')}  |  Komisyon: {s.get('fee','-')}",
        font=f_sub,
        fill="#CBD5E1",
    )

    targets = data.get("targets", [])
    for idx, t_item in enumerate(targets):
        if local_t < idx * 0.45:
            continue
        y = 510 + idx * 210
        draw.rounded_rectangle([70, y, W - 70, y + 175], radius=24, fill="#132238", outline="#334155", width=3)
        draw.text((110, y + 28), f"{t_item.get('step','')}  —  Hedef: {t_item.get('price','')}", font=f_card_t, fill="#F8FAFC")
        draw.text((110, y + 98), f"Satış: {t_item.get('sell_pct','')}   |   Miktar: {t_item.get('qty','')}", font=f_body, fill="#22D3EE")

    draw.rounded_rectangle([70, 1180, W - 70, 1430], radius=26, fill="#0F2E28", outline="#10B981", width=3)
    draw.text((110, 1215), f"Tahmini Toplam Gelir: {s.get('total_income','-')}", font=f_card_t, fill="#34D399")
    draw.text((110, 1285), f"Ağırlıklı Ort. Çıkış: {s.get('avg_exit','-')}", font=f_body, fill="#E2E8F0")
    draw.text((110, 1345), f"Kalan Pozisyon: {s.get('remaining','-')}", font=f_body, fill="#94A3B8")

def render_highlights_scene(draw, local_t):
    highlights = data.get("highlights", [])
    for idx, h in enumerate(highlights):
        if local_t < idx * 0.35:
            continue
        y = 360 + idx * 195
        draw.rounded_rectangle([70, y, W - 70, y + 150], radius=24, fill="#111C33", outline="#22D3EE", width=2)
        draw.rounded_rectangle([100, y + 42, 132, y + 108], radius=8, fill="#22D3EE")
        draw.text((160, y + 52), h, font=f_body, fill="#F8FAFC")

def render_cta_scene(draw):
    draw.rounded_rectangle([70, 460, W - 70, 880], radius=36, fill="#111C33", outline="#22D3EE", width=4)
    draw.text((120, 520), data.get("product", ""), font=f_card_t, fill="#F8FAFC")
    draw.rounded_rectangle([120, 640, 560, 800], radius=24, fill="#FACC15")
    draw.text((160, 682), data.get("price_badge", "Sadece 99 TL"), font=f_price, fill="#0B1120")

    draw.rounded_rectangle([70, 950, W - 70, 1130], radius=32, fill="#7C3AED")
    draw.text((130, 1012), f"{data.get('cta', 'Shopier\'de Satışta')}  >", font=f_cta, fill="#FFFFFF")
    draw.text((70, 1210), "Kademeli satış planını önceden kur, riskini yönet.", font=f_sub, fill="#CBD5E1")

for i in range(TOTAL_FRAMES):
    t = i / FPS
    img = Image.new("RGB", (W, H), "#070D1A")
    draw = ImageDraw.Draw(img)

    if t < 5.5:
        draw_header(draw, "Kademeli Çıkış Planlayıcı", data.get("meta", ""))
        render_poster_scene(img, draw, t, 5.5)
    elif t < 10.5:
        draw_header(draw, "Hedeflere Göre Çıkış", "Satış yüzdesi ve kalan pozisyonu gör")
        render_targets_scene(draw, t - 5.5)
    elif t < 14.5:
        draw_header(draw, "Öne Çıkan Özellikler", "Tarayıcıda hızlı ve düzenli planlama")
        render_highlights_scene(draw, t - 10.5)
    else:
        draw_header(draw, "Hemen Başla", "FinansLab Studio Dijital Ürün")
        render_cta_scene(draw)

    draw_footer(draw)
    img.save(f"{OUT_DIR}/frame_{i:04d}.png")

out_file = "finanslab_video.mp4"
subprocess.run([
    "ffmpeg", "-y",
    "-framerate", str(FPS),
    "-i", f"{OUT_DIR}/frame_%04d.png",
    "-c:v", "libx264",
    "-pix_fmt", "yuv420p",
    "-movflags", "+faststart",
    out_file,
], check=True)

if not os.path.exists(out_file) or os.path.getsize(out_file) == 0:
    raise RuntimeError("finanslab_video.mp4 olusturulamadi.")
print(f"Video hazir: {out_file} ({os.path.getsize(out_file)} bayt)")
