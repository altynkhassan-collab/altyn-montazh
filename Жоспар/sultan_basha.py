"""Sultan Basha мега акция. python3 Жоспар/sultan_basha.py raskadrovka | render"""
import sys, os, glob, subprocess, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
sys.path.insert(0, ".claude/skills/kreativ-video/scripts")
import kreativ as K
W, H, FPS = 1080, 1920, 30
GOLD, CREAM, DARK, WHITE = (246, 205, 112), (255, 246, 224), (24, 17, 10), (255, 255, 255)
SRC = os.environ.get("SB_SRC", "Бастапқы"); WD = ".kreativ/sultan"
V0 = 1.0            # дауыс файлының басынан кесілетін тыныштық
BODY, TOTAL = 15.9, 19.5
SERIF = ".claude/skills/matin-video/fonts/PTSerifBold.ttf"
def src(k): return glob.glob(f"{SRC}/*{k}*")[0]
# шығыс басталуы, файл, бастапқы сек, жылдамдық, зум басы/соңы, орталық x,y
SEGS = [(0.0, "1833", 0.0, 1.0, 1.0, 1.07, .5, .5),
        (3.1, "1835", 13.6, 1.0, 1.05, 1.0, .5, .5),
        (5.5, "1835", 0.6, 1.2, 1.05, 1.12, .5, .5),
        (9.6, "1835", 6.6, 1.0, 1.12, 1.05, .5, .5),
        (11.75, "1844", 0.2, 1.0, 1.45, 1.6, .55, .12),
        (13.7, "1844", 2.6, 0.8, 1.0, 1.08, .5, .5),
        (BODY, "1833", 4.2, 1.0, 1.05, 1.1, .5, .5)]
CAPS = [(0.1, 2.05, "Қаңтар, ақпан айында"), (2.1, 4.1, "еш жерде болмаған *МЕГА АКЦИЯ🔥*"),
        (4.1, 5.45, "*Sultan Basha*-да!"), (5.5, 7.75, "Той, туған күн иелеріне"),
        (7.75, 9.5, "ерекше *шақырту билеттері*,"), (9.6, 11.72, "қазіргі заманауи *лав стори*"),
        (11.8, 13.75, "және арнайы *тортымыз*"), (13.75, 15.8, "сіздерге *сыйлыққа* беріледі!")]
def fnt(s, w="Black"): return K.F(s, w)
def serif(s): return ImageFont.truetype(SERIF, s)
def layer(): return Image.new("RGBA", (W, H), (0, 0, 0, 0))
def ctext(d, y, t, f, fill, **k): d.text((W / 2, y), t, font=f, fill=fill, anchor="mm", **k)
def put(img, l, a=1, dy=0, sc=1, cy=960):
    if a <= 0: return
    if sc != 1:
        n = l.resize((int(W * sc), int(H * sc)), Image.LANCZOS); l = layer()
        l.paste(n, (int(W / 2 * (1 - sc)), int(cy * (1 - sc))))
    if a < 1: l.putalpha(l.getchannel("A").point(lambda v: int(v * a)))
    img.paste(l, (0, int(dy)), l)
def shadow(l, r=14, k=.75):
    s = Image.new("RGBA", l.size, DARK + (0,)); s.putalpha(l.getchannel("A").filter(ImageFilter.GaussianBlur(r)).point(lambda v: min(255, int(v * k * 1.6))))
    return Image.alpha_composite(s, l)
_c = {}
def memo(k, fn):
    if k not in _c: _c[k] = fn()
    return _c[k].copy()
