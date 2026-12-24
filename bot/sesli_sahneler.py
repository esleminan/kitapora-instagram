"""Her kitapta kullanılabilen ortak sahneler. metin.json içinde: {"tur": "ikon", "ikon": "gemi", "renk": "gece", "metin": "..."}"""
import math
import random
from functools import lru_cache

from PIL import Image, ImageDraw

import sesli_video as v
from sesli_video import ALTIN, BORDO, KREM, MUREKKEP, TURUNCU, W, H, Cizim, ara, egri, koy, parilti, yay, yum, zemin

# üst, alt, taban, ışık, uzak siluet, yakın siluet, açık zemin mi
RENK = {
    "bordo": ((112, 36, 54), BORDO, (44, 18, 28), (255, 190, 150), (92, 30, 46), (58, 18, 32), False),
    "gece": ((40, 52, 92), (24, 28, 54), (18, 20, 38), (190, 204, 255), (38, 46, 82), (20, 24, 46), False),
    "yesil": ((38, 92, 84), (18, 54, 52), (12, 34, 34), (216, 236, 190), (26, 72, 68), (12, 42, 42), False),
    "gun": ((250, 196, 150), (214, 120, 116), (40, 22, 32), (255, 240, 200), (186, 98, 106), (128, 58, 78), False),
    "gri": ((104, 112, 122), (62, 68, 80), (32, 35, 44), (232, 236, 240), (78, 86, 98), (46, 51, 62), False),
    "gul": ((244, 206, 192), v.GUL, (246, 224, 212), (255, 244, 226), (212, 146, 142), (150, 84, 92), True),
    "krem": ((250, 236, 208), (238, 206, 156), (250, 240, 220), (255, 252, 236), (222, 184, 134), (160, 112, 74), True),
}


def _zemin(r, ty=1250):
    ust, alt, taban = RENK[r][:3]
    return zemin(ust, alt, taban, ty).copy()


def _taban(im, r, y=1262):
    im.paste(zemin(*RENK[r][:3], 1250).crop((0, y, W, H)), (0, y))


# ---------- simgeler (640x760) ----------
def i_satranc(c):
    for i in range(8):
        c.poli([(40 + i * 70, 690), (110 + i * 70, 690), (100 + i * 74 - 8, 750), (24 + i * 74, 750)], KREM if i % 2 else (120, 72, 52))
    c.kutu(180, 620, 460, 690, MUREKKEP, 16); c.kutu(210, 575, 430, 630, MUREKKEP, 14)
    c.poli(egri([(235, 590), (250, 470), (300, 390), (215, 400), (165, 420), (140, 375), (190, 290), (250, 190), (262, 120), (310, 170),
                 (400, 220), (445, 350), (430, 480), (412, 590)]), MUREKKEP)
    c.oval(262, 246, 288, 270, KREM); c.cizgi([(330, 190), (400, 260), (425, 370), (412, 500)], (92, 76, 84), 9)
    c.kutu(225, 592, 415, 604, ALTIN)

def i_bocek(c):
    for y, dx, dy in ((330, 190, -90), (430, 215, 10), (530, 190, 120)):
        for s in (-1, 1): c.cizgi([(320 + s * 110, y), (320 + s * (dx + 40), y + dy * .45), (320 + s * (dx + 75), y + dy + 40)], MUREKKEP, 14)
    for s in (-1, 1): c.cizgi([(320 + s * 30, 190), (320 + s * 80, 100), (320 + s * 150, 70)], MUREKKEP, 8)
    c.oval(240, 150, 400, 300, MUREKKEP); c.oval(190, 235, 450, 690, (70, 40, 38)); c.oval(214, 250, 426, 340, (44, 26, 28))
    c.cizgi([(320, 330), (320, 684)], MUREKKEP, 7); c.yayc(225, 330, 330, 640, 120, 235, (124, 78, 66), 8)
    for x in (282, 358): c.oval(x - 15, 185, x + 15, 215, TURUNCU)

def i_goz(c):
    for i in range(16):
        a = i * math.tau / 16; c.cizgi([(320 + 300 * math.cos(a), 380 + 300 * math.sin(a)), (320 + 350 * math.cos(a), 380 + 350 * math.sin(a))], TURUNCU, 9)
    c.poli(egri([(30, 380), (170, 255), (320, 210), (470, 255), (610, 380), (470, 505), (320, 550), (170, 505)]), MUREKKEP)
    c.poli(egri([(60, 380), (180, 280), (320, 240), (460, 280), (580, 380), (460, 480), (320, 520), (180, 480)]), KREM)
    c.oval(200, 260, 440, 500, (176, 52, 44)); c.oval(222, 282, 418, 478, (140, 34, 34)); c.oval(262, 322, 378, 438, MUREKKEP); c.oval(336, 326, 372, 362, KREM)

