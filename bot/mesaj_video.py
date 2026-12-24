"""'Kitabın Sana Mesaj Atsaydı' serisi: sohbet videosu. mesaj_reels(bolum, kapaklar, cikti, video_kapagi)
Bölümler mesaj/NN.json dosyalarında. Ses efektleri ve fon müziği kodla üretilir (telifsiz)."""
import math, os, random, subprocess, tempfile
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

import sesli_video as v
from sesli_video import ALTIN, FF, FPS, H, KREM, MUREKKEP, SR, TURUNCU, W, Cizim, ara, koy, parilti, yay, yum, zemin

GECE_U, GECE_A = (34, 40, 72), (14, 16, 32)
YESIL = (22, 48, 46)  # Kitapora koyu yeşili
GIDEN, GELEN, DUVAR = (255, 226, 190), (255, 255, 255), (242, 234, 220)
_os = v.U + "open-sans/OpenSans-"
YAZI = {"n": v._font(_os + "Regular.ttf", "C:/Windows/Fonts/segoeui.ttf"), "y": v._font(_os + "SemiBold.ttf", _os + "Semibold.ttf", "C:/Windows/Fonts/seguisb.ttf"),
        "k": v._font(_os + "Bold.ttf", "C:/Windows/Fonts/segoeuib.ttf")}
f_ = lru_cache(None)(lambda ad, b: ImageFont.truetype(YAZI[ad], b))
# telefon gövdesi ve sohbet alanı
TX, TY, TG, TYK = 80, 210, 920, 1440
AX, AY, AG, AYK = TX + 18, TY + 218, TG - 36, 1078


def satirla(metin, f, maks):
    s, o = "", []
    for k in metin.split():
        y = (s + " " + k).strip()
        if f.getlength(y) > maks and s: o.append(s); s = k
        else: s = y
    return o + [s]


@lru_cache(None)
def balon(kim, metin, saat, ad=None, renk=None):
    f, fs = f_("n", 47), f_("n", 27); st = satirla(metin, f, 580 if ad else 650); sen = kim == "sen"; bas = 46 if ad else 0
    son = f.getlength(st[-1]); ek = 125 if sen else 90; g = max(max(f.getlength(x) for x in st), son + ek if son + ek <= (610 if ad else 680) else 0, f_('k', 34).getlength(ad) if ad else 0)
    alt = 0 if son + ek <= max(g, 1) + 1 else 34
    w, h = int(g) + 56, len(st) * 60 + 38 + alt + bas; c = Cizim(w + 24, h + 8); x0 = 0 if sen else 20
    c.kutu(x0 + 1, 4, x0 + w + 1, h + 5, (120, 100, 80, 60), 26); r = GIDEN if sen else GELEN; c.kutu(x0, 0, x0 + w, h, r, 26)
    c.poli([(x0 + w - 30, 0), (x0 + w + 18, 0), (x0 + w - 4, 28)] if sen else [(x0 + 30, 0), (x0 - 18, 0), (x0 + 4, 28)], r)
    im = c.bitir(); d = ImageDraw.Draw(im)
    if ad: d.text((x0 + 28, 36), ad, font=f_('k', 34), fill=tuple(renk), anchor="lm")
    for i, s in enumerate(st): d.text((x0 + 28, 47 + bas + i * 60), s, font=f, fill=(32, 28, 30), anchor="lm")
    xs = x0 + w - (62 if sen else 22); d.text((xs, h - 23), saat, font=fs, fill=(134, 122, 112), anchor="rm")
    if sen:
        for o in (0, 11): d.line([(xs + 8 + o, h - 23), (xs + 15 + o, h - 15), (xs + 29 + o, h - 33)], fill=(226, 112, 24), width=3, joint="curve")
    return im


def ciz_balon(b, x):
    u = b.get("uyeler", {}).get(x[3]); return balon(x[3], x[4], x[5], u and u["ad"], u and tuple(u["renk"]))