def icon(kind, s=170):
    q = 4; n = s * q; im = Image.new("RGBA", (n, n), (0, 0, 0, 0)); d = ImageDraw.Draw(im); u = n / 100
    R = lambda *a: [v * u for v in a]
    if kind == "ticket":
        d.rounded_rectangle(R(8, 22, 92, 80), 6 * u, fill=CREAM); d.polygon(R(8, 26, 92, 26, 50, 58), fill=GOLD)
        d.line(R(8, 26, 50, 58, 92, 26), fill=DARK, width=int(2.5 * u)); d.ellipse(R(42, 49, 58, 65), fill=(190, 40, 50))
    if kind == "love":  # видеокамера + жүрек
        d.ellipse(R(12, 10, 40, 38), fill=GOLD); d.ellipse(R(40, 6, 72, 38), fill=GOLD)
        for cx, cy, r0 in ((26, 24, 5), (56, 22, 6)): d.ellipse(R(cx - r0, cy - r0, cx + r0, cy + r0), fill=DARK)
        d.polygon(R(70, 54, 95, 40, 95, 84, 70, 70), fill=GOLD)
        d.rounded_rectangle(R(6, 36, 74, 88), 8 * u, fill=CREAM)
        p = [(40 + 1.25 * 16 * math.sin(t) ** 3, 61 - 1.25 * (13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t))) for t in np.linspace(0, 6.283, 120)]
        d.polygon([(x * u, y * u) for x, y in p], fill=(205, 45, 60))
    if kind == "cake":
        d.rounded_rectangle(R(12, 54, 88, 86), 5 * u, fill=CREAM); d.rounded_rectangle(R(26, 30, 74, 56), 5 * u, fill=CREAM)
        for x in range(12, 88, 13): d.ellipse(R(x, 48, x + 12, 64), fill=GOLD)
        for x in range(26, 74, 12): d.ellipse(R(x, 25, x + 12, 39), fill=GOLD)
        for x in (38, 50, 62): d.line(R(x, 14, x, 27), fill=(205, 45, 60), width=int(3 * u)); d.ellipse(R(x - 2.5, 6, x + 2.5, 14), fill=(255, 170, 50))
        d.rounded_rectangle(R(5, 86, 95, 92), 3 * u, fill=GOLD)
    return im.resize((s, s), Image.LANCZOS)
def fire(s):
    f = ImageFont.truetype("/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf", 109)
    im = Image.new("RGBA", (160, 160), (0, 0, 0, 0)); ImageDraw.Draw(im).text((80, 80), "🔥", font=f, embedded_color=True, anchor="mm")
    im = im.crop(im.getbbox()); return im.resize((int(im.width * s / im.height), s), Image.LANCZOS)
def hook():
    l = layer(); d = ImageDraw.Draw(l)
    ctext(d, 330, "ҚАҢТАР – АҚПАН", fnt(62, "ExtraBold"), WHITE)
    ctext(d, 455, "МЕГА", fnt(190), GOLD)
    f = fnt(178); w = f.getlength("АКЦИЯ"); e = fire(185); x = (W - w - 14 - e.width) / 2
    d.text((x, 620), "АКЦИЯ", font=f, fill=GOLD, anchor="lm"); l = shadow(l, 22)
    l.alpha_composite(e, (int(x + w + 14), 515)); return l
def brand():
    l = layer(); d = ImageDraw.Draw(l)
    ctext(d, 400, "Sultan Basha", serif(150), GOLD); ctext(d, 520, "мейрамханасы", fnt(56, "Bold"), WHITE)
    return shadow(l, 22)
def gift(kind, title, tag):
    l = layer(); d = ImageDraw.Draw(l)
    d.rounded_rectangle((90, 300, 990, 560), 44, fill=DARK + (222,), outline=GOLD + (255,), width=4)
    l.alpha_composite(icon(kind), (130, 345)); f = 62
    while fnt(f).getlength(title) > 600: f -= 2
    d.text((345, 390), title, font=fnt(f), fill=WHITE, anchor="lm")
    tw = fnt(48).getlength(tag); d.rounded_rectangle((345, 442, 345 + tw + 56, 520), 39, fill=GOLD)
    d.text((373, 481), tag, font=fnt(48), fill=DARK, anchor="lm")
    return l
def caption(t):
    em = "🔥" in t; t = t.replace("🔥", "")
    f = fnt(58, "ExtraBold"); words = []; on = False
    for w in t.split():
        if w.startswith("*"): on = True
        words.append((w.replace("*", ""), on))
        if "*" in w[1:]: on = False
    lines, cur = [], []
    for w in words:
        if cur and f.getlength(" ".join(x[0] for x in cur + [w])) > 820: lines.append(cur); cur = []
        cur.append(w)
    lines.append(cur)
    if len(lines) == 2:  # жолдарды тең бөлу
        wd = lambda L: f.getlength(" ".join(x[0] for x in L))
        k = min(range(1, len(words)), key=lambda k: max(wd(words[:k]), wd(words[k:])) + (200 if words[k - 1][1] and words[k][1] else 0))
        lines = [words[:k], words[k:]]
    l = layer(); d = ImageDraw.Draw(l); y0 = 1215 - 74 * (len(lines) - 1)
    mw = max(f.getlength(" ".join(x[0] for x in L)) for L in lines)
    d.rounded_rectangle((W / 2 - mw / 2 - 36, y0 - 52, W / 2 + mw / 2 + 36, 1215 + 52), 28, fill=DARK + (190,))
    for i, L in enumerate(lines):
        x = W / 2 - f.getlength(" ".join(z[0] for z in L)) / 2
        if em and i == len(lines) - 1: x -= 32
        for w, h in L: d.text((x, y0 + 74 * i), w, font=f, fill=GOLD if h else WHITE, anchor="lm"); x += f.getlength(w + " ")
        if em and i == len(lines) - 1: l.alpha_composite(fire(62), (int(x - 6), y0 + 74 * i - 34))
    return l
