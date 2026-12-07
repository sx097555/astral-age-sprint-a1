#!/usr/bin/env python3
"""Astral Age Sprint — procedural 80s New Age space-magic fantasy pilot.

Everything is generated from scratch with PIL + numpy: nebula skies, chrome
geometry, glowing rune rings and a hooded traveller silhouette. No borrowed
footage, art, music or samples. Output: 40 s vertical video (720x1280, 12 fps)
with a synthesized synth-pad soundtrack, encoded by ffmpeg to video.mp4.
"""
import math
import os
import subprocess
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

W, H = 720, 1280
FPS = 12
SHOT_LEN = 5.0
N_SHOTS = 8
DURATION = N_SHOTS * SHOT_LEN  # 40 s
OUT_DIR = os.path.dirname(os.path.abspath(__file__))

# (top sky, bottom sky, nebula hues, accent) per shot
PALETTES = [
    ((16, 8, 44), (64, 16, 96), [(148, 64, 220), (255, 92, 168), (64, 140, 255)], (255, 190, 120)),   # 1 traveller ridge
    ((8, 24, 60), (24, 8, 56), [(64, 220, 200), (140, 80, 255), (255, 110, 180)], (120, 240, 220)),  # 2 nebula swirl
    ((10, 10, 40), (48, 20, 88), [(200, 200, 230), (120, 90, 220), (255, 120, 140)], (230, 230, 255)), # 3 chrome forms
    ((24, 6, 48), (72, 20, 100), [(255, 190, 80), (170, 80, 255), (255, 120, 120)], (255, 214, 130)),  # 4 rune ring
    ((14, 10, 52), (40, 26, 84), [(90, 200, 255), (150, 90, 255), (255, 130, 170)], (140, 220, 255)),  # 5 chrome canyon
    ((6, 12, 52), (70, 20, 80), [(255, 130, 150), (110, 90, 255), (255, 200, 110)], (255, 150, 170)),  # 6 chrome planet
    ((28, 6, 52), (84, 24, 92), [(255, 170, 90), (220, 90, 220), (255, 110, 110)], (255, 200, 110)),   # 7 rune portal
    ((16, 8, 44), (64, 16, 96), [(148, 64, 220), (255, 92, 168), (64, 140, 255)], (255, 230, 170)),   # 8 traveller returns
]


def nebula_base(seed, pal):
    rng = np.random.default_rng(seed)
    top, bot, hues, _ = pal
    # vertical sky gradient
    t = np.linspace(0, 1, H)[:, None, None]
    top_a = np.array(top, dtype=float)
    bot_a = np.array(bot, dtype=float)
    img = top_a[None, None, :] * (1 - t) + bot_a[None, None, :] * t
    img = np.repeat(img, W, axis=1)
    # soft nebula clouds: low-res noise, blurred, tinted per hue
    small = rng.random((40, 23, len(hues)))
    clouds = np.array(Image.fromarray((small * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC), dtype=float) / 255.0
    clouds = np.array(Image.fromarray((clouds * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(60)), dtype=float) / 255.0
    for k, hue in enumerate(hues):
        wgt = clouds[:, :, k] ** 2.2 * 1.0
        img += wgt[:, :, None] * np.array(hue, dtype=float)[None, None, :]
    # stars
    n = 420
    xs = rng.integers(0, W, n)
    ys = rng.integers(0, H, n)
    br = rng.random(n) ** 2 * 220 + 35
    sz = rng.integers(1, 3, n)
    star_layer = Image.new("RGB", (W, H), (0, 0, 0))
    sd = ImageDraw.Draw(star_layer)
    for x, y, b, s in zip(xs, ys, br, sz):
        c = int(b)
        sd.ellipse([x, y, x + s, y + s], fill=(c, c, min(255, c + 30)))
    img += np.array(star_layer, dtype=float)
    # vignette
    yy, xx = np.mgrid[0:H, 0:W]
    dx = (xx - W / 2) / (W / 2)
    dy = (yy - H / 2) / (H / 2)
    vig = 1 - 0.42 * np.clip(dx ** 2 + dy ** 2 - 0.35, 0, 1)
    img *= vig[:, :, None]
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))


def glow_circle(layer, cx, cy, r, color, blur=18):
    g = Image.new("RGBA", layer.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(g)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=color + (255,))
    g = g.filter(ImageFilter.GaussianBlur(blur))
    layer.alpha_composite(g)