@lru_cache(None)
def avatar(yol, renk, cap=78):
    """Üyenin profil resmi: kitap kapağının üst kısmı."""
    k = Image.open(yol).convert("RGB"); g = k.width; k = k.crop((0, int(k.height * .12), g, int(k.height * .12) + g)).resize((cap * 2 - 12,) * 2, Image.LANCZOS)
    m = Image.new("L", (cap * 2,) * 2, 0); ImageDraw.Draw(m).ellipse([6, 6, cap * 2 - 7, cap * 2 - 7], fill=255); o = Image.new("RGBA", (cap * 2,) * 2, (0, 0, 0, 0))
    ImageDraw.Draw(o).ellipse([0, 0, cap * 2 - 1, cap * 2 - 1], fill=renk + (255,)); z = Image.new("RGB", o.size); z.paste(k, (6, 6)); o.paste(z, (0, 0), m); return o.resize((cap, cap), Image.LANCZOS)


@lru_cache(None)
def grup_resmi():
    c = Cizim(100, 100); c.oval(0, 0, 100, 100, ALTIN); c.oval(4, 4, 96, 96, (250, 238, 224))
    for x, y0, r in ((24, 30, (0, 118, 138)), (38, 24, TURUNCU), (52, 34, (168, 38, 66)), (66, 28, (40, 84, 176))): c.kutu(x, y0, x + 12, 74, r, 2)
    c.kutu(18, 74, 84, 79, (92, 46, 48), 2); return c.bitir()


def yaziyor(t):
    c = Cizim(150, 84); c.kutu(20, 0, 146, 78, GELEN, 28); c.poli([(50, 0), (2, 0), (24, 28)], GELEN)
    for i in range(3):
        y = 40 - 9 * max(0, math.sin(t * 9 - i * .9)); c.oval(48 + i * 26, y - 8, 64 + i * 26, y + 8, (150, 140, 134))
    return c.bitir()


def zaman_cizelgesi(b):
    """[(tür, başlangıç, gönderim, kim, metin, saat)] ve toplam süre. İlk mesaj bildirimle gelir."""
    o, t = [], 2.5; sa, dk = map(int, b["saat"].split(":")); o.append((0, .35, .35, *b["mesajlar"][0], b["saat"])); t += .5 + .02 * len(b["mesajlar"][0][1])
    for i, (kim, m) in enumerate(b["mesajlar"][1:], 1):
        if i in (4, 7): dk += 1
        yaz = min(1.35, .55 + .014 * len(m)); g = t + yaz
        o.append((i, t, g, kim, m, f"{(sa + dk // 60) % 24:02}:{dk % 60:02}")); t = g + .55 + .036 * len(m) + (.5 if i == b.get("karart") else 0)
    son = t + .35
    return o, son, son + 5.2


@lru_cache(None)
def govde():
    """Telefon: çerçeve, durum çubuğu, başlık ve yazma alanı."""
    c = Cizim(TG, TYK); c.kutu(0, 0, TG, TYK, (12, 12, 16), 78); c.kutu(18, 18, TG - 18, TYK - 18, DUVAR, 62)
    c.kutu(18, 18, TG - 18, 218, YESIL, 62); c.kutu(18, 120, TG - 18, 218, YESIL); c.kutu(TG / 2 - 90, 32, TG / 2 + 90, 64, (12, 12, 16), 16)
    c.kutu(TG - 118, 42, TG - 74, 62, KREM, 5); c.kutu(TG - 72, 48, TG - 68, 56, KREM)
    for i in range(4): c.kutu(TG - 176 + i * 12, 58 - i * 5, TG - 168 + i * 12, 62, KREM, 1)
    c.cizgi([(74, 128), (54, 148), (74, 168)], KREM, 6)
    c.oval(100, 100, 196, 196, (92, 104, 100)); c.oval(128, 116, 168, 156, KREM); c.d.pieslice([112 * 2, 160 * 2, 184 * 2, 232 * 2], 180, 360, fill=KREM); c.d.arc([200, 200, 392, 392], 0, 360, fill=ALTIN, width=6)
    x = TG - 150; c.kutu(x - 50, 132, x - 4, 164, KREM, 7); c.poli([(x, 148), (x + 20, 134), (x + 20, 162)], KREM)
    for y in (132, 148, 164): c.oval(TG - 76, y - 4, TG - 68, y + 4, KREM)
    c.kutu(18, 1296, TG - 18, 1360, (248, 243, 234)); c.kutu(18, 1296, TG - 18, TYK - 18, (248, 243, 234), 62); c.kutu(TG / 2 - 130, TYK - 38, TG / 2 + 130, TYK - 30, (60, 54, 54), 4)
    c.kutu(44, 1312, TG - 150, 1392, (255, 255, 255), 40); c.oval(TG - 130, 1310, TG - 46, 1394, TURUNCU); x = TG - 88; c.poli([(x - 20, 1332), (x + 26, 1352), (x - 20, 1372), (x - 11, 1352)], (255, 255, 255))
    return c.bitir()