def end_top():
    l = layer(); d = ImageDraw.Draw(l)
    ctext(d, 290, "Sultan Basha", serif(135), GOLD); f = fnt(84); w = f.getlength("МЕГА АКЦИЯ"); e = fire(92); x = (W - w - 12 - e.width) / 2
    d.text((x, 415), "МЕГА АКЦИЯ", font=f, fill=WHITE, anchor="lm"); l.alpha_composite(e, (int(x + w + 12), 364))
    ctext(d, 492, "ҚАҢТАР – АҚПАН", fnt(42, "ExtraBold"), GOLD); return l
def end_row(i):
    k, t = [("cake", "Торт"), ("ticket", "Шақырту билеттері"), ("love", "Лав стори")][i]
    l = layer(); d = ImageDraw.Draw(l); y = 540 + i * 165
    d.rounded_rectangle((90, y, 990, y + 145), 36, fill=DARK + (215,), outline=GOLD + (255,), width=3)
    l.alpha_composite(icon(k, 110), (120, y + 18)); d.text((260, y + 72), t, font=fnt(40, "ExtraBold"), fill=WHITE, anchor="lm")
    g = "ТЕГІН" if i == 0 else "СЫЙЛЫҚ"; d.text((960, y + 72), g, font=fnt(36), fill=GOLD, anchor="rm")
    return l
def button():
    l = layer(); d = ImageDraw.Draw(l); d.rounded_rectangle((170, 1080, 910, 1220), 70, fill=GOLD)
    ctext(d, 1150, "Күнді брондау", fnt(64), DARK); return l
def grad():
    y = np.linspace(0, 1, H); a = np.clip((.5 - y) / .2, 0, 1) * 135
    g = np.zeros((H, W, 4), np.uint8); g[..., :3] = DARK; g[..., 3] = a[:, None]; return Image.fromarray(g)
def seg_at(t): return [i for i, s in enumerate(SEGS) if t >= s[0] - 1e-6][-1]
def seg_end(i): return SEGS[i + 1][0] if i + 1 < len(SEGS) else TOTAL
def grade(im, i, t):
    s = SEGS[i]; p = (t - s[0]) / (seg_end(i) - s[0]); z = s[4] + (s[5] - s[4]) * p
    cw, ch = W / z, H / z; x, y = (W - cw) * s[6], (H - ch) * s[7]
    im = im.resize((W, H), Image.BICUBIC, box=(x, y, x + cw, y + ch))
    a = np.asarray(im).astype(np.float32) * np.array([1.05, 1.02, .97], np.float32)
    a = np.clip((a - 128) * 1.06 + 131, 0, 255).astype(np.uint8); return Image.fromarray(a)
def compose(im, t):
    i = seg_at(t); im = grade(im, i, t); fl = t - SEGS[i][0]
    if i and fl < .12: im = Image.blend(im, Image.new("RGB", (W, H), CREAM), .45 * (1 - fl / .12))
    def show(key, fn, a, b):
        if a <= t < b:
            p = (t - a) / .3; put(im, memo(key, fn), min(1, p * 1.6, (b - t) / .15), 0, .7 + .3 * K.back(p) if p < 1 else 1, 430)
    if t < BODY:
        put(im, memo("grad", grad))
        if t < 3.05: put(im, memo("hook", hook), 1, 0, 1 + .05 * math.exp(-t * 6), 480)
        show("brand", brand, 3.15, 5.45)
        show("g1", lambda: gift("ticket", "Шақырту билеттері", "СЫЙЛЫҚ"), 7.6, 9.55)
        show("g2", lambda: gift("love", "Лав стори", "СЫЙЛЫҚ"), 9.7, 11.7)
        show("g3", lambda: gift("cake", "Арнайы торт", "ТЕГІН"), 11.85, 15.85)
        show("who", lambda: who(), 5.6, 7.55)
        for a, b, c in CAPS:
            if a <= t < b: put(im, memo(c, lambda: caption(c)), min(1, (t - a) / .1 + .3))
    else:
        e = t - BODY; im = Image.blend(im.filter(ImageFilter.GaussianBlur(10)), Image.new("RGB", (W, H), DARK), .55 * min(1, e / .3 + .3))
        put(im, memo("et", end_top), min(1, e / .3))
        for k in range(3):
            p = K.ease((e - .25 - .2 * k) / .35)
            if p > 0: put(im, memo(f"r{k}", lambda: end_row(k)), p, 60 * (1 - p))
        if e > .9: put(im, memo("btn", button), min(1, (e - .9) / .25), 0, 1 + .025 * math.sin((e - .9) * 6), 1150)
    return im
