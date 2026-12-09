"""bej.py — «беж-бордо» стилі: беж фон, бордо мәтін, пунктир рамка + курсор, айналатын пунктир шеңбердегі иконкалар,
бордо толқын, жүгірме жол, телефон-чат, баға карточкалары. Субтитр жоқ — әр сахнада үлкен кинетикалық жазу.

Жоспарда: "look": "bej", дауыс — дайын файл: "voice": {"engine": "file", "file": "Бастапқы/x.mp3"}.
  python3 bej.py voice Мәтін/x.json   # дауыстағы үзілістерге қарап сахна уақыты (Whisper қажет емес)
  сосын matin.py raskadrovka / render.
Сахна: kind (hook|say|cta), text (дауыстағы мәтін), band (bool), els: [{type, d, ...}]
  d — пайда болу уақыты (сахна сөзінің 0..1 бөлігі)
  type: small{t,y} | big{t,y,px,box} | icon{name,y,size} | glyph{t,y,size} | heart{y} | marquee{rows,y}
        | chat{y,name,msg} | prices{y,items:[{title,rows}]} | button{t,y} | phone{t,y} | arrow{y}
"""
import json
import math
import os
import subprocess
import sys
import wave

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "montazh-kz", "scripts"))
sys.path.insert(0, HERE)
import montazh as M  # noqa: E402
import altyn  # noqa: E402

W, H = M.W, M.H
BG, BG2 = (234, 224, 211), (247, 241, 233)
BURG, BURG_D, TAN, INK = (122, 22, 40), (92, 16, 30), (176, 128, 96), (58, 22, 28)
WHITE = (255, 252, 248)
_F = {}


def font(px, weight=800):
    key = (px, weight)
    if key not in _F:
        f = ImageFont.truetype(M.FONT, px)
        try:
            f.set_variation_by_axes([weight])
        except Exception:
            pass
        _F[key] = f
    return _F[key]


def ease(x):
    return M.ease(M.clamp(x, 0, 1))


def text_img(t, px, weight=800, fill=BURG, maxw=880):
    while px > 30 and font(px, weight).getlength(t) > maxw:
        px -= 4
    f = font(px, weight)
    bb = f.getbbox(t)
    im = Image.new("RGBA", (int(bb[2] - bb[0]) + 8, int(px * 1.3)), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((4 - bb[0], int(px * 0.08)), t, font=f, fill=fill + (255,))
    return im


def dashed_rect(d, box, col, dash=10, gap=7, w=3):
    x0, y0, x1, y1 = box
    for (a, b) in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        n = 0.0
        while n < L:
            e = min(L, n + dash)
            p = (a[0] + (b[0] - a[0]) * n / L, a[1] + (b[1] - a[1]) * n / L)
            q = (a[0] + (b[0] - a[0]) * e / L, a[1] + (b[1] - a[1]) * e / L)
            d.line([p, q], fill=col, width=w)
            n += dash + gap
    for (x, y) in ((x0, y0), (x1, y0), (x0, y1), (x1, y1)):
        d.rectangle([x - 6, y - 6, x + 6, y + 6], fill=WHITE + (255,), outline=col, width=2)


def cursor(d, x, y, s=1.0):
    pts = [(0, 0), (0, 34), (9, 26), (16, 42), (22, 39), (15, 24), (27, 24)]
    pts = [(x + px * s, y + py * s) for px, py in pts]
    d.polygon(pts, fill=(20, 12, 14, 255), outline=(255, 255, 255, 255))


def blob_img(seed, R=190, col=BURG_D):
    rng = np.random.default_rng(seed)
    n = 4 + int(rng.integers(0, 2))
    ph = rng.random() * 6
    pts = []
    for k in range(240):
        a = 2 * math.pi * k / 240
        r = R * (0.42 + 0.58 * abs(math.cos(n / 2 * a + ph)) ** 1.8) * (0.9 + 0.1 * math.sin(3 * a + ph * 2))
        pts.append((R * 1.1 + r * math.cos(a), R * 1.1 + r * math.sin(a)))
    S = int(R * 2.2)
    im = Image.new("RGBA", (S * 2, S * 2), (0, 0, 0, 0))
    ImageDraw.Draw(im).polygon([(x * 2, y * 2) for x, y in pts], fill=col + (255,))
    return im.resize((S, S), Image.LANCZOS).filter(ImageFilter.GaussianBlur(1.2))


def strokes_img(name, size, prog, col=BURG, lw=None):
    S = altyn.icon_strokes(name)
    lw = lw or max(5, size // 45)
    lay = np.zeros((size, size, 4), np.uint8)
    lens = [np.sum(np.linalg.norm(np.diff(p, axis=0), axis=1)) for p, _, _ in S]
    budget = sum(lens) * min(1.0, prog)
    pad = size * 0.06
    for (pts, c, wsc), L in zip(S, lens):
        if budget <= 0:
            break
        q = pts * (size - 2 * pad) + pad
        if budget < L:
            cum = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))])
            k = max(1, min(int(np.searchsorted(cum, budget)), len(pts) - 1))
            u = (budget - cum[k - 1]) / max(1e-9, cum[k] - cum[k - 1])
            q = np.concatenate([q[:k], (q[k - 1] + (q[k] - q[k - 1]) * u)[None]])
        budget -= L
        cc = (200, 45, 60) if c == "r" else col
        cv2.polylines(lay, [np.round(q * 4).astype(np.int32)], False, cc[::-1] + (255,), max(2, int(lw * wsc)),
                      cv2.LINE_AA, shift=2)
    rgba = cv2.cvtColor(lay, cv2.COLOR_BGRA2RGBA)
    return Image.fromarray(rgba)


