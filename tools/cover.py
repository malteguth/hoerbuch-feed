"""Make a square episode cover (JPG, 1400x1400) for Spotify/Apple.
usage: python3 -I tools/cover.py OUT.jpg --number N --title T [--desc D] [--motif M] [--style vorlage|rahmen|vollbild] [--art ART.png]
Styles:
  vorlage  - no AI: brand gradient, gold waveform, big number + title (free, always works)
  rahmen   - AI illustration (Gemini 2.5 Flash Image) with a brand band: show name, number, title
  vollbild - AI illustration full bleed, only a small number badge + show name
--motif: what the picture should show (English works best). Default: Gemini 3 Flash invents one from title + description.
--art: reuse an existing illustration instead of calling the API.
If the image API fails, rahmen/vollbild fall back to vorlage so a release never blocks.
Env: GOOGLE_GEMINI_API_KEY. CA bundle ~/.ccr/ca-bundle.crt if present.
"""
import argparse, base64, io, json, math, os, ssl, sys, time, urllib.request
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(HERE, "fonts")
SERIF = os.path.join(FONTS, "DejaVuSerif-Bold.ttf")
SANS = os.path.join(FONTS, "Inter-SemiBold.otf")
SHOW = "Wissen auf die Ohren"
NAVY_TOP, NAVY_BOT = (18, 24, 58), (37, 50, 102)
GOLD, CREAM = (245, 186, 87), (250, 246, 236)
S = 1400  # output size (Spotify/Apple: 1400-3000 px, square)
MODEL = "gemini-2.5-flash-image"
TEXT_MODEL = "gemini-3-flash-preview"  # only for the automatic motif; a failure falls back to a generic motif
STYLE_PROMPT = ("Square editorial illustration for a German science podcast episode. "
                "Subject: {motif}. Style: modern flat vector illustration with soft grain, "
                "deep navy blue and midnight background with warm golden-amber highlights and a few cream accents, "
                "one clear central subject, simple bold shapes, lots of breathing room, readable as a small thumbnail. "
                "Absolutely no text, no letters, no numbers, no logos, no watermarks.")


def font(path, size):
    try:
        return ImageFont.truetype(path, size)
    except OSError:
        return ImageFont.load_default(size)


def gradient(size=S):
    img = Image.new("RGB", (size, size))
    d = ImageDraw.Draw(img)
    for y in range(size):
        t = y / (size - 1)
        d.line([(0, y), (size, y)], fill=tuple(int(a + (b - a) * t) for a, b in zip(NAVY_TOP, NAVY_BOT)))
    return img


def wrap(draw, text, fnt, width):
    words, lines, cur = text.split(), [], ""
    for w in words:
        test = (cur + " " + w).strip()
        if draw.textlength(test, font=fnt) <= width or not cur:
            cur = test
        else:
            lines.append(cur); cur = w
    if cur: lines.append(cur)
    return lines


def fit_title(draw, text, width, max_lines, start, minimum, path=SERIF):
    size = start
    while size > minimum:
        f = font(path, size)
        lines = wrap(draw, text, f, width)
        if len(lines) <= max_lines and all(draw.textlength(l, font=f) <= width for l in lines):
            return f, lines
        size -= 4
    f = font(path, minimum)
    return f, wrap(draw, text, f, width)


def waveform(draw, y, x0, x1, amp, seed, color=GOLD):
    n = 41
    step = (x1 - x0) / (n - 1)
    bw = max(6, int(step * 0.5))
    for i in range(n):
        t = i / (n - 1)
        env = math.sin(math.pi * t) ** 1.5
        h = amp * (0.15 + 0.85 * env * abs(math.sin(seed * 1.7 + i * 0.55) * 0.6 + math.sin(seed + i * 0.23) * 0.4))
        x = x0 + i * step
        draw.rounded_rectangle([x - bw / 2, y - h, x + bw / 2, y + h], radius=bw / 2, fill=color)


def style_vorlage(n, title):
    img = gradient()
    d = ImageDraw.Draw(img)
    m = 110
    d.text((m, m), SHOW.upper(), font=font(SANS, 44), fill=GOLD)
    nf = font(SERIF, 330)
    d.text((m - 12, m + 60), f"#{n}", font=nf, fill=(*GOLD,))
    waveform(d, 760, m, S - m, 90, n)
    f, lines = fit_title(d, title, S - 2 * m, 4, 120, 64)
    lh = int(f.size * 1.15)
    y = S - m - lh * len(lines) + int(f.size * 0.15)
    for l in lines:
        d.text((m, y), l, font=f, fill=CREAM); y += lh
    return img


def gemini(model, body):
    key = os.environ.get("GOOGLE_GEMINI_API_KEY")
    if not key:
        raise RuntimeError("GOOGLE_GEMINI_API_KEY not set")
    cab = os.path.expanduser("~/.ccr/ca-bundle.crt")
    ctx = ssl.create_default_context(cafile=cab) if os.path.exists(cab) else ssl.create_default_context()
    url = f"https://aiplatform.googleapis.com/v1/publishers/google/models/{model}:generateContent"
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={"Content-Type": "application/json", "X-Goog-Api-Key": key})
    last = None
    for attempt in range(3):
        try:
            return json.load(urllib.request.urlopen(req, context=ctx, timeout=180))["candidates"][0]["content"]["parts"]
        except Exception as e:
            last = e.read().decode()[:300] if hasattr(e, "read") else str(e)
        print(f"{model} retry {attempt}: {last}", file=sys.stderr); time.sleep(8 * (attempt + 1))
    raise RuntimeError(last)