def who():
    l = layer(); d = ImageDraw.Draw(l)
    ctext(d, 350, "ТОЙ", fnt(120), GOLD); ctext(d, 450, "және", fnt(50, "Bold"), WHITE); ctext(d, 550, "ТУҒАН КҮН", fnt(120), GOLD); ctext(d, 650, "иелеріне", fnt(56, "Bold"), WHITE)
    return shadow(l, 22)
def grab(t):
    s = SEGS[seg_at(t)]
    b = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{s[2] + (t - s[0]) * s[3]:.3f}", "-i", src(s[1]), "-frames:v", "1", "-vf", f"scale={W}:{H}:flags=lanczos", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
    return Image.frombytes("RGB", (W, H), b)
def raskadrovka():
    L = [(1.2, "1. Зал"), (3.6, "2. Атауы"), (6.6, "3. Кімге"), (8.6, "4. Сыйлық 1"), (10.8, "5. Сыйлық 2"), (12.8, "6. Торт тегін"), (15.0, "7. Тағамдар"), (18.6, "8. Соңғы экран")]
    sh = Image.new("RGB", (4 * 480 + 100, 2 * 920 + 30), (250, 246, 238)); d = ImageDraw.Draw(sh)
    for n, (t, c) in enumerate(L):
        x, y = 20 + (n % 4) * 500, 70 + (n // 4) * 930
        sh.paste(compose(grab(t), t).resize((480, 853), Image.LANCZOS), (x, y)); d.text((x, y - 30), f"{c}  ·  {t:.0f} сек", font=fnt(30, "Bold"), fill=DARK, anchor="lm")
    os.makedirs("Раскадровка", exist_ok=True); sh.save("Раскадровка/sultan-basha_раскадровка.jpg", quality=90)
def render_seg(i):
    s, o = SEGS[i], f"{WD}/s{i}.mp4"; f0, f1 = round(s[0] * FPS), round(seg_end(i) * FPS); n = f1 - f0
    D = subprocess.Popen(["ffmpeg", "-v", "error", "-threads", "2", "-ss", str(s[2]), "-i", src(s[1]), "-an", "-vf",
        f"setpts=(PTS-STARTPTS)/{s[3]},fps={FPS},scale={W}:{H}:flags=lanczos", "-frames:v", str(n), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    E = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-c:v", "libx264", "-threads", "2", "-preset", "fast", "-crf", "18", "-pix_fmt", "yuv420p",
        "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", o], stdin=subprocess.PIPE)
    b = None; miss = 0
    for k in range(n):
        x = D.stdout.read(W * H * 3)
        if len(x) == W * H * 3: b = x
        else: miss += 1
        E.stdin.write(compose(Image.frombytes("RGB", (W, H), b), (f0 + k) / FPS).tobytes())
    E.stdin.close(); assert E.wait() == 0; D.wait(); return i, n, miss
def render():
    from concurrent.futures import ProcessPoolExecutor
    os.makedirs(WD, exist_ok=True); os.makedirs("Дайын", exist_ok=True)
    with ProcessPoolExecutor(4) as ex: print("бөлік, кадр, жетпеген:", list(ex.map(render_seg, range(len(SEGS)))))
    open(f"{WD}/l.txt", "w").write("".join(f"file 's{i}.mp4'\n" for i in range(len(SEGS))))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-i", f"{WD}/l.txt", "-ss", str(V0), "-i", src("AUDIO"), "-map", "0:v", "-map", "1:a", "-c:v", "copy",
        "-af", f"highpass=f=70,loudnorm=I=-14:TP=-1.5:LRA=11,afade=t=in:d=0.05,aresample=48000,apad,atrim=0:{TOTAL}", "-c:a", "aac", "-b:a", "192k", "-t", str(TOTAL), "-movflags", "+faststart", "Дайын/sultan-basha_v2.mp4"], check=True)
    global CAPS; CAPS = []
    compose(grab(1.2), 1.2).save("Дайын/sultan-basha_обложка.jpg", quality=94)
if __name__ == "__main__": {"raskadrovka": raskadrovka, "render": render}[sys.argv[1]]()