def i_gemi(c):
    c.poli([(60, 520), (580, 520), (520, 660), (130, 660)], (120, 40, 48)); c.kutu(70, 520, 570, 540, KREM)
    c.kutu(150, 440, 500, 522, KREM, 6); c.kutu(200, 375, 450, 442, (232, 212, 194), 6)
    for x in (225, 320, 415): c.poli([(x - 28, 376), (x + 28, 376), (x + 22, 220), (x - 34, 220)], TURUNCU); c.poli([(x - 34, 250), (x + 23, 250), (x + 22, 220), (x - 34, 220)], MUREKKEP)
    for x in range(180, 490, 44): c.oval(x - 11, 470, x + 11, 492, (60, 92, 120))
    c.cizgi([(100, 520), (100, 260)], MUREKKEP, 6); c.cizgi([(540, 520), (540, 260)], MUREKKEP, 6)
    for k, (y, r) in enumerate(((640, (70, 110, 146)), (676, (46, 78, 114)))):
        c.poli([(0, 760)] + [(x, y + 16 * math.sin(x / 34 + k * 2)) for x in range(0, 641, 8)] + [(640, 760)], r)

def i_kafes(c):
    c.cizgi([(320, 40), (320, 120)], ALTIN, 7); c.yayc(150, 110, 490, 470, 180, 360, ALTIN, 12)
    for x in range(150, 491, 42):
        ust = 290 - math.sqrt(max(0, 170 ** 2 - (x - 320) ** 2)) * 1.05
        if not 330 < x < 460: c.cizgi([(x, ust), (x, 620)], ALTIN, 6)
    c.kutu(130, 612, 510, 650, (150, 106, 48), 10); c.kutu(140, 400, 500, 412, ALTIN)
    c.poli([(450, 412), (590, 370), (590, 600), (450, 614)], (0, 0, 0, 0)); c.cizgi([(452, 414), (580, 380), (580, 590), (452, 612)], ALTIN, 7)
    c.poli(egri([(330, 250), (390, 200), (440, 215), (485, 180), (470, 250), (430, 310), (360, 330), (290, 380), (310, 310)]), TURUNCU)
    c.poli(egri([(370, 250), (350, 150), (300, 100), (420, 160), (430, 235)]), (255, 190, 110)); c.oval(446, 200, 456, 210, MUREKKEP); c.poli([(480, 186), (520, 190), (482, 210)], MUREKKEP)

def i_mektup(c):
    c.poli([(110, 120), (530, 90), (550, 480), (130, 510)], (255, 250, 240))
    for i in range(7): c.cizgi([(160, 180 + i * 38), (490 - (90 if i == 6 else 0), 158 + i * 38)], (150, 112, 110), 5)
    c.kutu(60, 330, 580, 680, (232, 206, 176), 10); c.poli([(60, 672), (320, 470), (580, 672)], (214, 184, 150)); c.poli([(60, 336), (320, 560), (580, 336)], (244, 222, 194))
    c.cizgi([(60, 336), (320, 560), (580, 336)], (196, 160, 126), 5); c.oval(268, 500, 372, 604, (164, 34, 46)); c.oval(284, 516, 356, 588, (194, 54, 62))
    c.poli(egri([(320, 572), (298, 546), (304, 532), (320, 542), (336, 532), (342, 546)]), KREM)

def i_fener(c):
    c.kutu(308, 240, 332, 720, MUREKKEP); c.kutu(270, 700, 370, 740, MUREKKEP, 8); c.kutu(288, 400, 352, 416, MUREKKEP, 5)
    c.poli([(255, 100), (385, 100), (360, 245), (280, 245)], (255, 226, 150)); c.poli([(235, 104), (320, 40), (405, 104)], MUREKKEP); c.kutu(275, 238, 365, 254, MUREKKEP, 4)
    for x in (255, 320, 385): c.cizgi([(x, 102), (320 + (x - 320) * .62, 244)], MUREKKEP, 5)