def auto_motif(title, desc):
    """Let a cheap text model pick one visual metaphor (English, no text in image)."""
    q = ("Invent the picture for a podcast episode cover. Episode (German): " + title + ". " + desc +
         "\nAnswer with ONE English sentence describing a single, simple, striking visual metaphor or scene "
         "(one central subject, no words, signs, labels, diagrams or charts). Only the sentence.")
    parts = gemini(TEXT_MODEL, {"contents": [{"role": "user", "parts": [{"text": q}]}],
                                   "generationConfig": {"temperature": 1.0}})
    return "".join(p.get("text", "") for p in parts).strip()


def gen_art(motif):
    body = {"contents": [{"role": "user", "parts": [{"text": STYLE_PROMPT.format(motif=motif)}]}],
            "generationConfig": {"responseModalities": ["IMAGE"], "imageConfig": {"aspectRatio": "1:1"}}}
    for part in gemini(MODEL, body):
        if "inlineData" in part:
            return Image.open(io.BytesIO(base64.b64decode(part["inlineData"]["data"]))).convert("RGB")
    raise RuntimeError("no image in response")


def square(art):
    w, h = art.size; s = min(w, h)
    art = art.crop(((w - s) // 2, (h - s) // 2, (w - s) // 2 + s, (h - s) // 2 + s))
    return art.resize((S, S), Image.LANCZOS)


def style_rahmen(n, title, art):
    img = square(art)
    band_h = 430
    # soft fade from picture into navy band
    fade = Image.new("L", (S, band_h + 160))
    fd = ImageDraw.Draw(fade)
    for y in range(160):
        fd.line([(0, y), (S, y)], fill=int(235 * (y / 160) ** 1.2))
    fd.rectangle([0, 160, S, band_h + 160], fill=242)
    img.paste(Image.new("RGB", (S, band_h + 160), NAVY_TOP), (0, S - band_h - 160), fade)
    d = ImageDraw.Draw(img)
    m = 90
    lab = font(SANS, 40)
    d.text((m, S - band_h + 20), f"{SHOW.upper()}  ·  FOLGE {n}", font=lab, fill=GOLD)
    f, lines = fit_title(d, title, S - 2 * m, 3, 96, 56)
    lh = int(f.size * 1.15)
    y = S - band_h + 90 + max(0, (band_h - 160 - lh * len(lines)) // 2)
    for l in lines:
        d.text((m, y), l, font=f, fill=CREAM); y += lh
    return img


def style_vollbild(n, title, art):
    img = square(art)
    d = ImageDraw.Draw(img, "RGBA")
    m = 70
    # number badge
    r = 105
    d.ellipse([m, m, m + 2 * r, m + 2 * r], fill=(*NAVY_TOP, 225), outline=GOLD, width=6)
    nf = font(SERIF, 110 if n < 100 else 84)
    t = str(n)
    tw = d.textlength(t, font=nf)
    bb = d.textbbox((0, 0), t, font=nf)
    d.text((m + r - tw / 2, m + r - (bb[1] + bb[3]) / 2), t, font=nf, fill=GOLD)
    # show name pill bottom
    lab = font(SANS, 40)
    txt = SHOW.upper()
    tw = d.textlength(txt, font=lab)
    x0, y0 = (S - tw) / 2 - 36, S - m - 84
    d.rounded_rectangle([x0, y0, x0 + tw + 72, y0 + 84], radius=42, fill=(*NAVY_TOP, 215))
    d.text((x0 + 36, y0 + 18), txt, font=lab, fill=CREAM)
    return img


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--number", type=int, required=True)
    ap.add_argument("--title", required=True)
    ap.add_argument("--desc", default="")
    ap.add_argument("--motif")
    ap.add_argument("--style", default="rahmen", choices=["vorlage", "rahmen", "vollbild"])
    ap.add_argument("--art", help="existing illustration to reuse")
    ap.add_argument("--save-art", help="also save the raw illustration here")
    a = ap.parse_args()
    if a.style == "vorlage":
        img = style_vorlage(a.number, a.title)
    else:
        try:
            if a.art:
                art = Image.open(a.art).convert("RGB")
            else:
                motif = a.motif
                if not motif:
                    try: motif = auto_motif(a.title, a.desc)
                    except Exception as e: print(f"auto motif failed ({e})", file=sys.stderr)
                    motif = motif or f"a single symbolic object representing '{a.title}'"
                print(f"motif: {motif}", file=sys.stderr)
                art = gen_art(motif)
                if a.save_art: art.save(a.save_art)
            img = (style_rahmen if a.style == "rahmen" else style_vollbild)(a.number, a.title, art)
        except Exception as e:
            print(f"image generation failed ({e}), falling back to vorlage", file=sys.stderr)
            img = style_vorlage(a.number, a.title)
    img.convert("RGB").save(a.out, "JPEG", quality=88, optimize=True, progressive=True)
    print(f"cover: {a.out}")


if __name__ == "__main__":
    main()
