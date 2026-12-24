"""Sesli Reels üretimi (bot içinden: sesli_reels(klasor, kapak, cikti, video_kapagi)). Ses dosyaları ve kelime zamanları
sesli/<kitap>/ içinde hazır durur; burada sahneler ve daktilo yazısı çizilir. 1080x1920, 30 fps."""
import json, math, os, random, shutil, subprocess, tempfile
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

W, H, FPS, SR = 1080, 1920, 30, 44100


def _ffmpeg():
    yol = shutil.which("ffmpeg")
    if not yol:
        import imageio_ffmpeg
        yol = imageio_ffmpeg.get_ffmpeg_exe()
    return yol

FF = _ffmpeg()

def _font(*yollar):
    for y in yollar:
        if Path(y).exists(): return y
    raise RuntimeError(f"Yazı tipi bulunamadı: {yollar}")

U = "/usr/share/fonts/truetype/"
# Courier Prime paketinin kurulduğu klasör dağıtıma göre değişiyor: adından bul
_prime = sorted(str(p) for p in Path("/usr/share/fonts").rglob("*") if p.suffix.lower() in (".ttf", ".otf")
                and p.stem.lower().replace(" ", "").replace("-", "").replace("_", "") == "courierprimebold")
DAKTILO = _font(*_prime, "C:/Windows/Fonts/courbd.ttf", U + "liberation/LiberationMono-Bold.ttf")
print("Daktilo yazı tipi:", DAKTILO) if __name__ == "sesli_video" and os.environ.get("GITHUB_ACTIONS") else None
DUZ = _font(U + "open-sans/OpenSans-Bold.ttf", U + "dejavu/DejaVuSans-Bold.ttf", "C:/Windows/Fonts/segoeuib.ttf")
MUREKKEP, GUL, KREM, BORDO = (28, 21, 25), (226, 166, 160), (250, 238, 224), (84, 26, 42)
KOYUGUL, ALTIN, TURUNCU, TEN = (196, 124, 122), (206, 160, 84), (242, 140, 40), (246, 216, 196)
GECE = (26, 30, 56)
BOSLUK, SON_BEKLEME, GECIS = 0.4, 1.6, 0.4


# ---------- yardımcılar ----------
kis = lambda t: max(0.0, min(1.0, t))
def yum(t): t = kis(t); return 1 - (1 - t) ** 3
def ara(t, a, b): return kis((t - a) / (b - a))
def yay(t, s=1.5):
    t = kis(t) - 1
    return t * t * ((s + 1) * t + s) + 1

class Cizim:
    """2 kat büyük çizip küçülterek pürüzsüz kenar verir."""
    def __init__(s, w, h, zemin=(0, 0, 0, 0)):
        s.b = (w, h); s.im = Image.new("RGBA", (w * 2, h * 2), zemin); s.d = ImageDraw.Draw(s.im)
    def p(s, n): return [(x * 2, y * 2) for x, y in n]
    def poli(s, n, c): s.d.polygon(s.p(n), fill=c)
    def oval(s, x0, y0, x1, y1, c): s.d.ellipse([x0 * 2, y0 * 2, x1 * 2, y1 * 2], fill=c)
    def kutu(s, x0, y0, x1, y1, c, r=0): s.d.rounded_rectangle([x0 * 2, y0 * 2, x1 * 2, y1 * 2], r * 2, fill=c)
    def cizgi(s, n, c, k=3): s.d.line(s.p(n), fill=c, width=int(k * 2), joint="curve")
    def yayc(s, x0, y0, x1, y1, a, b, c, k=3): s.d.arc([x0 * 2, y0 * 2, x1 * 2, y1 * 2], a, b, fill=c, width=int(k * 2))
    def bitir(s): return s.im.resize(s.b, Image.LANCZOS)

def egri(n, adim=10):
    """Kapalı Catmull-Rom eğrisi."""
    o, L = [], len(n)
    for i in range(L):
        a, b, c, d = n[i - 1], n[i], n[(i + 1) % L], n[(i + 2) % L]
        for j in range(adim):
            t = j / adim
            o.append(tuple(.5 * (2 * b[k] + (c[k] - a[k]) * t + (2 * a[k] - 5 * b[k] + 4 * c[k] - d[k]) * t * t
                                 + (3 * b[k] - a[k] - 3 * c[k] + d[k]) * t ** 3) for k in (0, 1)))
    return o

def koy(tuval, im, cx, cy, olcek=1.0, alfa=1.0, aci=0.0):
    if alfa <= .01 or olcek <= .01: return
    if abs(olcek - 1) > .001:
        im = im.resize((max(1, round(im.width * olcek)), max(1, round(im.height * olcek))), Image.BILINEAR)
    if aci: im = im.rotate(aci, Image.BICUBIC, expand=True)
    if alfa < .999:
        im = im.copy(); im.putalpha(im.getchannel("A").point(lambda v: int(v * alfa)))
    x, y = round(cx - im.width / 2), round(cy - im.height / 2)
    kx, ky = max(0, -x), max(0, -y)
    if kx >= im.width or ky >= im.height or x >= W or y >= H: return
    tuval.alpha_composite(im, (max(0, x), max(0, y)), (kx, ky))