@lru_cache(None)
def duvar():
    """Sohbet zemini: soluk kitap ve ayraç deseni."""
    c = Cizim(AG, AYK, DUVAR + (255,)); r = random.Random(5); k = (230, 219, 201)
    for yi, y in enumerate(range(50, AYK, 150)):
        for x in range(60 + (yi % 2) * 80, AG, 165):
            if r.random() < .5: c.cizgi([(x - 30, y - 12), (x, y - 4), (x + 30, y - 12), (x + 30, y + 18), (x, y + 26), (x - 30, y + 18), (x - 30, y - 12)], k, 4); c.cizgi([(x, y - 4), (x, y + 26)], k, 4)
            else: c.cizgi([(x - 10, y - 22), (x + 12, y - 22), (x + 12, y + 24), (x + 1, y + 12), (x - 10, y + 24), (x - 10, y - 22)], k, 4)
    return c.bitir()


def telefon(b, klasor, o, t):
    im = govde().copy(); d = ImageDraw.Draw(im); simdi = [x for x in o if x[1] <= t < x[2]]; yazan = simdi[0] if simdi else None
    d.text((70, 52), [x for x in o if x[2] <= max(t, .36)][-1][5], font=f_("y", 28), fill=KREM, anchor="lm")
    uye = b.get("uyeler", {}); sol = 14 + (82 if uye else 0)
    if uye: im.alpha_composite(grup_resmi(), (98, 98))
    alt_yazi = ((uye[yazan[3]]["ad"] + " yazıyor...") if uye else "yazıyor...") if yazan and yazan[3] != "sen" else "çevrimiçi"
    if uye and yazan and yazan[3] != "sen":
        ad = uye[yazan[3]]["ad"]
        while f_("n", 30).getlength(ad + "... yazıyor...") > 465: ad = ad[:-1]
        alt_yazi = (ad if ad == uye[yazan[3]]["ad"] else ad.rstrip() + "...") + " yazıyor..."
    if uye and alt_yazi == "çevrimiçi":
        alt_yazi = ", ".join(u["ad"] for u in uye.values())
        while f_("n", 30).getlength(alt_yazi + "...") > 465: alt_yazi = alt_yazi[:-1]
        alt_yazi = alt_yazi.rstrip(", ") + "..."
    d.text((216, 130), b["kisi"], font=f_("y", 42), fill=KREM, anchor="lm")
    d.text((216, 175), alt_yazi, font=f_("n", 30), fill=(255, 190, 120) if yazan and yazan[3] != "sen" else (178, 194, 188), anchor="lm")
    if yazan and yazan[3] == "sen":  # klavyede yazılıyor
        m = yazan[4]; m = m[:max(1, int(len(m) * ara(t, yazan[1], yazan[2] - .12)))]
        while f_("n", 40).getlength(m) > 640: m = m[1:]
        d.text((76, 1351), m + ("|" if int(t * 4) % 2 else ""), font=f_("n", 40), fill=(40, 34, 36), anchor="lm")
    else: d.text((76, 1351), "Mesaj", font=f_("n", 40), fill=(164, 154, 146), anchor="lm")
    # yerleşim ve kaydırma
    y, yer, onceki, olay = 96, [], None, []
    for x in o:
        y += 12 if onceki == x[3] else 26
        if x[3] != "sen" and x[0]: olay.append((x[1], y + 84))
        yer.append(y); y += ciz_balon(b, x).height; olay.append((x[2], y)); onceki = x[3]
    kay = 0.0
    for te, alt in olay:
        if t >= te: kay += (max(0, alt + 34 - AYK) - kay) * yum((t - te) / .28)
    a = duvar().copy(); da = ImageDraw.Draw(a); da.rounded_rectangle([AG / 2 - 80, 24 - kay, AG / 2 + 80, 76 - kay], 18, fill=(255, 250, 240)); da.text((AG / 2, 49 - kay), "Bugün", font=f_("y", 28), fill=(120, 108, 100), anchor="mm")
    for sira, (x, yy) in enumerate(zip(o, yer)):
        e = None
        if t >= x[2]: e = ciz_balon(b, x); p = yay(ara(t, x[2], x[2] + .22), 1.4) if x[0] else 1
        elif t >= x[1] and x[3] != "sen": e = yaziyor(t); p = yum(ara(t, x[1], x[1] + .15))
        if e is None: continue
        sag = x[3] == "sen"; w0 = e.width
        if abs(p - 1) > .004: e = e.resize((max(1, int(e.width * (.6 + .4 * p))), max(1, int(e.height * (.6 + .4 * p)))), Image.BILINEAR)
        px, py = (AG - 22 - e.width if sag else sol), int(yy - kay)
        if uye and not sag and (sira == 0 or o[sira - 1][3] != x[3]) and -80 < py < AYK:
            r = avatar(str(Path(klasor) / f"kapak-{x[3]}.png"), tuple(uye[x[3]]["renk"])); a.alpha_composite(r, (12, max(0, py)), (0, max(0, -py)))
        if py < AYK and py + e.height > 0: a.alpha_composite(e, (px, max(0, py)), (0, max(0, -py)))
    im.paste(a, (AX - TX, AY - TY)); return im