def dashed_circle(size, r, rot, col=BURG, n=36):
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c = size / 2
    for k in range(n):
        a0 = rot + k * 360 / n
        d.arc([c - r, c - r, c + r, c + r], a0, a0 + 360 / n * 0.55, fill=col + (220,), width=3)
    return im


def heart_img(s, col=BURG):
    im = Image.new("RGBA", (s * 2, s * 2), (0, 0, 0, 0))
    pts = []
    for k in range(200):
        t = 2 * math.pi * k / 200
        x = 16 * math.sin(t) ** 3
        y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        pts.append((s + x * s / 17, s - y * s / 17 - s * 0.05))
    ImageDraw.Draw(im).polygon(pts, fill=col + (255,))
    return im


def phone_img(name, msg, show_msg, typing_t):
    w, h = 470, 900
    im = Image.new("RGBA", (w + 60, h + 60), (0, 0, 0, 0))
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([40, 44, 40 + w, 44 + h], 70, fill=(60, 30, 30, 90))
    im = Image.alpha_composite(im, sh.filter(ImageFilter.GaussianBlur(16)))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([30, 30, 30 + w, 30 + h], 70, fill=(24, 18, 20, 255))
    d.rounded_rectangle([44, 44, 16 + w, 16 + h], 58, fill=(250, 247, 243, 255))
    d.rounded_rectangle([30 + w / 2 - 70, 58, 30 + w / 2 + 70, 92], 17, fill=(24, 18, 20, 255))
    d.ellipse([74, 120, 134, 180], fill=BURG + (255,))
    d.text((92, 128), "Ж", font=font(36, 800), fill=WHITE + (255,))
    d.text((148, 122), name, font=font(25, 800), fill=INK + (255,))
    d.text((148, 154), "онлайн", font=font(21, 500), fill=(120, 150, 120, 255))
    d.line([(44, 200), (16 + w, 200)], fill=(225, 215, 205, 255), width=2)
    if show_msg:
        f = font(27, 600)
        words, lines, cur = msg.split(), [], ""
        for wd in words:
            if f.getlength((cur + " " + wd).strip()) > 300:
                lines.append(cur)
                cur = wd
            else:
                cur = (cur + " " + wd).strip()
        lines.append(cur)
        bh = 40 * len(lines) + 56
        x1, y0 = 16 + w - 22, 240
        x0 = x1 - 350
        d.rounded_rectangle([x0, y0, x1, y0 + bh], 26, fill=BURG + (255,))
        for i, ln in enumerate(lines):
            d.text((x0 + 24, y0 + 18 + i * 40), ln, font=f, fill=WHITE + (255,))
        d.text((x1 - 64, y0 + bh - 34), "✓✓", font=font(20, 700), fill=(240, 200, 200, 255))
    elif typing_t is not None:
        x1, y0 = 16 + w - 22, 240
        d.rounded_rectangle([x1 - 130, y0, x1, y0 + 66], 30, fill=BURG + (255,))
        for k in range(3):
            b = 0.5 + 0.5 * math.sin(typing_t * 9 - k * 1.1)
            d.ellipse([x1 - 104 + k * 30 - 7, y0 + 33 - 7 - b * 6, x1 - 104 + k * 30 + 7, y0 + 33 + 7 - b * 6],
                      fill=(255, 230, 230, 255))
    d.rounded_rectangle([64, h - 40, w - 4, h - 4], 18, fill=(238, 232, 225, 255))
    d.text((84, h - 34), "Хабарлама...", font=font(22, 500), fill=(150, 140, 135, 255))
    return im


