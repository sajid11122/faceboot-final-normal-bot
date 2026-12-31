import io, os, requests
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H = 1920, 1080
BASE = os.path.dirname(os.path.abspath(__file__))
PAIR_BG = os.path.join(BASE, "assets", "pair_bg.jpg")

def _font(size, bold=True):
    names = ("arialbd.ttf", "DejaVuSans-Bold.ttf") if bold else ("arial.ttf", "DejaVuSans.ttf")
    for n in names:
        try:
            return ImageFont.truetype(n, size)
        except OSError:
            pass
    return ImageFont.load_default()

def _rounded_square_avatar(url, size, radius):
    try:
        img = Image.open(io.BytesIO(requests.get(url, timeout=15).content)).convert("RGBA")
    except Exception:
        img = Image.new("RGBA", (size, size), (70, 70, 85, 255))
    side = min(img.size)
    img = img.crop(((img.width - side) // 2, (img.height - side) // 2,
                    (img.width + side) // 2, (img.height + side) // 2)).resize((size, size))
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, size - 1, size - 1), radius=radius, fill=255)
    img.putalpha(mask)
    # সাদা premium বর্ডার
    border = size + 16
    out = Image.new("RGBA", (border, border), (0, 0, 0, 0))
    bm = Image.new("L", (border, border), 0)
    ImageDraw.Draw(bm).rounded_rectangle((0, 0, border - 1, border - 1), radius=radius + 8, fill=255)
    out.paste((255, 255, 255, 235), (0, 0), bm)
    out.paste(img, (8, 8), img)
    return out

def _background():
    bg = Image.open(PAIR_BG).convert("RGB")
    scale = max(W / bg.width, H / bg.height)
    bg = bg.resize((int(bg.width * scale), int(bg.height * scale)))
    x, y = (bg.width - W) // 2, (bg.height - H) // 2
    return bg.crop((x, y, x + W, y + H))

def pair_card(boy_url, girl_url, boy_name, girl_name, percent, out_path):
    canvas = _background().convert("RGBA")
    # নিচে ডার্ক গ্রেডিয়েন্ট যাতে লেখা পড়া যায়
    shade = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shade)
    for y in range(H // 2, H):
        a = int(170 * (y - H // 2) / (H // 2))
        sd.line([(0, y), (W, y)], fill=(0, 0, 0, a))
    canvas = Image.alpha_composite(canvas, shade)

    boy = _rounded_square_avatar(boy_url, 300, 60)
    girl = _rounded_square_avatar(girl_url, 300, 60)
    canvas.alpha_composite(boy, (300, 40))
    canvas.alpha_composite(girl, (1290, 120))

    d = ImageDraw.Draw(canvas)
    d.rounded_rectangle((760, 60, 1160, 230), radius=40, fill=(20, 10, 30, 190),
                        outline=(255, 120, 170, 255), width=4)
    d.text((960, 110), f"{percent}%", font=_font(92), fill=(255, 255, 255), anchor="mm")
    d.text((960, 200), "LOVE MATCH", font=_font(30, False), fill=(255, 170, 200), anchor="mm")
    d.text((960, 520), "❤", font=_font(120), fill=(255, 70, 120), anchor="mm")
    d.rounded_rectangle((120, 900, 800, 1000), radius=30, fill=(0, 0, 0, 170))
    d.text((460, 950), boy_name[:20], font=_font(56), fill=(190, 225, 255), anchor="mm")
    d.rounded_rectangle((1120, 900, 1800, 1000), radius=30, fill=(0, 0, 0, 170))
    d.text((1460, 950), girl_name[:20], font=_font(56), fill=(255, 200, 225), anchor="mm")
    canvas.convert("RGB").save(out_path, "PNG")
    return out_path

def ping_frames(stats_fn, frames=12):
    """Animated GIF frames — CPU/RAM bar ধীরে ধীরে নড়ে, premium glass UI।"""
    out = []
    for i in range(frames):
        cpu, ram, lines = stats_fn()
        img = Image.new("RGB", (W, H), (8, 8, 16))
        d = ImageDraw.Draw(img)
        for y in range(H):
            d.line([(0, y), (W, y)], fill=(12 + y // 120, 10, 30 + y // 60))
        glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        gd = ImageDraw.Draw(glow)
        gd.ellipse((1200 + 40 * (i % 4), -200, 2200, 500), fill=(190, 60, 140, 60))
        img = Image.alpha_composite(img.convert("RGBA"), glow.filter(ImageFilter.GaussianBlur(120)))
        d = ImageDraw.Draw(img)
        d.rounded_rectangle((160, 120, 1760, 960), radius=60, fill=(255, 255, 255, 18),
                            outline=(255, 255, 255, 60), width=3)
        d.text((240, 180), "SERVER STATUS", font=_font(72), fill=(255, 255, 255))
        d.text((240, 270), "● LIVE", font=_font(36, False), fill=(120, 255, 170))
        y = 360
        for label, value in lines:
            d.text((240, y), label, font=_font(38, False), fill=(170, 180, 210))
            d.text((700, y), value, font=_font(38), fill=(255, 255, 255))
            y += 62
        for idx, (label, pct) in enumerate((("CPU", cpu), ("RAM", ram))):
            by = 800 + idx * 70
            d.text((240, by), label, font=_font(30, False), fill=(200, 200, 220))
            d.rounded_rectangle((400, by + 6, 1640, by + 36), radius=15, fill=(40, 40, 60))
            fill_w = int(1240 * min(max(pct, 0), 100) / 100)
            d.rounded_rectangle((400, by + 6, 400 + fill_w, by + 36), radius=15,
                                fill=(255, 80, 150) if idx == 0 else (120, 160, 255))
            d.text((1670, by + 20), f"{pct:.0f}%", font=_font(30), fill=(255, 255, 255), anchor="lm")
        out.append(img.convert("RGB"))
    return out

def save_ping_gif(frames, out_path):
    frames[0].save(out_path, save_all=True, append_images=frames[1:],
                   duration=120, loop=0, optimize=True)
    return out_path