def chrome_poly(draw_img, pts, base=(210, 215, 235)):
    """Fake chrome: vertical banded gradient inside a polygon + bright rim."""
    mask = Image.new("L", draw_img.size, 0)
    md = ImageDraw.Draw(mask)
    md.polygon(pts, fill=255)
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    grad = np.zeros((y1 - y0 + 1, x1 - x0 + 1, 3), dtype=float)
    bands = np.array([base, (90, 95, 130), (245, 245, 255), (120, 125, 165),
                      (235, 235, 250), (70, 75, 110), base], dtype=float)
    pos = np.linspace(0, len(bands) - 1, y1 - y0 + 1)
    for ch in range(3):
        grad[:, :, ch] = np.interp(pos, np.arange(len(bands)), bands[:, ch])[:, None]
    gimg = Image.fromarray(np.clip(grad, 0, 255).astype(np.uint8)).convert("RGBA")
    gimg.putalpha(mask.crop((x0, y0, x1 + 1, y1 + 1)))
    draw_img.alpha_composite(gimg, (x0, y0))
    d = ImageDraw.Draw(draw_img)
    d.line(pts + [pts[0]], fill=(255, 255, 255, 220), width=3)
    d.line(pts + [pts[0]], fill=(160, 200, 255, 120), width=6)


def rune_glyph(d, cx, cy, s, color, rot=0.0):
    """Draw one rune-like glyph (line segments) centred at cx, cy."""
    a = math.radians(rot)
    def pt(x, y):
        xr = x * math.cos(a) - y * math.sin(a)
        yr = x * math.sin(a) + y * math.cos(a)
        return (cx + xr, cy + yr)
    kind = int(abs(hash((round(cx), round(cy)))) % 5)
    segs = {
        0: [((-s, -s), (s, -s)), ((0, -s), (0, s)), ((-s, s), (s, s))],
        1: [((-s, -s), (s, s)), ((s, -s), (-s, s))],
        2: [((-s, s), (0, -s)), ((0, -s), (s, s)), ((-s, 0), (s, 0))],
        3: [((0, -s), (0, s)), ((0, -s), (s, 0)), ((0, 0), (-s, s))],
        4: [((-s, -s), (s, -s)), ((s, -s), (s, s)), ((s, s), (-s, s)), ((-s, s), (-s, -s)), ((0, -s), (0, s))],
    }[kind]
    for p, q in segs:
        d.line([pt(*p), pt(*q)], fill=color, width=4)


def rune_ring(size, seed, color):
    layer = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    glow = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    gd = ImageDraw.Draw(glow)
    c = size // 2
    r = size // 2 - 40
    d.ellipse([c - r, c - r, c + r, c + r], outline=color + (255,), width=5)
    d.ellipse([c - r + 26, c - r + 26, c + r - 26, c + r - 26], outline=color + (170,), width=3)
    n = 12
    for i in range(n):
        ang = 2 * math.pi * i / n
        gx, gy = c + int(r - 13) * math.cos(ang), c + int(r - 13) * math.sin(ang)
        rune_glyph(d, gx, gy, 15, color + (255,), rot=math.degrees(ang) + 90)
        rune_glyph(gd, gx, gy, 15, color + (160,), rot=math.degrees(ang) + 90)
    glow = glow.filter(ImageFilter.GaussianBlur(10))
    layer.alpha_composite(glow)
    return layer


def traveller_layer(scale=1.0, rim=(140, 220, 255)):
    """Hooded traveller silhouette with staff, drawn from scratch."""
    w, h = int(300 * scale), int(560 * scale)
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    cx = w // 2
    # staff
    d.line([(w - 34, 30), (w - 34, h - 40)], fill=(8, 8, 20, 255), width=9)
    # cloak: flared robe
    d.polygon([(cx - 52, 150), (cx + 52, 150), (cx + 88, h - 8), (cx - 88, h - 8)],
              fill=(6, 6, 18, 255))
    # shoulders / arms hint
    d.polygon([(cx - 62, 170), (cx - 30, 150), (cx - 22, 300), (cx - 58, 330)], fill=(6, 6, 18, 255))
    d.polygon([(cx + 62, 170), (cx + 30, 150), (cx + 22, 300), (cx + 58, 330)], fill=(6, 6, 18, 255))
    # hood: pointed cowl, face in shadow
    d.polygon([(cx - 46, 150), (cx, 58), (cx + 46, 150), (cx + 30, 132), (cx, 118), (cx - 30, 132)],
              fill=(6, 6, 18, 255))
    d.ellipse([cx - 30, 96, cx + 30, 156], fill=(2, 2, 8, 255))
    # rim light on the cloak edge
    d.line([(cx + 52, 150), (cx + 88, h - 8)], fill=rim + (200,), width=4)
    d.arc([cx - 46, 58, cx + 46, 150], start=-60, end=60, fill=rim + (200,), width=4)
    layer = layer.filter(ImageFilter.GaussianBlur(1.2))
    # glowing orb on the staff
    glow_circle(layer, w - 34, 34, 26, (255, 210, 130), blur=14)
    d = ImageDraw.Draw(layer)
    d.ellipse([w - 46, 22, w - 22, 46], fill=(255, 240, 200, 255))
    return layer