@lru_cache(None)
def _arka(ust, alt):
    im = zemin(ust, alt).copy(); koy(im, parilti(1500, tuple(min(255, c + 110) for c in ust), 80), 540, 760); koy(im, parilti(900, (255, 170, 80), 70), 180, 1700); return im


def arka(b, t):
    im = _arka(*map(tuple, b.get("zemin", (GECE_U, GECE_A)))).copy(); v.kar(im, t * .5, 34, H, (222, 222, 232)); return im


@lru_cache(None)
def bildirim(b_kisi, metin):
    f = f_("n", 46); st = satirla(metin, f, 700); h = 150 + 58 * len(st); c = Cizim(960, h + 16); c.kutu(4, 8, 956, h + 12, (0, 0, 0, 90), 48); c.kutu(0, 0, 956, h, (250, 244, 236), 48)
    c.kutu(32, 32, 116, 116, YESIL, 22); c.kutu(50, 54, 98, 86, KREM, 10); c.poli([(58, 82), (76, 82), (58, 100)], KREM)
    im = c.bitir(); d = ImageDraw.Draw(im); d.text((144, 58), b_kisi, font=f_("k", 42), fill=(30, 26, 28), anchor="lm"); d.text((918, 58), "şimdi", font=f_("n", 32), fill=(140, 130, 124), anchor="rm")
    d.text((144, 98), "1 yeni mesaj", font=f_("n", 30), fill=(150, 140, 132), anchor="lm")
    for i, s in enumerate(st): d.text((144, 160 + i * 58), s, font=f, fill=(40, 34, 36), anchor="lm")
    return im


def orta(im, metin, y, f, renk, alfa=1.0, dy=0):
    k = Image.new("RGBA", (W, 130), (0, 0, 0, 0)); ImageDraw.Draw(k).text((W / 2, 65), metin, font=f, fill=renk, anchor="mm"); koy(im, k, W / 2, y + dy, 1, alfa)