def price_card(title, rows):
    cw, rh = 740, 88
    ch = 112 + rh * len(rows) + 20
    im = Image.new("RGBA", (cw + 60, ch + 60), (0, 0, 0, 0))
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([30, 36, 30 + cw, 36 + ch], 34, fill=(90, 30, 30, 70))
    im = Image.alpha_composite(im, sh.filter(ImageFilter.GaussianBlur(14)))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([30, 30, 30 + cw, 30 + ch], 34, fill=WHITE + (255,), outline=BURG + (255,), width=4)
    f = font(54, 900)
    tw = f.getlength(title)
    d.text((30 + (cw - tw) / 2, 50), title, font=f, fill=BURG + (255,))
    d.line([(30 + cw / 2 - 80, 128), (30 + cw / 2 + 80, 128)], fill=TAN + (255,), width=3)
    y = 148
    for who, price in rows:
        d.text((76, y + 8), who, font=font(48, 600), fill=INK + (255,))
        fp = font(62, 900)
        d.text((30 + cw - 46 - fp.getlength(price), y), price, font=fp, fill=BURG + (255,))
        y += rh
    return im


def button_img(t):
    f = font(60, 900)
    tw = f.getlength(t)
    bw, bh = int(tw + 130), 124
    im = Image.new("RGBA", (bw + 80, bh + 80), (0, 0, 0, 0))
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([40, 48, 40 + bw, 48 + bh], 62, fill=BURG + (130,))
    im = Image.alpha_composite(im, sh.filter(ImageFilter.GaussianBlur(18)))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([40, 40, 40 + bw, 40 + bh], 62, fill=BURG + (255,))
    d.text((40 + (bw - tw) / 2, 40 + (bh - 75) / 2), t, font=f, fill=WHITE + (255,))
    return im