def ridge_layer(color=(10, 8, 30)):
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    pts = [(0, H), (0, 1080), (150, 1000), (330, 1060), (520, 990), (720, 1050), (720, H)]
    d.polygon(pts, fill=color + (255,))
    return layer


def shot_base(i):
    pal = PALETTES[i]
    img = nebula_base(1000 + i * 77, pal).convert("RGBA")
    accent = pal[3]
    if i == 0:
        # opening: traveller on a ridge under a huge nebula glow
        glow_circle(img, 360, 300, 260, (180, 90, 255), blur=60)
        img.alpha_composite(ridge_layer())
        tv = traveller_layer(1.18)
        img.alpha_composite(tv, (360 - tv.width // 2, 600))
        glow_circle(img, 360, 260, 60, (255, 190, 120), blur=30)
    elif i == 1:
        glow_circle(img, 180, 420, 200, (60, 220, 200), blur=70)
        glow_circle(img, 560, 800, 240, (150, 90, 255), blur=80)
        chrome_poly(img, [(300, 620), (420, 560), (470, 700), (360, 780), (280, 700)])
    elif i == 2:
        chrome_poly(img, [(360, 300), (520, 480), (430, 720), (290, 720), (200, 480)])
        chrome_poly(img, [(140, 760), (230, 700), (260, 820), (170, 880), (110, 800)])
        chrome_poly(img, [(560, 820), (640, 770), (660, 880), (580, 930), (530, 860)])
        glow_circle(img, 360, 520, 90, (200, 210, 255), blur=40)
    elif i == 3:
        ring = rune_ring(620, 3, accent)
        img.alpha_composite(ring, (50, 300))
        glow_circle(img, 360, 610, 120, accent, blur=50)
        tv = traveller_layer(0.72)
        img.alpha_composite(tv, (360 - tv.width // 2, 1020))
    elif i == 4:
        # chrome canyon: tall pillars, traveller walking between them
        for x, wdt, top in [(60, 110, 300), (240, 90, 200), (470, 100, 260), (620, 80, 340)]:
            chrome_poly(img, [(x, 1280), (x, top), (x + wdt, top), (x + wdt, 1280)])
        glow_circle(img, 360, 900, 150, (120, 200, 255), blur=60)
        tv = traveller_layer(0.8)
        img.alpha_composite(tv, (360 - tv.width // 2, 700))
    elif i == 5:
        # chrome planet rising over a glowing horizon
        glow_circle(img, 360, 980, 320, (255, 130, 150), blur=70)
        planet = Image.new("RGBA", (560, 560), (0, 0, 0, 0))
        pd = ImageDraw.Draw(planet)
        pd.ellipse([0, 0, 559, 559], fill=(200, 205, 225, 255))
        for k in range(6):
            y = 60 + k * 80
            pd.arc([20, y - 40, 540, y + 40], start=200, end=340, fill=(120, 125, 160, 255), width=10)
        pd.ellipse([0, 0, 559, 559], outline=(255, 255, 255, 220), width=4)
        img.alpha_composite(planet, (80, 380))
        d = ImageDraw.Draw(img)
        d.ellipse([150, 470, 190, 510], fill=(255, 255, 255, 230))
    elif i == 6:
        # rune portal gate
        ring = rune_ring(760, 6, accent)
        img.alpha_composite(ring, (-20, 240))
        glow_circle(img, 360, 620, 170, accent, blur=60)
        d = ImageDraw.Draw(img)
        d.ellipse([300, 560, 420, 680], fill=(255, 244, 210, 255))
    else:
        # closing: traveller again, facing the bright star, echoing shot 1
        glow_circle(img, 360, 300, 260, (180, 90, 255), blur=60)
        glow_circle(img, 360, 330, 90, (255, 235, 190), blur=30)
        img.alpha_composite(ridge_layer())
        tv = traveller_layer(1.18)
        img.alpha_composite(tv, (360 - tv.width // 2, 600))
        d = ImageDraw.Draw(img)
        d.ellipse([330, 300, 390, 360], fill=(255, 246, 220, 255))
    return img


def render_frame(base, shot, t):
    """t: seconds within the shot. Slow zoom + drift + pulse."""
    z = 1.0 + 0.045 * (t / SHOT_LEN)
    cw, ch = int(W / z), int(H / z)
    x0 = int((W - cw) / 2 + 12 * math.sin(t * 0.4 + shot))
    y0 = int((H - ch) / 2 + 8 * math.cos(t * 0.3 + shot * 2))
    frame = base.crop((x0, y0, x0 + cw, y0 + ch)).resize((W, H), Image.BICUBIC)
    # gentle brightness breathing
    arr = np.asarray(frame).astype(float)
    arr *= 1.0 + 0.05 * math.sin(t * 1.2 + shot)
    frame = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    return frame


def synth_pad(path, seconds=40.0, sr=22050):
    """Original synth-pad chords: detuned sine stacks, slow attack, tremolo."""
    # Am9 - Fmaj7 - Cmaj7 - G6, one chord per 10 s
    chords = [
        [110.0, 164.81, 220.0, 261.63, 329.63],
        [87.31, 174.61, 220.0, 261.63, 329.63],
        [130.81, 164.81, 196.0, 246.94, 329.63],
        [98.0, 146.83, 196.0, 246.94, 329.63],
    ]
    n = int(seconds * sr)
    t = np.arange(n) / sr
    sig = np.zeros(n)
    chord_len = int(10 * sr)
    for ci, freqs in enumerate(chords):
        seg = np.zeros(chord_len)
        tt = np.arange(chord_len) / sr
        for f in freqs:
            for det in (-0.15, 0.0, 0.15):
                ff = f * (2 ** (det / 1200))
                seg += np.sin(2 * np.pi * ff * tt) * 0.16
            seg += np.sin(2 * np.pi * f * 2 * tt) * 0.03
        # slow attack / release envelope + tremolo
        env = np.minimum(1.0, tt / 2.5) * np.minimum(1.0, (10 - tt) / 2.5 + 0.001)
        env = np.clip(env, 0, 1)
        trem = 0.85 + 0.15 * np.sin(2 * np.pi * 0.12 * tt + ci)
        sig[ci * chord_len:(ci + 1) * chord_len] += seg * env * trem
    # simple echo for space
    echo = np.zeros(n)
    for delay_ms, gain in ((320, 0.28), (640, 0.14)):
        d = int(delay_ms / 1000 * sr)
        echo[d:] += sig[:-d] * gain
    sig = sig + echo
    sig = sig / (np.max(np.abs(sig)) + 1e-9) * 0.8
    pcm = (sig * 32767).astype(np.int16)
    with wave.open(path, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())


def main():
    bases = [shot_base(i) for i in range(N_SHOTS)]
    wav_path = os.path.join(OUT_DIR, "pad.wav")
    synth_pad(wav_path, DURATION)
    tmp_mp4 = os.path.join(OUT_DIR, "video_nosound.mp4")
    cmd = [
        "ffmpeg", "-v", "error", "-y",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
        "-r", str(FPS), "-i", "-",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "22",
        "-preset", "medium", "-movflags", "+faststart", tmp_mp4,
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    total = int(DURATION * FPS)
    for f in range(total):
        shot = min(N_SHOTS - 1, int(f / (SHOT_LEN * FPS)))
        t = (f - shot * SHOT_LEN * FPS) / FPS
        frame = render_frame(bases[shot], shot, t)
        proc.stdin.write(frame.convert("RGB").tobytes())
        if f % 120 == 0:
            print(f"frame {f}/{total}", flush=True)
    proc.stdin.close()
    proc.wait()
    if proc.returncode != 0:
        raise RuntimeError("ffmpeg video encode failed")
    out_mp4 = os.path.join(OUT_DIR, "video.mp4")
    subprocess.run([
        "ffmpeg", "-v", "error", "-y", "-i", tmp_mp4, "-i", wav_path,
        "-c:v", "copy", "-c:a", "aac", "-b:a", "128k", "-shortest", out_mp4,
    ], check=True)
    os.remove(tmp_mp4)
    os.remove(wav_path)
    print("wrote", out_mp4)


if __name__ == "__main__":
    main()