def i_gezegen(c):
    r = random.Random(3)
    for _ in range(16):
        x, y = r.uniform(20, 620), r.uniform(10, 420); k = r.uniform(5, 13)
        c.poli([(x + (k if j % 2 == 0 else k * .4) * math.cos(j * math.pi / 5 - 1.57), y + (k if j % 2 == 0 else k * .4) * math.sin(j * math.pi / 5 - 1.57)) for j in range(10)], (255, 222, 130))
    c.oval(120, 420, 520, 820, (214, 170, 110)); c.oval(170, 520, 250, 580, (190, 142, 86)); c.oval(350, 600, 450, 680, (190, 142, 86)); c.oval(400, 480, 440, 512, (190, 142, 86))
    c.cizgi([(300, 430), (306, 340), (300, 250)], (62, 122, 76), 10); c.poli(egri([(304, 350), (350, 320), (372, 335), (340, 362)]), (76, 146, 90)); c.poli(egri([(303, 385), (258, 352), (236, 368), (268, 398)]), (76, 146, 90))
    c.poli(egri([(300, 270), (245, 235), (240, 175), (280, 150), (330, 150), (362, 178), (352, 238)]), (190, 38, 52)); c.poli(egri([(300, 252), (268, 215), (285, 178), (322, 182), (332, 220)]), (224, 78, 84)); c.yayc(282, 188, 322, 232, 0, 270, (150, 24, 40), 5)

def i_saat(c):
    c.oval(40, 100, 600, 660, MUREKKEP); c.oval(62, 122, 578, 638, ALTIN); c.oval(82, 142, 558, 618, KREM)
    for i in range(60):
        a = i * math.tau / 60; r0 = 190 if i % 5 == 0 else 212; c.cizgi([(320 + r0 * math.cos(a), 380 + r0 * math.sin(a)), (320 + 224 * math.cos(a), 380 + 224 * math.sin(a))], MUREKKEP, 9 if i % 5 == 0 else 3)
    c.kutu(290, 40, 350, 104, MUREKKEP, 8); c.oval(270, 0, 370, 60, ALTIN)

def i_terazi(c):
    c.kutu(306, 120, 334, 680, ALTIN, 6); c.kutu(200, 670, 440, 710, (150, 106, 48), 10); c.oval(294, 90, 346, 142, ALTIN)
    c.cizgi([(90, 250), (550, 170)], ALTIN, 14)
    for x, y in ((90, 250), (550, 170)):
        c.cizgi([(x - 80, y + 190), (x, y), (x + 80, y + 190)], ALTIN, 5); c.d.pieslice([(x - 90) * 2, (y + 120) * 2, (x + 90) * 2, (y + 270) * 2], 0, 180, fill=(232, 192, 118))

def i_kitaplar(c):
    r = random.Random(6); y = 700
    for i, renk in enumerate((BORDO, (46, 98, 100), TURUNCU, (62, 70, 120), (196, 124, 122), MUREKKEP)):
        g = r.randint(330, 430); x = 320 - g / 2 + r.randint(-24, 24); c.kutu(x, y - 74, x + g, y, renk, 8); c.kutu(x + g - 20, y - 64, x + g + 6, y - 10, KREM, 3); c.kutu(x + 40, y - 74, x + 54, y, ALTIN); y -= 78
    c.poli(egri([(300, 232), (330, 120), (420, 40), (470, 20), (430, 110), (350, 200)]), KREM); c.cizgi([(300, 232), (440, 60)], (170, 140, 120), 4)

def i_kalp(c):
    c.poli(egri([(320, 640), (160, 480), (80, 340), (120, 210), (230, 180), (320, 270), (410, 180), (520, 210), (560, 340), (480, 480)], 14), (176, 34, 48))
    c.yayc(130, 220, 280, 400, 180, 275, (226, 104, 108), 12); n = [(60 + i * 26, 420 - i * 5 + 26 * math.sin(i * .9)) for i in range(21)]
    c.cizgi(n, MUREKKEP, 8)
    for i, (x, y) in enumerate(n[1::2]): c.poli([(x - 9, y), (x + (14 if i % 2 else -14), y - 30), (x + 9, y)], MUREKKEP)