@lru_cache(None)
def zemin(ust, alt, taban=None, ty=1250):
    g = np.linspace(0, 1, H)[:, None, None]
    a = np.array(ust, float) * (1 - g) + np.array(alt, float) * g
    a = np.repeat(a, W, 1)
    if taban: a[ty:] = taban
    a += np.random.default_rng(3).normal(0, 2.2, (H, W, 1))
    return Image.fromarray(a.clip(0, 255).astype(np.uint8)).convert("RGBA")

@lru_cache(None)
def parilti(cap, c, guc):
    y, x = np.mgrid[-1:1:200j, -1:1:200j]
    a = (np.clip(1 - np.hypot(x, y), 0, 1) ** 1.6 * guc).astype(np.uint8)
    im = Image.new("RGBA", (200, 200), c + (0,)); im.putalpha(Image.fromarray(a))
    return im.resize((cap, cap), Image.BICUBIC)

@lru_cache(None)
def huzme(guc=70):
    c = Cizim(W, 1300); c.poli([(500, 0), (580, 0), (900, 1300), (180, 1300)], (255, 236, 196, guc))
    return c.bitir().filter(ImageFilter.GaussianBlur(22))

# ---------- çizimler ----------
@lru_cache(None)
def madonna(cerceveli=True, zem=(58, 74, 72)):
    c = Cizim(520, 680, zem + (255,) if cerceveli else (0, 0, 0, 0)); r = random.Random(5)
    c.oval(138, 78, 382, 365, MUREKKEP)
    c.poli([(222, 300), (298, 300), (318, 470), (202, 470)], (226, 188, 168))
    c.poli(egri([(260, 128), (335, 175), (338, 255), (305, 325), (260, 352), (215, 325), (182, 255), (185, 175)]), TEN)
    c.poli(egri([(160, 260), (150, 170), (200, 95), (270, 80), (345, 105), (372, 180), (362, 262), (338, 235),
                 (322, 178), (255, 172), (212, 182), (190, 225)]), MUREKKEP)
    c.poli(egri([(150, 210), (196, 215), (188, 285), (212, 335), (165, 330), (140, 275)]), MUREKKEP)
    c.poli(egri([(370, 210), (326, 215), (334, 285), (310, 335), (357, 330), (380, 275)]), MUREKKEP)
    for x in (222, 298):
        c.poli(egri([(x - 21, 246), (x, 236), (x + 21, 246), (x, 254)]), (255, 250, 244))
        c.oval(x - 5, 237, x + 9, 253, MUREKKEP)
        c.yayc(x - 24, 233, x + 24, 266, 195, 345, MUREKKEP, 4)
        c.yayc(x - 27, 212, x + 27, 250, 210, 330, MUREKKEP, 2.5)
    c.cizgi([(262, 250), (268, 285), (256, 290)], (206, 156, 138), 3)
    c.poli(egri([(238, 314), (252, 307), (260, 311), (268, 307), (282, 314), (260, 326)]), (176, 34, 48))
    c.poli([(40, 680), (75, 500), (190, 430), (260, 560), (330, 430), (445, 500), (480, 680)], (66, 42, 34))
    c.poli([(190, 425), (330, 425), (400, 560), (260, 640), (120, 560)], (40, 24, 30)); c.poli([(205, 420), (315, 420), (262, 505)], (226, 188, 168))
    for kat, renkler in ((62, [(92, 58, 44), (78, 48, 38)]), (46, [(134, 90, 66), (116, 76, 56)]), (28, [(176, 128, 96), (156, 108, 80)])):
        for i in range(70):
            u = i / 69; a = math.pi * u
            x = 260 - 172 * math.cos(a); y = 418 + 150 * math.sin(a) ** 1.3
            rr = kat * r.uniform(.75, 1.05); x += r.uniform(-9, 9); y += r.uniform(-9, 9)
            uc = r.uniform(0, 6.28); f = r.choice(renkler)
            c.poli([(x + rr * (1 if k % 2 else .72) * math.cos(uc + k * math.pi / 11),
                     y + rr * (1 if k % 2 else .72) * math.sin(uc + k * math.pi / 11)) for k in range(22)], f)
    return c.bitir()

@lru_cache(None)
def tablo():
    c = Cizim(680, 840)
    c.kutu(12, 20, 676, 838, (0, 0, 0, 90), 8)
    c.kutu(0, 0, 664, 824, (150, 106, 48), 10); c.kutu(10, 10, 654, 814, ALTIN, 8)
    c.kutu(34, 34, 630, 790, (168, 122, 58), 4); c.kutu(42, 42, 622, 782, (232, 192, 118), 4); c.kutu(60, 60, 604, 764, (120, 82, 38))
    for x in (30, 634):
        for y in (30, 794):
            c.oval(x - 34, y - 34, x + 34, y + 34, (150, 106, 48)); c.oval(x - 26, y - 26, x + 26, y + 26, (232, 192, 118)); c.oval(x - 12, y - 12, x + 12, y + 12, (150, 106, 48))
    for x in range(90, 600, 30):
        c.oval(x - 5, 17, x + 5, 27, (240, 206, 138)); c.oval(x - 5, 797, x + 5, 807, (240, 206, 138))
    for y in range(90, 750, 30):
        c.oval(17, y - 5, 27, y + 5, (240, 206, 138)); c.oval(637, y - 5, 647, y + 5, (240, 206, 138))
    im = c.bitir(); im.alpha_composite(madonna(), (72, 72)); return im