class Renderer:
    def __init__(self, plan, tl):
        self.plan, self.tl = plan, tl
        self.scenes = []
        for sc, t in zip(plan["scenes"], tl["scenes"]):
            self.scenes.append({"sc": sc, "tl": t, "cache": {}})
        gy, gx = np.mgrid[0:H, 0:W].astype(np.float32)
        d = np.sqrt(((gx - W / 2) / (W * 0.48)) ** 2 + ((gy - H * 0.47) / (H * 0.42)) ** 2)
        k = np.clip(1.15 - d, 0, 1)[:, :, None] ** 1.3
        self.base = (np.array(BG, np.float32) * (1 - k) + np.array(BG2, np.float32) * k)
        rng = np.random.default_rng(3)
        self.base = np.clip(self.base + rng.standard_normal((H, W, 1)) * 2.2, 0, 255).astype(np.uint8)
        self.blobs = [(blob_img(1, 170), -40, 190, 0.18), (blob_img(2, 150), W + 10, 330, -0.14),
                      (blob_img(3, 160), 30, H - 230, -0.12), (blob_img(4, 190), W - 30, H - 360, 0.16)]
        self.wm = text_img(plan.get("watermark", ""), 24, 600, TAN) if plan.get("watermark") else None

    # ---- көмекші
    def paste(self, fr, im, cx, cy, alpha=1.0, scale=1.0, blur=0.0, rot=0.0):
        if alpha <= 0.01:
            return
        if abs(scale - 1) > 0.005:
            im = im.resize((max(1, int(im.width * scale)), max(1, int(im.height * scale))), Image.BILINEAR)
        if abs(rot) > 0.05:
            im = im.rotate(rot, Image.BICUBIC, expand=True)
        if blur > 0.4:
            im = im.filter(ImageFilter.GaussianBlur(blur))
        if alpha < 0.999:
            a = im.split()[3].point(lambda v: int(v * alpha))
            im = im.copy()
            im.putalpha(a)
        fr.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2)))

    def cached(self, s, key, fn):
        if key not in s["cache"]:
            s["cache"][key] = fn()
        return s["cache"][key]

    def band(self, fr, t, st, alpha):
        p = ease((t - st + 0.1) / 0.55)
        off = (1 - p) * -W * 1.2
        pts_t, pts_b = [], []
        for x in range(-40, W + 41, 20):
            yt = 760 + 70 * math.sin(x / 260 + t * 0.6) - x * 0.12
            yb = 1180 + 60 * math.sin(x / 300 + 1.5 + t * 0.5) - x * 0.12
            pts_t.append((x + off, yt))
            pts_b.append((x + off, yb))
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(lay).polygon(pts_t + pts_b[::-1], fill=BURG_D + (int(255 * alpha),))
        fr.alpha_composite(lay)

    def el_time(self, s, e):
        st, se = s["tl"]["s"], s["tl"]["speech_e"]
        return st + 0.1 + e.get("d", 0) * max(0.5, se - st - 0.2)

    # ---- кадр
    def frame(self, t):
        fr = Image.fromarray(self.base).convert("RGBA")
        for k, (im, x, y, sp) in enumerate(self.blobs):
            self.paste(fr, im, x + 10 * math.sin(t * 0.5 + k), y + 12 * math.cos(t * 0.4 + k * 2), 1.0,
                       rot=math.degrees(sp * t) + k * 40)
        cur = None
        for s in self.scenes:
            if s["tl"]["s"] - 0.15 <= t:
                cur = s
        if cur is None:
            cur = self.scenes[0]
        s = cur
        sc, st, en = s["sc"], s["tl"]["s"], s["tl"]["e"]
        last = s is self.scenes[-1]
        fout = 1.0 if last else 1 - ease((t - en + 0.1) / 0.22)
        if sc.get("band"):
            self.band(fr, t, st, fout)
        for i, e in enumerate(sc.get("els", [])):
            te = self.el_time(s, e)
            if t < te - (0.45 if e.get("box") else 0):
                continue
            self.draw_el(fr, s, i, e, t, te, fout)
        if self.wm:
            self.paste(fr, self.wm, 70 + self.wm.width / 2, 1545, 0.8)
        out = cv2.cvtColor(np.asarray(fr.convert("RGB")), cv2.COLOR_RGB2BGR)
        return self.fx(out, t)

    def draw_el(self, fr, s, i, e, t, te, fout):
        ty = e["type"]
        u = t - te
        a_in = ease(u / 0.35)
        al = a_in * fout
        rise = (1 - a_in) * 34
        blur = (1 - a_in) * 10
        on_band = s["sc"].get("band") and e.get("on_band")
        col = WHITE if on_band else (INK if e.get("ink") else BURG)
        if ty in ("small", "big"):
            px = e.get("px", 50 if ty == "small" else 118)
            im = self.cached(s, ("t", i), lambda: text_img(e["t"], px, 600 if ty == "small" else 900, col,
                                                           e.get("maxw", 880)))
            cx = e.get("x", W / 2)
            if e.get("box"):
                bx = (cx - im.width / 2 - 22, e["y"] - im.height / 2 - 12, cx + im.width / 2 + 22, e["y"] + im.height / 2 + 12)
                g = ease((u + 0.45) / 0.4)
                lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
                dd = ImageDraw.Draw(lay)
                x1 = bx[0] + (bx[2] - bx[0]) * g
                y1 = bx[1] + (bx[3] - bx[1]) * g
                if g > 0.02:
                    dashed_rect(dd, (bx[0], bx[1], x1, y1), (40, 24, 26, int(230 * fout)))
                if u < 0.9:
                    cursor(dd, x1 - 4, y1 - 4)
                fr.alpha_composite(lay)
                if u < 0:
                    return
            pk = 1 + 0.06 * math.exp(-max(0, u) * 7) if ty == "big" else 1.0
            self.paste(fr, im, cx, e["y"] + rise, al, pk, blur)
        elif ty == "icon":
            size = e.get("size", 380)
            ring = dashed_circle(size + 120, size / 2 + 40, t * 25, col)
            fl = 8 * math.sin(t * 2)
            self.paste(fr, ring, W / 2, e["y"] + fl, al * 0.9, 0.8 + 0.2 * a_in)
            p = M.clamp(u / 1.2, 0, 1)
            im = strokes_img(e["name"], size, p, col) if p < 1 else self.cached(
                s, ("ic", i), lambda: strokes_img(e["name"], size, 1.0, col))
            self.paste(fr, im, W / 2, e["y"] + fl, al)
        elif ty == "glyph":
            size = e.get("size", 300)
            ring = dashed_circle(size + 120, size / 2 + 30, -t * 30, col)
            self.paste(fr, ring, W / 2, e["y"], al * 0.9, 0.8 + 0.2 * a_in)
            im = self.cached(s, ("g", i), lambda: text_img(e["t"], int(size * 0.8), 900, col))
            wob = 6 * math.sin(t * 3)
            self.paste(fr, im, W / 2, e["y"] + rise, al, 0.6 + 0.4 * ease(u / 0.4), rot=wob)
        elif ty == "heart":
            im = self.cached(s, ("h", i), lambda: heart_img(e.get("size", 70), col))
            beat = 1 + 0.12 * max(0, math.sin(t * 6)) ** 8
            self.paste(fr, im, W / 2, e["y"], al, (0.3 + 0.7 * ease(u / 0.3)) * beat)
        elif ty == "marquee":
            for k, row in enumerate(e["rows"]):
                im = self.cached(s, ("m", i, k), lambda row=row, k=k: text_img(
                    (row + "  ·  ") * 4, 92, 900, BURG if k == 0 else TAN, 99999))
                sp = 260 * (1 if k == 0 else -1)
                period = im.width / 4
                x = (-(u * sp) % period) - period
                self.paste(fr, im, x + im.width / 2, e["y"] + k * 120, al)
        elif ty == "chat":
            show = u > 1.0
            key = ("chat", show, int(u * 15) if not show else 0)
            im = self.cached(s, key, lambda: phone_img(e.get("name", ""), e["msg"], show, u if not show else None))
            self.paste(fr, im, W / 2, e["y"] + rise * 3 + 8 * math.sin(t * 1.6), al, 0.82, rot=-6 + 2 * math.sin(t * 0.8))
        elif ty == "prices":
            for k, it in enumerate(e["items"]):
                tk = te + it.get("d", k * 0.45) * max(0.5, s["tl"]["speech_e"] - s["tl"]["s"])
                if t < tk:
                    continue
                uk = t - tk
                im = self.cached(s, ("p", i, k), lambda it=it: price_card(it["title"], it["rows"]))
                bn = 1 + 0.07 * math.exp(-uk * 6) * math.cos(uk * 14)
                ak = ease(uk / 0.3)
                self.paste(fr, im, W / 2 - 10, e["y"] + k * e.get("gap", 380) + (1 - ak) * 40, ak * fout, bn)
        elif ty == "button":
            im = self.cached(s, ("b", i), lambda: button_img(e["t"]))
            pulse = 1 + 0.04 * math.sin(u * 5.5)
            self.paste(fr, im, W / 2, e["y"], al, (0.6 + 0.4 * ease(u / 0.35)) * pulse)
        elif ty == "phone":
            im = self.cached(s, ("ph", i), lambda: text_img(e["t"], e.get("px", 76), 900, INK))
            self.paste(fr, im, W / 2, e["y"] + rise, al, 1.0, blur)
        elif ty == "arrow":
            lay = Image.new("RGBA", (120, 150), (0, 0, 0, 0))
            dd = ImageDraw.Draw(lay)
            dd.line([(60, 10), (60, 130)], fill=BURG + (255,), width=10)
            dd.line([(25, 95), (60, 132), (95, 95)], fill=BURG + (255,), width=10, joint="curve")
            self.paste(fr, lay, W / 2, e["y"] + abs(math.sin(u * 4)) * 22, al)

    def fx(self, fr, t):
        s0 = self.scenes[0]
        hits = [0.0]
        for e in s0["sc"].get("els", []):
            if e.get("hit"):
                hits.append(self.el_time(s0, e))
        for t0 in hits:
            d = t - t0
            if 0 <= d < 0.5:
                f = 0.45 * math.exp(-d * 9)
                fr = cv2.addWeighted(fr, 1 - f, np.full_like(fr, 255), f, 0)
                if t0 > 0:
                    amp = 16 * math.exp(-d * 6)
                    mt = np.float32([[1, 0, amp * math.sin(d * 75)], [0, 1, amp * 0.6 * math.cos(d * 60)]])
                    fr = cv2.warpAffine(fr, mt, (W, H), borderMode=cv2.BORDER_REFLECT)
        return fr