def i_yali(c):
    c.kutu(90, 300, 550, 600, (150, 52, 56)); c.poli([(60, 304), (320, 170), (580, 304)], (92, 46, 48)); c.kutu(220, 250, 420, 600, (172, 66, 66)); c.poli([(200, 254), (320, 180), (440, 254)], (76, 38, 42))
    for y in (340, 470):
        for x in (115, 165, 240, 300, 360, 435, 485): c.kutu(x, y, x + 34, y + 76, (255, 222, 150), 4); c.cizgi([(x + 17, y), (x + 17, y + 76)], (92, 46, 48), 3)
    c.kutu(60, 596, 580, 622, KREM); c.poli([(0, 760)] + [(x, 626 + 9 * math.sin(x / 26)) for x in range(0, 641, 8)] + [(640, 760)], (52, 88, 112))
    for x in (130, 250, 330, 450): c.kutu(x, 650, x + 50, 656, (255, 222, 150)); c.kutu(x + 14, 686, x + 44, 691, (220, 190, 140))

IKON = {k[2:]: f for k, f in list(globals().items()) if k.startswith("i_")}


@lru_cache(None)
def ikon(ad):
    c = Cizim(640, 760); IKON[ad](c); return c.bitir()


@lru_cache(None)
def kadin(renk=MUREKKEP):
    c = Cizim(420, 760)
    c.poli(egri([(210, 235), (278, 268), (312, 330), (290, 440), (330, 600), (370, 800), (50, 800), (90, 600), (130, 440), (108, 330), (142, 268)]), renk)
    c.kutu(188, 190, 232, 275, renk, 10); c.oval(155, 95, 265, 228, renk); c.oval(172, 40, 248, 116, renk); return c.bitir()


# ---------- sahneler ----------
def _toz(im, t, r, n=26):
    d = random.Random(8)
    for _ in range(n):
        x, b, f, h = d.uniform(60, 1020), d.uniform(.5, 1.3), d.random(), d.uniform(.05, .12); u = (f + h * t) % 1
        koy(im, parilti(24, RENK[r][3], 230), x + 20 * math.sin(t + f * 9), 1230 - 1050 * u, b, math.sin(math.pi * u))


def _gok(im, r, x=760, y=470):
    koy(im, parilti(860, RENK[r][3], 190), x, y); c = _ay(RENK[r][3]); koy(im, c, x, y)


@lru_cache(None)
def _ay(renk):
    c = Cizim(200, 200); c.oval(0, 0, 200, 200, renk); return c.bitir()


def s_ikon(t, sure, s):
    r = s["renk"]; im = _zemin(r); koy(im, parilti(1400, RENK[r][3], 120), 540, 700); _toz(im, t, r)
    p = yay(ara(t, 0, .7), 1.3); g = parilti(700, (10, 4, 8), 150).resize((620, 90)); koy(im, g, 540, 1130, 1, ara(t, .2, .8))
    aci = 2.2 * math.sin(t * 1.3)
    koy(im, ikon(s["ikon"]), 540, 730 + 800 * (1 - p) + 9 * math.sin(t * 1.8), 1.06 + .05 * t / sure, aci=aci if s["ikon"] in ("kafes", "terazi", "mektup", "kalp") else 0)
    if s["ikon"] == "saat" and p > .9:
        d = Cizim(520, 520)
        for hz, uz, k in ((1.6, 190, 9), (.14, 125, 15)):
            a = t * hz - 1.2; d.cizgi([(260, 260), (260 + uz * math.cos(a), 260 + uz * math.sin(a))], MUREKKEP, k)
        d.oval(244, 244, 276, 276, TURUNCU); koy(im, d.bitir(), 540, 730 + 9 * math.sin(t * 1.8), 1.06 + .05 * t / sure)
    _taban(im, r); return im


def s_sehir(t, sure, s):
    r = s["renk"]; im = _zemin(r, 1235); _gok(im, r)
    koy(im, v.sehir(RENK[r][4], 4), 620 - 22 * t, 880); koy(im, v.sehir(RENK[r][5], 8), 480 - 46 * t, 1000)
    if s.get("kar"): v.kar(im, t, 70)
    if s.get("tren"): koy(im, v.tren(), -500 + 380 * t, 1165)
    k = s.get("kisi")
    if k:
        koy(im, parilti(1000, RENK[r][3], 170), 540, 1010)
        p = yum(ara(t, .2, 1)); a = v.adam_arka() if k in ("adam", "iki", "adamlar") else kadin()
        koy(im, a, 400 if k in ("iki", "adamlar") else 540, 1030 + 300 * (1 - p) + 3 * math.sin(t * 1.6), .68)
        if k in ("iki", "adamlar"): koy(im, kadin() if k == "iki" else v.adam_arka(), 680, 1040 + 300 * (1 - yum(ara(t, .6, 1.4))) + 3 * math.sin(t * 1.6 + 1), .66)
    im.paste(zemin(*RENK[r][:3], 1235).crop((0, 1250, W, H)), (0, 1250)); return im