@lru_cache(None)
def adam_arka(renk=MUREKKEP):
    c = Cizim(420, 760)
    c.poli(egri([(210, 225), (300, 262), (372, 310), (398, 470), (408, 800), (12, 800), (22, 470), (48, 310), (120, 262)]), renk)
    c.kutu(178, 190, 242, 270, renk, 12); c.oval(152, 85, 268, 232, renk)
    c.kutu(142, 30, 278, 130, renk, 34); c.oval(98, 104, 322, 148, renk)
    if renk == MUREKKEP:
        c.cizgi([(144, 106), (276, 106)], (96, 40, 54), 9)
        c.cizgi([(210, 300), (210, 760)], (52, 42, 48), 3); c.cizgi([(150, 262), (210, 296), (270, 262)], (62, 50, 56), 4)
    return c.bitir()

@lru_cache(None)
def raif():
    c = Cizim(460, 460)
    c.poli(egri([(230, 285), (330, 300), (420, 350), (450, 480), (10, 480), (40, 350), (130, 300)]), (48, 42, 54))
    c.poli([(178, 292), (282, 292), (232, 440)], KREM); c.poli([(218, 306), (246, 306), (254, 420), (232, 446), (212, 420)], BORDO)
    c.kutu(196, 230, 264, 306, (226, 188, 168), 14)
    c.oval(150, 70, 310, 280, TEN); c.oval(136, 160, 162, 206, TEN); c.oval(298, 160, 324, 206, TEN)
    c.poli(egri([(150, 165), (144, 100), (190, 52), (270, 50), (316, 100), (310, 165), (296, 118), (230, 104), (170, 122)]), (62, 46, 44))
    for x in (194, 266):
        c.oval(x - 30, 150, x + 30, 210, MUREKKEP); c.oval(x - 25, 155, x + 25, 205, (255, 246, 236)); c.oval(x - 6, 182, x + 6, 194, MUREKKEP)
        c.cizgi([(x - 24, 176), (x + 24, 176)], TEN, 12)
    c.cizgi([(222, 176), (238, 176)], MUREKKEP, 5); c.cizgi([(208, 246), (252, 246)], (170, 110, 100), 5)
    return c.bitir()

@lru_cache(None)
def masa():
    c = Cizim(1080, 420)
    c.kutu(90, 150, 990, 190, (66, 40, 38), 6); c.kutu(120, 188, 960, 420, (50, 30, 32))
    c.kutu(160, 220, 420, 400, (66, 40, 38), 6); c.kutu(660, 220, 920, 400, (66, 40, 38), 6); c.oval(278, 298, 302, 322, ALTIN); c.oval(778, 298, 802, 322, ALTIN)
    for i in range(9): c.kutu(160 + (i * 7) % 13, 134 - i * 15, 350 + (i * 5) % 17, 148 - i * 15, KREM if i % 2 else (232, 212, 194), 2)
    c.kutu(770, 134, 890, 152, MUREKKEP, 6); c.cizgi([(830, 140), (850, 20)], MUREKKEP, 9)
    return c.bitir()

@lru_cache(None)
def lamba():
    c = Cizim(200, 110); c.poli([(60, 10), (140, 10), (195, 100), (5, 100)], TURUNCU); c.kutu(5, 94, 195, 106, (255, 214, 150), 5); return c.bitir()

@lru_cache(None)
def sayfa():
    c = Cizim(480, 660); c.kutu(0, 0, 480, 660, KREM, 10)
    r = random.Random(2)
    c.kutu(0, 0, 14, 660, (222, 204, 184)); return c.bitir()

@lru_cache(None)
def yazi_cizgileri():
    r = random.Random(9); o = []
    for i in range(12):
        y = 80 + i * 44; son = r.randint(330, 430) if i % 4 != 3 else 230
        o.append([(x, y + 7 * math.sin(x * .19 + i) + 5 * math.sin(x * .47 + i * 2)) for x in range(56, son, 4)])
    return o

@lru_cache(None)
def defter_kapak():
    c = Cizim(500, 690); c.kutu(0, 0, 500, 690, (18, 14, 18), 16); c.kutu(14, 14, 486, 676, (36, 29, 35), 10)
    c.kutu(120, 180, 380, 330, KREM, 6); c.cizgi([(150, 235), (350, 235)], KOYUGUL, 4); c.cizgi([(180, 275), (320, 275)], KOYUGUL, 4)
    c.kutu(430, 0, 450, 690, BORDO); return c.bitir()

@lru_cache(None)
def sehir(renk, tohum=4, pencere=(250, 206, 130)):
    c = Cizim(1500, 520); r = random.Random(tohum); x = 0
    while x < 1500:
        w, h = r.randint(90, 160), r.randint(190, 400); y = 520 - h
        c.kutu(x, y, x + w, 520, renk)
        s = r.random()
        if s < .45: c.poli([(x - 6, y + 1), (x + w / 2, y - r.randint(45, 90)), (x + w + 6, y + 1)], renk)
        elif s < .7: c.oval(x + 8, y - w * .35, x + w - 8, y + w * .35, renk); c.cizgi([(x + w / 2, y - w * .3), (x + w / 2, y - w * .7)], renk, 4)
        for py in range(y + 30, 490, 48):
            for px in range(x + 18, x + w - 26, 34):
                if r.random() < .5: c.kutu(px, py, px + 14, py + 22, pencere)
        x += w + r.randint(0, 8)
    return c.bitir()