# ---------------------------------------------------------------- дауыс: үзілістер бойынша уақыт
def pauses(path, noise=-33, dur=0.22):
    out = subprocess.run(["ffmpeg", "-v", "info", "-i", path, "-af", "silencedetect=noise=%ddB:d=%.2f" % (noise, dur),
                          "-f", "null", "-"], capture_output=True, text=True).stderr
    import re
    st = [float(x) for x in re.findall(r"silence_start: ([0-9.]+)", out)]
    en = [float(x) for x in re.findall(r"silence_end: ([0-9.]+)", out)]
    return list(zip(st, en))


def cmd_voice(path):
    plan = json.load(open(path, encoding="utf-8"))
    name = plan["name"]
    wd = os.path.join(".matin", name)
    os.makedirs(wd, exist_ok=True)
    src = plan["voice"]["file"]
    vw = os.path.join(wd, "voice.wav")
    M.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-ac", "1", "-ar", "48000", "-af", "apad=pad_dur=3", vw])
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", src],
                               capture_output=True, text=True).stdout)
    ps = [p for p in pauses(src, *plan.get("pause", [-33, 0.22])) if p[0] > 0.3]
    s0 = 0.0
    ends = [p for p in ps if p[1] >= dur - 0.05]
    v_end = ends[0][0] if ends else dur
    ps = [p for p in ps if p[1] < v_end]
    n = len(plan["scenes"])
    chars = [len(M.strip_stars(sc["text"]) if hasattr(M, "strip_stars") else sc["text"].replace("*", "")) for sc in plan["scenes"]]
    rate = (v_end - s0) / sum(chars)
    # DP: n-1 шекараны үзілістерден таңдаймыз
    K = len(ps)
    INF = 1e18
    best = [[INF] * (K + 1) for _ in range(n)]
    prv = [[-1] * (K + 1) for _ in range(n)]

    def cost(i, a, b):
        exp = chars[i] * rate
        return (b - a - exp) ** 2 / exp
    for j in range(K):
        best[0][j] = cost(0, s0, ps[j][0])
    for i in range(1, n - 1):
        for j in range(K):
            for q in range(j):
                c = best[i - 1][q] + cost(i, ps[q][1], ps[j][0])
                if c < best[i][j]:
                    best[i][j], prv[i][j] = c, q
    fin, fj = INF, -1
    for j in range(K):
        c = best[n - 2][j] + cost(n - 1, ps[j][1], v_end)
        if c < fin:
            fin, fj = c, j
    cut = []
    j = fj
    for i in range(n - 2, -1, -1):
        cut.append(j)
        j = prv[i][j]
    cut = cut[::-1]
    bounds = [(s0, ps[cut[0]][0])] + [(ps[cut[k - 1]][1], ps[cut[k]][0]) for k in range(1, n - 1)] + [(ps[cut[-1]][1], v_end)]
    scenes = []
    tmp = os.path.join(wd, "t.txt")
    for i, (sc, (a, b)) in enumerate(zip(plan["scenes"], bounds)):
        open(tmp, "w", encoding="utf-8").write(sc["text"])
        ws = M.spread_words(M.read_text(tmp), [[a, b]])
        scenes.append({"i": i, "s": round(max(0, a - 0.12), 3), "speech_e": round(b, 3), "words": ws})
    for k, scn in enumerate(scenes):
        nxt = scenes[k + 1]["s"] if k + 1 < len(scenes) else None
        scn["e"] = round(nxt - 0.02 if nxt else scn["speech_e"] + 2.2, 3)
    total = scenes[-1]["e"] + 0.3
    M.jsave(os.path.join(wd, "timeline.json"), {"dur": round(total, 3), "scenes": scenes})
    if plan.get("music", "").endswith("pad.wav"):
        altyn.make_pad(total + 1, plan["music"])
    print("дауыс: %.1f сек, сахналар:" % total)
    for sc, s in zip(plan["scenes"], scenes):
        print("  %5.1f–%5.1f  %s" % (s["s"], s["speech_e"], sc["text"][:60]))


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "voice":
        cmd_voice(sys.argv[2])
    else:
        print(__doc__)