def s_kalabalik(t, sure, s):
    r = s["renk"]; im = _zemin(r); koy(im, parilti(1100, RENK[r][3], 150), 540, 760); koy(im, v.sehir(RENK[r][4], 12, RENK[r][4]), 560 - 12 * t, 960)
    for i, (hiz, x0, olc) in enumerate(((210, -200, .95), (-240, 1250, .9), (190, -950, 1.0), (-200, 1900, .92), (230, -1700, .97), (-220, 2700, .9))):
        koy(im, (kadin if i % 3 == 2 else v.adam_arka)(RENK[r][5]), x0 + hiz * t, 960 + 9 * abs(math.sin(t * 5 + i)), olc)
    koy(im, kadin() if s.get("kisi") == "kadin" else v.adam_arka(), 540, 1000 + 400 * (1 - yum(ara(t, 0, .8))), 1.0); _taban(im, r); return im


def s_pencere(t, sure, s):
    r = s["renk"]; im = _zemin(r); koy(im, parilti(1500, (255, 206, 130), 130), 540, 700)
    c = _pencere(); koy(im, c, 540, 690, 1 + .03 * t / sure)
    koy(im, (kadin if s.get("kisi") == "kadin" else v.adam_arka)(), 540 + 5 * math.sin(t * .9), 1010 + 260 * (1 - yum(ara(t, .2, 1.1))), .86)
    if s.get("kar"): v.kar(im, t, 40)
    _taban(im, r); return im


@lru_cache(None)
def _pencere():
    c = Cizim(720, 900); c.kutu(0, 0, 720, 900, (70, 42, 38), 10); c.kutu(28, 28, 692, 872, (255, 214, 140), 4)
    ic = c.bitir(); ic.alpha_composite(v.sehir((226, 160, 96), 21, (255, 236, 190)).crop((200, 0, 864, 520)), (28, 352))
    d = Cizim(720, 900); d.kutu(350, 28, 370, 872, (70, 42, 38)); d.kutu(28, 330, 692, 350, (70, 42, 38))
    for s, x in ((1, 28), (-1, 692)): d.poli(egri([(x, 20), (x + s * 170, 20), (x + s * 120, 330), (x + s * 40, 560), (x + s * 90, 880), (x, 880)]), (150, 44, 54))
    ic.alpha_composite(d.bitir()); return ic


def s_profil(t, sure, s):
    r = s["renk"]; im = _zemin(r); p = yum(ara(t, 0, .8)); ic = zemin((22, 26, 58), (150, 62, 92)).convert("RGB"); d = ImageDraw.Draw(ic, "RGBA"); rn = random.Random(3)
    for i in range(110):
        x, y, b = rn.uniform(120, 960), rn.uniform(150, 1100), rn.uniform(1.2, 4.2); d.ellipse([x - b, y - b, x + b, y + b], fill=(255, 240, 214, max(30, int(150 + 100 * math.sin(t * 2.5 + i)))))
    ic = ic.convert("RGBA"); koy(ic, v.sehir((44, 22, 50), 6), 420 + 18 * t, 1060, .9); koy(ic, parilti(620, (255, 206, 150), 170), 490, 620)
    koy(ic, ikon(s["ikon"]), 490, 620 + 8 * math.sin(t * 1.5), .52 * yay(ara(t, .5, 1.3)), aci=3 * math.sin(t))
    pr = v.profil(); x, y = 540 - pr.width // 2, 730 - pr.height // 2 + int(200 * (1 - p)); kes = ic.crop((x, y, x + pr.width, y + pr.height)); kes.putalpha(pr.getchannel("A"))
    koy(im, parilti(1300, RENK[r][3], 120), 540, 700); im.alpha_composite(kes, (x, y)); im.paste(zemin(*RENK[r][:3], 1250), (0, 0), v.maske_gecis(1130, 1210)); return im


ORTAK = {"ikon": s_ikon, "sehir": s_sehir, "kalabalik": s_kalabalik, "pencere": s_pencere, "profil": s_profil}