@lru_cache(None)
def kapi():
    """Brandenburg Kapısı"""
    R = (238, 204, 170); G = (196, 150, 124); c = Cizim(820, 560)
    c.kutu(20, 530, 800, 560, G); c.kutu(40, 150, 780, 215, R); c.kutu(20, 205, 800, 228, G); c.kutu(150, 100, 670, 152, R); c.kutu(130, 92, 690, 106, G)
    for i in range(6):
        x = 60 + i * 132; c.kutu(x, 228, x + 40, 532, R); c.kutu(x + 28, 228, x + 40, 532, G); c.kutu(x - 7, 516, x + 47, 532, R); c.kutu(x - 7, 228, x + 47, 242, R)
    for x in (340, 375, 410, 445): c.poli(egri([(x, 92), (x - 6, 62), (x + 8, 38), (x + 26, 46), (x + 20, 66), (x + 24, 92)]), MUREKKEP)
    c.kutu(480, 56, 520, 92, MUREKKEP, 8); c.oval(492, 14, 514, 40, MUREKKEP); c.cizgi([(503, 36), (503, 70)], MUREKKEP, 12); c.cizgi([(522, 0), (522, 80)], MUREKKEP, 4)
    return c.bitir()

@lru_cache(None)
def tren():
    c = Cizim(1500, 170)
    for i in range(3):
        x = 10 + i * 390; c.kutu(x, 20, x + 370, 130, BORDO, 12); c.kutu(x, 86, x + 370, 98, ALTIN)
        for j in range(6): c.kutu(x + 24 + j * 56, 40, x + 60 + j * 56, 76, (255, 222, 150), 4)
        for q in (60, 110, 260, 310): c.oval(x + q - 20, 112, x + q + 20, 152, MUREKKEP)
    x = 1180; c.kutu(x, 10, x + 100, 130, MUREKKEP, 6); c.kutu(x + 90, 50, x + 290, 130, MUREKKEP, 26); c.kutu(x + 225, 8, x + 255, 60, MUREKKEP); c.kutu(x + 25, 30, x + 72, 66, (255, 222, 150), 4)
    for q in (40, 105, 170, 235): c.oval(x + q - 24, 104, x + q + 24, 152, MUREKKEP); c.oval(x + q - 9, 119, x + q + 9, 137, ALTIN)
    return c.bitir()

@lru_cache(None)
def profil():
    c = Cizim(760, 960)
    n = [(170, 1000), (205, 800), (150, 680), (95, 540), (80, 380), (140, 210), (290, 105), (450, 105), (565, 190), (598, 300), (592, 372),
         (622, 440), (660, 505), (640, 528), (602, 536), (612, 572), (594, 592), (606, 620), (586, 650), (584, 700), (540, 742), (458, 738), (448, 810), (520, 1000)]
    c.poli(egri(n), (255, 255, 255)); return c.bitir()

@lru_cache(None)
def kitap3b(yol):
    k = Image.open(yol).convert("RGB").resize((600, 906), Image.LANCZOS)
    w, h, e = 600, 906, 44; im = Image.new("RGBA", (w + 90, h + 90), (0, 0, 0, 0))
    gol = Image.new("L", im.size, 0); ImageDraw.Draw(gol).rectangle([34, 50, w + 60, h + 40], fill=170)
    im.paste((20, 8, 12, 255), mask=gol.filter(ImageFilter.GaussianBlur(18)))
    dst = [(20, 10), (20 + w - 26, 10 + e), (20 + w - 26, 10 + h - e), (20, 10 + h)]
    src = [(0, 0), (w, 0), (w, h), (0, h)]; A, B = [], []
    for (x, y), (u, v) in zip(dst, src):
        A += [[x, y, 1, 0, 0, 0, -u * x, -u * y], [0, 0, 0, x, y, 1, -v * x, -v * y]]; B += [u, v]
    kats = np.linalg.solve(np.array(A, float), np.array(B, float))
    d = ImageDraw.Draw(im); x1 = dst[1][0]
    d.polygon([(x1, 10 + e), (x1 + 30, 26 + e), (x1 + 30, h - 6 - e), (x1, 10 + h - e)], fill=(236, 220, 196, 255))
    for i in range(1, 6): d.line([(x1 + i * 5, 14 + e + i * 2), (x1 + i * 5, h + 4 - e - i * 2)], fill=(200, 180, 152, 255))
    m = Cizim(*im.size); m.poli(dst, (255, 255, 255))
    im.paste(k.transform(im.size, Image.PERSPECTIVE, tuple(kats), Image.BICUBIC), (0, 0), m.bitir().getchannel("A"))
    return im

def kar(tuval, t, adet=60, alt=1250, renk=(255, 255, 255)):
    rgb = tuval.convert("RGB"); d = ImageDraw.Draw(rgb, "RGBA"); r = random.Random(11)
    for _ in range(adet):
        x, y, b, h, f = r.uniform(0, W), r.uniform(0, alt), r.uniform(2, 6), r.uniform(50, 130), r.uniform(0, 6)
        yy = (y + h * t) % alt; xx = x + 22 * math.sin(t + f)
        d.ellipse([xx - b, yy - b, xx + b, yy + b], fill=renk + (int(190 * min(1, (alt - yy) / 120)),))
    tuval.paste(rgb)