def marka(im): e = v.marka(); im.alpha_composite(e, ((W - e.width) // 2, 106))


def kare(b, klasor, t):
    o, son, toplam = zaman_cizelgesi(b); im = arka(b, t)
    if t < 2.5:  # kanca: kilit ekranı + bildirim
        q = ara(t, 2.05, 2.45); cik = 1 - yum(q)
        ks = satirla(b["kanca"], f_("k", 92), 940)
        for i, s in enumerate(ks): orta(im, s, (440 if len(ks) < 3 else 345) + i * 112, f_("k", 92), KREM, cik)
        titre = 9 * math.sin(t * 75) * (1 - ara(t, .35, .85)) if t > .35 else 0; p = yay(ara(t, .2, .55), 1.3)
        n = bildirim(b["kisi"], (b["uyeler"][b["mesajlar"][0][0]]["ad"] + ": " if b.get("uyeler") else "") + b["mesajlar"][0][1]); koy(im, n, 540 + titre, 900 + 500 * (1 - p), 1 + .02 * math.sin(t * 4), min(1, ara(t, .2, .35)) * cik)
        orta(im, "KİTABIN SANA MESAJ ATSAYDI", 1190, f_("y", 46), (255, 190, 120), ara(t, .7, 1.0) * cik); orta(im, f"Bölüm {b['bolum']}", 1256, f_("n", 40), (190, 196, 220), ara(t, .85, 1.15) * cik)
        if q > 0: koy(im, telefon(b, klasor, o, 2.5), W / 2, TY + TYK / 2 + 1700 * (1 - yum(q)))
    elif t < son + .5:
        q = ara(t, son, son + .5); koy(im, telefon(b, klasor, o, min(t, son)), W / 2, TY + TYK / 2 + 1750 * q * q)
    k = b.get("karart")
    if k is not None and t < son:  # o mesaj gelince ekran bir an kararır
        g = o[k][2]; a = max(0, 1 - abs(t - g - .28) / .34) * .82 if t > g - .06 else 0
        if a > 0: im = Image.blend(im, Image.new("RGBA", im.size, (4, 4, 10, 255)), a)
    if t >= son + .25:
        u = t - son - .25; koy(im, parilti(1500, (255, 190, 120), 130), 540, 760, 1, ara(u, 0, .6)); p = yay(ara(u, .05, .85), 1.2)
        for i, s in enumerate(satirla(b["cagri"], f_("k", 84), 960)): orta(im, s, 268 + i * 100, f_("k", 84), KREM, ara(u, .5, .9), 20 * (1 - yum(ara(u, .5, .9))))
    if t >= son + .25 and b.get("uyeler"):  # grup: bütün kapaklar rafa dizilir gibi gelir
        ad = list(b["uyeler"]); ust = (len(ad) + 1) // 2
        for i, k_ in enumerate(ad):
            sr, sn, ks = (0, ust, i) if i < ust else (1, len(ad) - ust, i - ust); p = yay(ara(u, .1 + i * .12, .75 + i * .12), 1.2)
            koy(im, v.kitap3b(str(Path(klasor) / f"kapak-{k_}.png")), 540 + (ks - (sn - 1) / 2) * 318, 690 + sr * 450 + 1400 * (1 - p) + 6 * math.sin(t * 2 + i), .45, 1, 1.6 * math.sin(t * 1.3 + i))
    elif t >= son + .25:
        koy(im, v.kitap3b(str(Path(klasor) / "kapak.png")), 540, 790 + 1300 * (1 - p) + 8 * math.sin(t * 2), .92, 1, 1.8 * math.sin(t * 1.3))
        orta(im, b["kitap"], 1300, f_("k", 66), KREM, ara(u, .8, 1.2)); orta(im, b["yazar"], 1374, f_("n", 46), (200, 204, 226), ara(u, .9, 1.3))
    if t >= son + .25:
        q = ara(u, 1.3, 1.75)
        if q > 0: koy(im, v.dugme(), 540, 1500, yay(q, 2) * (1 + .03 * math.sin(t * 5)), min(1, q * 2))
    marka(im); return im.convert("RGB")


# ---------- ses ----------
def ses(b, cikti):
    o, son, toplam = zaman_cizelgesi(b); N = int(toplam * SR); y = np.zeros(N + SR * 4); r = np.random.default_rng(4)
    def ekle(t, d, g=1.0): i = int(t * SR); y[i:i + len(d)] += d[:len(y) - i] * g
    def ton(f, sure, azal, h2=.2): tt = np.arange(int(sure * SR)) / SR; return (np.sin(math.tau * f * tt) + h2 * np.sin(2 * math.tau * f * tt)) * np.exp(-tt * azal) * np.minimum(1, tt / .004)
    def pat(f0, f1, sure=.09): tt = np.arange(int(sure * SR)) / SR; return np.sin(math.tau * np.cumsum(np.linspace(f0, f1, len(tt))) / SR) * np.sin(np.pi * tt / sure)
    tt = np.arange(int(.42 * SR)) / SR; ekle(.35, np.sin(math.tau * 155 * tt) * (np.sin(math.tau * 26 * tt) > -.2) * .35)  # titreşim
    for k, f in ((0, 880), (.13, 1174.7)): ekle(.38 + k, ton(f, .7, 7), .4)
    for x in o[1:]:
        if x[3] == "sen":
            for q in np.arange(x[1], x[2] - .12, .085): ekle(q + r.uniform(0, .02), r.normal(0, 1, 500) * np.exp(-np.arange(500) / 70), .05)
            ekle(x[2], pat(420, 860), .34)
        else: ekle(x[2], pat(760, 520), .36); ekle(x[2] + .05, ton(1046, .3, 14), .12)
    # fon: alçak gerilim sesi, saat tıkırtısı, seyrek notalar
    t = np.arange(len(y)) / SR; fon = (.5 * np.sin(math.tau * 55 * t) + .35 * np.sin(math.tau * 82.6 * t) + .22 * np.sin(math.tau * 110.7 * t)) * (.7 + .3 * np.sin(math.tau * .11 * t)) * .1
    if b.get("ruh") == "neseli":  # neşeli: yumuşak, zıplayan tahta çalgı tınısı
        fon *= 0; dz = (60, 67, 64, 67, 57, 64, 60, 64, 53, 60, 57, 60, 55, 62, 59, 62)
        for i, q in enumerate(np.arange(.95, toplam - 1.2, .27)):
            if i % 8 != 7: ekle(q, ton(440 * 2 ** ((dz[(i // 2) % 16] + (12 if i % 2 else 0) - 69) / 12), .5, 11, .35), .085 if i % 2 else .12)
    if b.get("karart") is not None: g = o[b["karart"]][2]; fon *= 1 - .95 * np.clip(1 - np.abs(t - g - .45) / .5, 0, 1); ekle(g, ton(46, 1.6, 2.6, .5), .75)
    if b.get("ruh") == "sicak":  # yavaş, yumuşak piyano
        fon *= 0; ak = ((57, 64, 69, 72), (53, 60, 65, 69), (48, 55, 64, 67), (55, 62, 67, 71))
        for i, q in enumerate(np.arange(.95, toplam - 1.5, .48)): ekle(q, ton(440 * 2 ** ((ak[(i // 8) % 4][(0, 2, 1, 3, 2, 1, 3, 2)[i % 8]] - 69) / 12), 2.6, 1.7, .25), .1)
    gergin = b.get("ruh", "gergin") == "gergin"
    for i, q in enumerate(np.arange(2.5, son if gergin else 0, .5)): ekle(q, r.normal(0, 1, 260) * np.exp(-np.arange(260) / 28), .055 if i % 2 else .085)
    for i, q in enumerate(np.arange(2.5, son - .5 if gergin else 0, 2.0)): ekle(q, ton((440, 523.3, 415.3, 329.6)[i % 4], 2.6, 1.6, .3), .075)
    for f in (220, 261.6, 329.6, 440) if gergin else (261.6, 329.6, 392, 523.3): ekle(son + .3, ton(f, 4.5, .8, .3), .13)
    y = (y + fon)[:N]; tn = t[:N]; y *= np.clip(tn / .05, 0, 1) * np.clip((toplam - tn) / 1.0, 0, 1); (y * .8 / np.abs(y).max()).astype(np.float32).tofile(cikti)


def parca(a):
    b, klasor, n0, n1, cikti = a; p = v.kodla(cikti, 18)
    for n in range(n0, n1): p.stdin.write(kare(b, klasor, n / FPS).tobytes())
    p.stdin.close(); assert p.wait() == 0; return cikti


def mesaj_reels(b, kapaklar, cikti, video_kapagi):
    """b: bölüm sözlüğü. kapaklar: kapak.png ya da grup için kapak-<anahtar>.png dosyalarının klasörü."""
    kapaklar = str(kapaklar); o, son, toplam = zaman_cizelgesi(b); n = int(toplam * FPS); isci = max(2, min(7, os.cpu_count() or 2)); dilim = isci * 3
    with tempfile.TemporaryDirectory() as g, ProcessPoolExecutor(isci) as ex:
        g = Path(g); f = ex.map(parca, [(b, kapaklar, n * i // dilim, n * (i + 1) // dilim, str(g / f"p{i:02}.mp4")) for i in range(dilim)]); ses(b, g / "ses.f32"); y = list(f)
        (g / "l.txt").write_text("".join(f"file '{Path(x).as_posix()}'\n" for x in y))
        subprocess.run([FF, "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(g / "l.txt"), "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", str(g / "ses.f32"), "-c:v", "copy", "-af", "loudnorm=I=-16:TP=-1.5:LRA=11",
                        "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-ac", "2", "-shortest", "-movflags", "+faststart", str(cikti)], check=True)
    kare(b, kapaklar, 1.5).save(video_kapagi, quality=92)
    return cikti