# ---------- sahneler: (t, süre, kelimeler, ortam) -> tuval ----------
def galeri(t, sure, adam_t=0.5):
    im = zemin((112, 36, 54), BORDO, (44, 18, 28)).copy()
    koy(im, parilti(1500, (255, 190, 150), 95), 540, 640)
    o = 1 + .05 * t / sure
    koy(im, tablo(), 540, 660, o)
    koy(im, huzme(46), 540, 650, 1, yum(ara(t, .1, .7)))
    p = yum(ara(t, adam_t, adam_t + .9))
    koy(im, adam_arka(), 540, 1130 + 420 * (1 - p) + 3 * math.sin(t * 1.6), .72 * o)
    # tabanı yeniden çiz: adam altyazı alanına taşmasın
    im.paste(zemin((112, 36, 54), BORDO, (44, 18, 28)).crop((0, 1290, W, H)), (0, 1290))
    return im

def s_giris(t, sure, kel, o): return galeri(t, sure, .35)

def s_ofis(t, sure, kel, o):
    im = zemin((238, 188, 180), GUL, (246, 224, 212)).copy()
    c = Cizim(260, 260); c.oval(0, 0, 260, 260, MUREKKEP); c.oval(14, 14, 246, 246, KREM)
    for i in range(12):
        a = i * math.pi / 6; c.cizgi([(130 + 98 * math.cos(a), 130 + 98 * math.sin(a)), (130 + 108 * math.cos(a), 130 + 108 * math.sin(a))], MUREKKEP, 4)
    for hz, uz, k in ((1.9, 86, 5), (.16, 56, 8)):
        a = t * hz - 1.2; c.cizgi([(130, 130), (130 + uz * math.cos(a), 130 + uz * math.sin(a))], MUREKKEP, k)
    koy(im, c.bitir(), 800, 400)
    for i, (hiz, x0, olc) in enumerate(((250, -200, .95), (-290, 1250, .9), (270, -900, 1.0), (-240, 1900, .92))):
        x = x0 + hiz * t
        koy(im, adam_arka((208, 142, 138)), x, 890 + 9 * abs(math.sin(t * 5 + i)), olc)
    koy(im, raif(), 540, 810 + 4 * math.sin(t * 1.5), 1.05)
    koy(im, masa(), 540, 1055)
    koy(im, parilti(700, (255, 210, 130), 150), 850, 960, 1, .8 + .1 * math.sin(t * 7))
    koy(im, lamba(), 850, 865)
    im.paste(zemin((238, 188, 180), GUL, (246, 224, 212)).crop((0, 1262, W, H)), (0, 1262))
    return im

def s_defter(t, sure, kel, o):
    im = zemin((46, 30, 40), MUREKKEP).copy()
    ac = kel[3][1]  # "bir defter" civarı
    p = ara(t, ac, ac + 1.1); p = p * p * (3 - 2 * p)
    koy(im, parilti(1700, (255, 186, 110), 170), 540, 740, 1, p)
    gx = 540 + 245 * p; y0 = 750 + 700 * (1 - yay(ara(t, 0, .7), 1.1)); k = 1.0
    koy(im, sayfa(), gx, y0, k)
    d = ImageDraw.Draw(im); L = yazi_cizgileri(); q = ara(t, ac + .9, sure - .3) * len(L)
    for i, n in enumerate(L):
        m = int(len(n) * kis(q - i))
        if m > 1: d.line([(gx - 240 + x, y0 - 330 + y) for x, y in n[:m]], fill=(70, 40, 60, 255), width=4, joint="curve")
    a = math.cos(math.pi * p)  # kapak sırttan döner
    kap = defter_kapak() if a > 0 else sayfa().transpose(Image.FLIP_LEFT_RIGHT)
    g = max(4, int(500 * abs(a))); kap = kap.resize((g, 690 if a > 0 else 660), Image.BILINEAR)
    koy(im, kap, gx - 245 + (g / 2 if a > 0 else -g / 2), y0)
    r = random.Random(4)  # defterden yükselen ışık tozları
    for _ in range(36):
        x, b, f, h = r.uniform(120, 960), r.uniform(2, 6), r.uniform(0, 1), r.uniform(.12, .3); u = (f + h * t) % 1
        d2 = parilti(24, (255, 214, 140), 255); koy(im, d2, x + 20 * math.sin(t + f * 9), 1150 - 950 * u, b / 5, p * math.sin(math.pi * u))
    return im

def s_berlin(t, sure, kel, o):
    gec = kel[6][1] - .15  # "Bir sergide"
    def dis():
        im = zemin((250, 196, 150), (214, 120, 116), MUREKKEP, 1235).copy()
        koy(im, parilti(900, (255, 240, 200), 230), 760, 480); c = Cizim(220, 220); c.oval(0, 0, 220, 220, (255, 240, 212)); koy(im, c.bitir(), 760, 480)
        koy(im, sehir((186, 98, 106), 4), 620 - 26 * t, 860); koy(im, sehir((128, 58, 78), 8), 480 - 55 * t, 980)
        koy(im, kapi(), 540, 900 + 60 * (1 - yum(ara(t, 0, .8))))
        koy(im, tren(), -500 + 420 * t, 1165)
        for i in range(9):
            u = (t * .5 + i / 9) % 1; x = -500 + 420 * t + 670 - 330 * u
            koy(im, parilti(170, (255, 244, 232), 210), x, 1070 - 150 * u, .4 + u, 1 - u)
        return im
    if t < gec: return dis()
    ic = galeri(t - gec, sure - gec, .25); u = ara(t, gec, gec + .5)
    if u >= 1: return ic
    m = Image.new("L", (W // 2, H // 2), 0); R = 1150 * u * u * (3 - 2 * u) / 2 * 1.05
    ImageDraw.Draw(m).ellipse([270 - R, 330 - R, 270 + R, 330 + R], fill=255)
    return Image.composite(ic, dis(), m.resize((W, H), Image.BILINEAR))

def s_maria(t, sure, kel, o):
    im = zemin((58, 74, 84), (30, 38, 54)).copy()
    koy(im, sehir((44, 54, 70), 12, (214, 170, 112)), 560 - 14 * t, 1010)
    koy(im, parilti(1300, (240, 190, 170), 120), 540, 700)
    kar(im, t, 45)
    im2 = madonna(False); ol = 1.62 + .03 * t
    koy(im, im2, 540 + 4 * math.sin(t), 780 + 160 * (1 - yum(ara(t, 0, .8))), ol)
    kar(im, t * 1.5 + 9, 30, 1300)
    g = zemin((30, 38, 54), (22, 28, 42)); m = maske_gecis(1190, 1310); im.paste(g, (0, 0), m)
    return im

@lru_cache(None)
def maske_gecis(a, b):
    y = np.clip((np.arange(H) - a) / (b - a), 0, 1) * 255
    return Image.fromarray(np.repeat(y[:, None], W, 1).astype(np.uint8))

def s_fikir(t, sure, kel, o):
    im = zemin((244, 206, 192), GUL).copy()
    p = yum(ara(t, 0, .8)); ic = zemin((22, 26, 58), (150, 62, 92)).convert("RGB")
    d = ImageDraw.Draw(ic, "RGBA"); r = random.Random(3)
    for i in range(130):
        x, y, b = r.uniform(120, 960), r.uniform(150, 900), r.uniform(1.2, 4.2); a = int(150 + 100 * math.sin(t * 2.5 + i))
        d.ellipse([x - b, y - b, x + b, y + b], fill=(255, 240, 214, max(30, a)))
    ic = ic.convert("RGBA")
    koy(ic, parilti(420, (255, 226, 170), 200), 640, 440); c = Cizim(130, 130); c.oval(0, 0, 130, 130, (255, 238, 206)); koy(ic, c.bitir(), 640, 440)
    koy(ic, sehir((92, 38, 74), 21), 640 - 22 * t, 900, .85); koy(ic, sehir((44, 22, 50), 6), 420 + 18 * t, 1040, .9)
    q = yay(ara(t, kel[5][1], kel[5][1] + .8)); koy(ic, tablo(), 470, 650 + 6 * math.sin(t * 1.5), .36 * q, aci=4 * math.sin(t))
    pr = profil(); x, y = 540 - pr.width // 2, 730 - pr.height // 2 + int(200 * (1 - p))
    golg = Image.new("RGBA", pr.size, (120, 50, 60, 0)); golg.putalpha(pr.getchannel("A").point(lambda v: v // 4)); koy(im, golg, 556, y + pr.height / 2 + 14)
    kes = ic.crop((x, y, x + pr.width, y + pr.height)); kes.putalpha(pr.getchannel("A")); im.alpha_composite(kes, (x, y))
    im.paste(zemin((244, 206, 192), GUL), (0, 0), maske_gecis(1130, 1210))
    return im

def s_kapanis(t, sure, kel, o):
    im = zemin((112, 36, 54), (60, 18, 32)).copy()
    k = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(k)
    for i in range(14):
        a = t * .18 + i * math.tau / 14; d.polygon([(540, 690), (540 + 1500 * math.cos(a), 690 + 1500 * math.sin(a)), (540 + 1500 * math.cos(a + .2), 690 + 1500 * math.sin(a + .2))], fill=(255, 200, 170, 20))
    im.alpha_composite(k); koy(im, parilti(1300, (255, 190, 150), 130), 540, 690)
    p = yay(ara(t, 0, .8), 1.3); koy(im, kitap3b(o), 540, 705 + 900 * (1 - p) + 8 * math.sin(t * 2), .94, aci=2.0 * math.sin(t * 1.3))
    q = ara(t, 1.0, 1.5)
    if q > 0: koy(im, dugme(), 540, 1560, yay(q, 2) * (1 + .03 * math.sin(t * 5)), min(1, q * 2))
    return im

@lru_cache(None)
def dugme():
    f = ImageFont.truetype(DUZ, 120); g = int(f.getlength("kitapora.com") / 2) + 96; c = Cizim(g, 110); c.kutu(0, 0, g, 110, TURUNCU, 55)
    c.d.text((g, 108), "kitapora.com", font=f, fill=(255, 255, 255), anchor="mm"); return c.bitir()

@lru_cache(None)
def marka():
    """Video boyunca üstte duran kitapora etiketi."""
    f = ImageFont.truetype(DUZ, 86); g = int(f.getlength("kitapora") / 2) + 118; c = Cizim(g, 76); c.kutu(0, 0, g, 76, KREM + (240,), 38)
    c.oval(28, 29, 46, 47, TURUNCU); c.d.text((g + 22, 72), "kitapora", font=f, fill=MUREKKEP, anchor="mm"); return c.bitir()

SAHNE = {"giris": s_giris, "ofis": s_ofis, "defter": s_defter, "berlin": s_berlin, "maria": s_maria, "fikir": s_fikir, "kapanis": s_kapanis}

def ciz(s, t, kapak):
    """Sahneyi çizer: kitaba özel (SAHNE) ya da ortak (sesli_sahneler.ORTAK)."""
    if s["tur"] in SAHNE: return SAHNE[s["tur"]](t, s["sure"], s["kel"], kapak).convert("RGB")
    from sesli_sahneler import ORTAK
    return ORTAK[s["tur"]](t, s["sure"], s).convert("RGB")

# ---------- altyazı ----------
def obekle(metin, zaman):
    """Metindeki noktalamayı koruyarak kelimeleri ekrana sığan öbeklere böler."""
    m = metin.split(); assert len(m) == len(zaman), (m, zaman)
    kel = [(a, z[1], z[2]) for a, z in zip(m, zaman)]; ob, su = [], []
    for i, k in enumerate(kel):
        su.append(k); kalan = len(kel) - i - 1
        bitti = k[0][-1] in ".?!:" or (k[0][-1] == "," and len(su) >= 3) or (kalan > 2 and len(su) >= 3 and kel[i + 1][0] == "ve") or (len(su) >= 5 and kalan > 1 and kel[i + 1][0][-1] not in ".?!:,")
        if bitti: ob.append(su); su = []
    if su: ob.append(su)
    return kel, ob

def suanki(ob, t):
    su = None
    for i, o in enumerate(ob):
        if t >= o[0][1] - .08 and (i + 1 == len(ob) or t < ob[i + 1][0][1] - .08): su = o
    return su, su and next((k for k in reversed(su) if k[1] - .03 <= t < k[2] + .06), None)

def sigdir(su, dosya, boy, maks):
    """Öbeği en dengeli bir/iki satıra böler, sığmazsa yazıyı küçültür. -> (font, boşluk, satırlar)"""
    while True:
        f = ImageFont.truetype(dosya, boy); b = f.getlength(" "); o = [(k, f.getlength(k[0])) for k in su]
        en = lambda x: sum(g for _, g in x) + b * (len(x) - 1)
        s = [o] if en(o) <= maks or len(o) < 2 else min(([o[:i], o[i:]] for i in range(1, len(o))), key=lambda c: max(map(en, c)))
        if max(map(en, s)) <= maks: return f, b, [(x, en(x)) for x in s]
        boy -= 2

def yaz_daktilo(im, t, ob, cy=1420):
    su, akt = suanki(ob, t)
    if not su: return
    f, b, satir = sigdir(su, DAKTILO, 76, 950); y = cy - (len(satir) - 1) * 63
    for i, (s, g) in enumerate(satir):
        p = ara(t, s[0][0][1] - .1, s[0][0][1] + .1)  # şerit, ilk kelimesiyle birlikte gelir
        if p > 0:
            c = Cizim(int(g) + 84, 124); w = c.b[0]
            c.poli([(10, 16), (w - 4, 9), (w - 9, 119), (5, 122)], (20, 8, 12, 80)); c.poli([(6, 9), (w - 8, 3), (w - 13, 111), (2, 115)], (252, 246, 232))
            e = c.bitir(); d = ImageDraw.Draw(e); x = 40
            for k, kg in s:
                n = len(k[0]) * ara(t, k[1] - .03, k[1] + min(.28, (k[2] - k[1]) * .7))  # harf harf yazılır
                if n > 0: d.text((x, 60), k[0][:math.ceil(n)], font=f, anchor="lm", fill=(176, 34, 48) if k is akt else MUREKKEP)
                x += kg + b
            e = e.rotate(1.1 if i == 0 else -.9, Image.BICUBIC, expand=True); h = yum(p)
            im.paste(e, (round((W - e.width) / 2 + (-60 if i == 0 else 60) * (1 - h)), round(y - e.height / 2)), e.getchannel("A").point(lambda v: int(v * h)))
        y += 126

# ---------- zaman çizelgesi ----------
def plan(klasor):
    m = json.loads((klasor / "metin.json").read_text(encoding="utf-8")); z = json.loads((klasor / "zamanlar.json").read_text(encoding="utf-8"))
    o, t = [], 0.0
    for i, (s, zz) in enumerate(zip(m["sahneler"], z)):
        kel, ob = obekle(s["metin"], zz); sure = kel[-1][2] + (SON_BEKLEME if i == len(z) - 1 else BOSLUK)
        o.append(dict(s, bas=t, sure=sure, kel=kel, ob=ob, i=i)); t += sure
    return m, o, t

def bul(pl, t): return max(k for k, s in enumerate(pl) if t >= s["bas"] - 1e-6)

def sahne_kare(pl, t, kapak):
    """Yazısız kare: sahne + geçiş + kitapora etiketi."""
    i = bul(pl, t); s = pl[i]; y = t - s["bas"]
    im = ciz(s, y, kapak)
    if i and y < GECIS:  # yeni sahne kâğıt gibi alttan kayar
        e = pl[i - 1]; eski = ciz(e, e["sure"] + y, kapak)
        k = int(H * (1 - yum(y / GECIS)))
        if k > 0:
            eski.paste(im.crop((0, 0, W, H - k)), (0, k)); g = ImageDraw.Draw(eski, "RGBA")
            for j in range(24): g.line([(0, k - j), (W, k - j)], fill=(0, 0, 0, 70 - j * 3 if j < 23 else 0))
            im = eski
    e = marka(); im.paste(e, ((W - e.width) // 2, 106), e)  # geçişlerde de sabit kalır
    return im

def yazi_ekle(im, pl, t):
    i = bul(pl, t); s = pl[i]; y = t - s["bas"]
    k = int(H * (1 - yum(y / GECIS))) if i and y < GECIS else 0  # yazı, yeni sahneyle birlikte kayar
    if k < 500: yaz_daktilo(im, y, s["ob"], k + (1345 if s["tur"] == "kapanis" else 1420))
    return im

def kare(pl, t, kapak): return yazi_ekle(sahne_kare(pl, t, kapak), pl, t)

def kodla(cikti, crf):
    return subprocess.Popen([FF, "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-threads", "1",
                             "-c:v", "libx264", "-preset", "veryfast", "-crf", str(crf), "-pix_fmt", "yuv420p", str(cikti)], stdin=subprocess.PIPE)

def parca(a):
    klasor, kapak, n0, n1, cikti = a; _, pl, _ = plan(klasor); p = kodla(cikti, 21)
    for n in range(n0, n1): p.stdin.write(kare(pl, n / FPS, kapak).tobytes())
    p.stdin.close(); assert p.wait() == 0; return cikti

# ---------- ses ----------
def ses(klasor, pl, toplam, cikti):
    N = int(toplam * SR); konus = np.zeros(N)
    for s in pl:
        ham = subprocess.run([FF, "-v", "error", "-i", str(klasor / f"ses-{s['i']}.mp3"), "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"], capture_output=True, check=True).stdout
        a = np.frombuffer(ham, np.float32); b = int(s["bas"] * SR); a = a[:min(len(a), int(s["sure"] * SR), N - b)]; konus[b:b + len(a)] += a
    konus *= .8 / np.abs(konus).max()
    # özgün fon müziği: yumuşak piyano benzeri arpej (telifsiz, kodla üretilir)
    muz = np.zeros(N + SR * 5); ak = [(57, 60, 64, 69), (53, 57, 60, 65), (48, 55, 60, 64), (55, 59, 62, 67)]; adim = .42; r = random.Random(1)
    for j in range(int(toplam / adim)):
        ch = ak[(j // 8) % 4]; notalar = [ch[(0, 2, 1, 3, 2, 1, 3, 2)[j % 8]] + 12] + ([ch[0] - 12] if j % 8 == 0 else [])
        for no in notalar:
            f = 440 * 2 ** ((no - 69) / 12); tt = np.arange(int(3.5 * SR)) / SR
            v = sum(np.sin(math.tau * f * h * tt) * g * np.exp(-tt * (1.1 + h * .7)) for h, g in ((1, 1), (2, .35), (3, .12))) * np.minimum(1, tt / .012)
            b = int(j * adim * SR); muz[b:b + len(v)] += v * r.uniform(.7, 1)
    muz = muz[:N]
    for g in (.23, .37): k = int(g * SR); y = muz.copy(); y[k:] += muz[:-k] * .3; muz = y
    muz *= .11 / np.abs(muz).max(); t = np.arange(N) / SR; muz *= np.clip(t / .5, 0, 1) * np.clip((toplam - t) / 1.5, 0, 1)
    (konus + muz).astype(np.float32).tofile(cikti)

def sesli_reels(klasor, kapak, cikti, video_kapagi):
    """kapak: kitap kapağı dosyası. cikti: mp4, video_kapagi: jpg."""
    klasor, kapak = Path(klasor), str(kapak); _, pl, toplam = plan(klasor); n = int(toplam * FPS); isci = max(2, min(7, (os.cpu_count() or 2))); dilim = isci * 3
    with tempfile.TemporaryDirectory() as g:
        g = Path(g); isler = [(klasor, kapak, n * i // dilim, n * (i + 1) // dilim, str(g / f"p{i:02}.mp4")) for i in range(dilim)]
        with ProcessPoolExecutor(isci) as ex:
            f = ex.map(parca, isler); ses(klasor, pl, toplam, g / "ses.f32"); yollar = list(f)
        (g / "liste.txt").write_text("".join(f"file '{Path(y).as_posix()}'\n" for y in yollar))
        subprocess.run([FF, "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(g / "liste.txt"), "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", str(g / "ses.f32"),
                        "-c:v", "copy", "-af", "loudnorm=I=-15:TP=-1.5:LRA=11", "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-ac", "2", "-shortest", "-movflags", "+faststart", str(cikti)], check=True)
    kare(pl, pl[0]["bas"] + pl[0]["ob"][0][-1][2] + .1, kapak).save(video_kapagi, quality=92)
    return cikti
