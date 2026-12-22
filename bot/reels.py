"""Animasyonlu Reels: kitap 3B dönerek ekrana gelir, ışık yansıması geçer, yazılar kayarak belirir,
arka planda parçacıklar süzülür, sonda kitapora.com düğmesi nabız gibi atar. 1080x1920, 30 fps."""
import math
import random
import shutil
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from gorsel import FONT_KALIN, PAGE, _genislik, _katsayi, _sar, font
from tema import isiklar, renk, top_susler

W, H, FPS = 1080, 1920, 30


def _ffmpeg():
    yol = shutil.which("ffmpeg")
    if not yol:  # yerelde: pip install imageio-ffmpeg
        import imageio_ffmpeg
        yol = imageio_ffmpeg.get_ffmpeg_exe()
    return yol


# --- yumuşatma eğrileri ---
def _kis(t):
    return max(0.0, min(1.0, t))


def ease_out(t):
    t = _kis(t)
    return 1 - (1 - t) ** 3


def ease_back(t, s=1.6):
    t = _kis(t) - 1
    return t * t * ((s + 1) * t + s) + 1


def _ilerleme(t, bas, son):
    return _kis((t - bas) / (son - bas))


# --- sabit katmanlar ---
def _arka_plan(r):
    yy, xx = np.mgrid[0:H, 0:W]
    a = np.clip(1 - np.sqrt((xx - 540) ** 2 + (yy - 930) ** 2) / 900, 0, 1) * r["parilti_guc"]
    arr = np.full((H, W, 3), r["zemin"], float)
    arr = arr * (1 - a[..., None]) + np.array(r["parilti"], float) * a[..., None]
    img = Image.fromarray(arr.astype(np.uint8)).convert("RGBA")
    ImageDraw.Draw(img).rectangle([30, 30, W - 30, H - 30], outline=r["cerceve"], width=3)
    return img


def _yazi_katmani(satirlar, f, renk, satir_araligi):
    d = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    gen = max(_genislik(d, s, f) for s in satirlar) + 20
    yuk = satir_araligi * len(satirlar) + 20
    img = Image.new("RGBA", (gen, yuk), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for i, s in enumerate(satirlar):
        b = d.textbbox((0, 0), s, font=f)
        d.text(((gen - (b[2] - b[0])) / 2 - b[0], i * satir_araligi + 6), s, font=f, fill=renk)
    return img


def _hap(metin, f, zemin, yazi, pad_x=34, pad_y=16):
    d = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    b = d.textbbox((0, 0), metin, font=f)
    tw, th = b[2] - b[0], b[3] - b[1]
    img = Image.new("RGBA", (tw + 2 * pad_x, th + 2 * pad_y), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([0, 0, img.width - 1, img.height - 1], radius=img.height // 2, fill=zemin)
    d.text((pad_x - b[0], pad_y - b[1]), metin, font=f, fill=yazi)
    return img


def _golge():
    img = Image.new("L", (900, 200), 0)
    ImageDraw.Draw(img).ellipse([90, 60, 810, 140], fill=170)
    return img.filter(ImageFilter.GaussianBlur(28))


def _koy(tuval, katman, cx, y, alfa=1.0, olcek=1.0):
    """Katmanı yatayda cx merkezli, üstü y olacak şekilde, saydamlık ve ölçekle yerleştirir."""
    if alfa <= 0.01 or olcek <= 0.01:
        return
    if abs(olcek - 1) > 0.005:
        katman = katman.resize((max(1, int(katman.width * olcek)), max(1, int(katman.height * olcek))), Image.BICUBIC)
    if alfa < 0.999:
        katman = katman.copy()
        katman.putalpha(katman.getchannel("A").point(lambda v: int(v * alfa)))
    tuval.alpha_composite(katman, (int(cx - katman.width / 2), int(y)))


# --- kitap ---
def _kitap(tuval, kapak, cx, ust, gen, yuk, donus, parlama, golge_renk=(90, 70, 50)):
    """donus: 0 = yandan (dar, güçlü perspektif), 1 = onaylanan 3B duruş. parlama: 0..1 ışık şeridi konumu (None = yok)."""
    g = gen * (0.18 + 0.82 * donus)
    k = 46 + (1 - donus) * 150
    kalinlik = 22 + (1 - donus) * 55
    x0 = cx - g / 2 - kalinlik / 2
    x1 = x0 + g
    y0, y1 = ust, ust + yuk
    on = [(x0, y0), (x1, y0 + k), (x1, y1 - k), (x0, y1)]
    sayfa = [(x1, y0 + k), (x1 + kalinlik, y0 + k + 14), (x1 + kalinlik, y1 - k - 14), (x1, y1 - k)]

    # gölge
    gl = _GOLGE.resize((int(_GOLGE.width * (0.45 + 0.55 * donus)), _GOLGE.height))
    golge = Image.new("RGBA", gl.size, golge_renk + (0,))
    golge.putalpha(gl)
    tuval.alpha_composite(golge, (int(cx - gl.width / 2 + 20), int(y1 - 95)))

    d = ImageDraw.Draw(tuval)
    d.polygon(sayfa, fill=PAGE + (255,))
    for i in range(1, 5):  # sayfa çizgileri
        yx = x1 + kalinlik * i / 5
        d.line([(yx, y0 + k + 14 * i / 5 + 4), (yx, y1 - k - 14 * i / 5 - 4)], fill=(200, 184, 150, 255), width=1)

    bx0, by0 = int(min(p[0] for p in on)), int(min(p[1] for p in on))
    bx1, by1 = int(math.ceil(max(p[0] for p in on))), int(math.ceil(max(p[1] for p in on)))
    bw, bh = max(1, bx1 - bx0), max(1, by1 - by0)
    yerel = [(x - bx0, y - by0) for x, y in on]
    cw, ch = kapak.size
    coeffs = _katsayi([(0, 0), (cw, 0), (cw, ch), (0, ch)], yerel)
    egik = kapak.transform((bw, bh), Image.PERSPECTIVE, coeffs, Image.BICUBIC)
    maske = Image.new("L", (bw, bh), 0)
    ImageDraw.Draw(maske).polygon(yerel, fill=255)

    # karartma: dönerken kapak biraz gölgede kalır
    if donus < 1:
        egik = Image.blend(egik, Image.new("RGB", egik.size, (20, 15, 10)), (1 - donus) * 0.45)
    # sırt gölgesi
    sirt = Image.new("L", (bw, bh), 0)
    ImageDraw.Draw(sirt).polygon([(yerel[0][0], yerel[0][1]), (yerel[0][0] + 24, yerel[0][1] + 4),
                                  (yerel[3][0] + 24, yerel[3][1] - 4), yerel[3]], fill=150)
    egik = Image.composite(Image.new("RGB", egik.size, (30, 22, 14)), egik, sirt.filter(ImageFilter.GaussianBlur(5)))
    # ışık şeridi
    if parlama is not None:
        serit = Image.new("L", (bw, bh), 0)
        sx = -bw * 0.4 + parlama * bw * 1.8
        ImageDraw.Draw(serit).polygon([(sx, 0), (sx + bw * 0.22, 0), (sx - bw * 0.18, bh), (sx - bw * 0.4, bh)], fill=120)
        serit = serit.filter(ImageFilter.GaussianBlur(18))
        egik = Image.composite(Image.new("RGB", egik.size, (255, 252, 240)), egik, serit)

    tuval.paste(egik, (bx0, by0), maske)


_GOLGE = _golge()


KONFETI_RENK = [(242, 140, 40), (255, 170, 60), (255, 118, 20), (255, 205, 90), (255, 255, 255), (230, 95, 30)]


def _konfeti_patlat(bas, x0, y0, adet, hiz, aci_min=0.0, aci_max=2 * math.pi, omur=3.0, rx=30, ry=30, renkler=None):
    """Bir konfeti patlaması: her parça (doğuş, x0, y0, vx, vy, gen, yuk, renk, dönüş hızı, başlangıç açısı, ömür)."""
    parcalar = []
    for _ in range(adet):
        a = random.uniform(aci_min, aci_max)
        v = random.uniform(0.35, 1.0) * hiz
        parcalar.append((bas, x0 + rx * math.cos(a) * random.uniform(0.8, 1.0), y0 + ry * math.sin(a) * random.uniform(0.8, 1.0),
                         v * math.cos(a), v * math.sin(a), random.uniform(14, 26), random.uniform(8, 14),
                         random.choice(renkler or KONFETI_RENK), random.uniform(4, 12), random.uniform(0, 6.28),
                         omur * random.uniform(0.75, 1.1)))
    return parcalar


def _konfeti_ciz(tuval, parcalar, t):
    d = ImageDraw.Draw(tuval, "RGBA")
    SURT, YERCEKIMI = 2.2, 900
    for bas, x0, y0, vx, vy, w, h, renk, donus, aci0, omur in parcalar:
        dt = t - bas
        if dt < 0 or dt > omur:
            continue
        surt = (1 - math.exp(-SURT * dt)) / SURT
        x = x0 + vx * surt + 25 * math.sin(dt * 3 + aci0)
        y = y0 + vy * surt + 0.5 * YERCEKIMI * dt * dt * 0.35
        aci = aci0 + donus * dt
        gw = w * abs(math.cos(dt * donus * 0.7)) + 2  # dönerek parlayan kağıt etkisi
        c, sn = math.cos(aci), math.sin(aci)
        kose = [(x + c * dx - sn * dy, y + sn * dx + c * dy) for dx, dy in
                ((-gw / 2, -h / 2), (gw / 2, -h / 2), (gw / 2, h / 2), (-gw / 2, h / 2))]
        alfa = int(255 * min(1.0, (omur - dt) / 0.6))
        d.polygon(kose, fill=renk + (alfa,))


def _isinlar(tuval, cx, cy, t, guc, renk_=(255, 196, 110), alfa=70):
    """Kitabın arkasında yavaşça dönen açık turuncu ışınlar."""
    if guc <= 0.01:
        return
    katman = Image.new("RGBA", tuval.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(katman)
    R, adet = 1500, 16
    for i in range(adet):
        a0 = t * 0.25 + i * 2 * math.pi / adet
        a1 = a0 + math.pi / adet * 0.55
        d.polygon([(cx, cy), (cx + R * math.cos(a0), cy + R * math.sin(a0)),
                   (cx + R * math.cos(a1), cy + R * math.sin(a1))], fill=renk_ + (int(alfa * guc),))
    tuval.alpha_composite(katman)


def _vurus(tuval, olcek):
    """Kamera 'vuruşu': görüntüyü kısa süre büyütüp ortadan kırpar."""
    if olcek <= 1.002:
        return tuval
    yw, yh = int(W * olcek), int(H * olcek)
    b = tuval.resize((yw, yh), Image.BILINEAR)
    x, y = (yw - W) // 2, (yh - H) // 2
    return b.crop((x, y, x + W, y + H))


MUZIK = Path(__file__).resolve().parent.parent / "muzik"


def muzik_sec(tema, baslik):
    """muzik/<tema>/ klasöründeki mp3'lerden birini seçer (kitaba göre değişir). Yoksa None: sessiz video."""
    parcalar = sorted((MUZIK / tema).glob("*.mp3"))
    if not parcalar:
        return None
    return parcalar[sum(map(ord, baslik)) % len(parcalar)]


def reels_video(kapak: Image.Image, baslik: str, kategori: str, cikti: Path, sure: float = 10.0,
                tema: str = "normal") -> Path:
    from datetime import date
    random.seed(baslik)
    r = renk(tema)
    yilbasi = tema == "yilbasi"
    arka = _arka_plan(r)
    kapak = kapak.convert("RGB").resize((620, 880), Image.LANCZOS)

    f_ust, f_bas, f_hap, f_cta = font(FONT_KALIN, 50), font(FONT_KALIN, 54), font(FONT_KALIN, 32), font(FONT_KALIN, 46)
    ust_yazi = _yazi_katmani([r["ust_yazi"]], f_ust, r["ust_renk"] + (255,), 60)
    bugun = date.today()
    yil = bugun.year + 1 if bugun.month == 12 else bugun.year
    final_yazi = _yazi_katmani([f"Mutlu Yıllar {yil}!"], font(FONT_KALIN, 64), r["ust_renk"] + (255,), 76)
    d = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    satirlar = [baslik] if _genislik(d, baslik, f_bas) <= 960 else _sar(d, baslik, font(FONT_KALIN, 46), 960, 2)
    bas_yazi = _yazi_katmani(satirlar, f_bas if len(satirlar) == 1 else font(FONT_KALIN, 46), r["baslik"] + (255,), 58)
    hap = _hap(kategori.replace("i", "İ").replace("ı", "I").upper(), f_hap, r["hap"] + (255,), r["hap_yazi"] + (255,))
    cta = _hap("kitapora.com", f_cta, r["cta"] + (255,), r["cta_yazi"] + (255,), pad_x=48, pad_y=24)
    alt_yazi = _yazi_katmani(["Sipariş için profildeki bağlantıya tıklayın"], font(FONT_KALIN, 30), r["aciklama_renk"] + (255,), 40)

    if yilbasi:  # kar: aşağı yağar
        parcaciklar = [(random.uniform(40, W - 40), random.uniform(0, H), random.uniform(2, 6.5),
                        -random.uniform(60, 160), (255, 255, 255), random.uniform(0, 6.28)) for _ in range(80)]
    else:
        parcaciklar = [(random.uniform(60, W - 60), random.uniform(0, H), random.uniform(3, 8),
                        random.uniform(25, 70), random.choice(r["parcacik"]), random.uniform(0, 6.28))
                       for _ in range(26)]

    KITAP_UST, KITAP_GEN, KITAP_YUK = 470, 640, 900
    MERKEZ = (W / 2, KITAP_UST + KITAP_YUK / 2)
    INIS = 1.5  # kitabın yerine oturduğu an
    kr = r["konfeti"]
    arka_konfeti = (_konfeti_patlat(INIS, *MERKEZ, 170, 1900, rx=300, ry=430, renkler=kr)
                    + _konfeti_patlat(5.6, *MERKEZ, 90, 1400, rx=300, ry=430, renkler=kr))
    on_konfeti = (_konfeti_patlat(3.0, 40, H - 260, 45, 1700, -math.pi * 0.47, -math.pi * 0.28, renkler=kr)
                  + _konfeti_patlat(3.0, W - 40, H - 260, 45, 1700, -math.pi * 0.72, -math.pi * 0.53, renkler=kr))
    FINAL = 7.0
    if yilbasi:  # "Mutlu Yıllar" anında üstten altın yağmuru
        on_konfeti += _konfeti_patlat(FINAL, W / 2, 190, 120, 1500, 0.15 * math.pi, 0.85 * math.pi, rx=260, ry=20, renkler=kr)
    kare_sayisi = int(sure * FPS)
    muzik = muzik_sec(tema, baslik)
    if muzik:  # müzik: baştan `sure` saniye, başta kısa açılış, sonda yumuşak kısılma
        ses_girdi = ["-ss", "0", "-t", str(sure), "-i", str(muzik)]
        ses_filtre = ["-af", f"afade=t=in:d=0.3,afade=t=out:st={sure - 1.5}:d=1.5"]
    else:
        ses_girdi = ["-f", "lavfi", "-i", "anullsrc=channel_layout=stereo:sample_rate=44100"]
        ses_filtre = []
    islem = subprocess.Popen([
        _ffmpeg(), "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        *ses_girdi, "-map", "0:v", "-map", "1:a", *ses_filtre,
        "-c:v", "libx264", "-profile:v", "high", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-t", str(sure), "-movflags", "+faststart", str(cikti),
    ], stdin=subprocess.PIPE)

    for n in range(kare_sayisi):
        t = n / FPS
        tuval = arka.copy()

        # süzülen parçacıklar
        pd = ImageDraw.Draw(tuval, "RGBA")
        for x, y, yc, hiz, p_renk, faz in parcaciklar:
            yy = (y - hiz * t) % H
            xx = x + 18 * math.sin(t * 0.9 + faz)
            a = int((150 if yilbasi else 70) + 50 * math.sin(t * 1.7 + faz))
            pd.ellipse([xx - yc, yy - yc, xx + yc, yy + yc], fill=p_renk + (a,))

        # ışınlar ve kitabın arkasındaki konfeti
        _isinlar(tuval, *MERKEZ, t, ease_out(_ilerleme(t, INIS - 0.1, INIS + 0.6)), r["isin"], r["isin_guc"])
        _konfeti_ciz(tuval, arka_konfeti, t)

        # üst yazı: yukarıdan kayarak
        UST_Y = 150 if yilbasi else 130
        p = ease_out(_ilerleme(t, 0.05, 0.6))
        if yilbasi and t >= FINAL - 0.3:  # başlık "Mutlu Yıllar"a dönüşür
            q = _ilerleme(t, FINAL - 0.3, FINAL)
            _koy(tuval, ust_yazi, W / 2, UST_Y, alfa=1 - q)
            pf = _ilerleme(t, FINAL - 0.1, FINAL + 0.45)
            _koy(tuval, final_yazi, W / 2, UST_Y - 14 - (final_yazi.height * (ease_back(pf, 2.0) - 1)) / 2,
                 alfa=min(1, pf * 2), olcek=ease_back(pf, 2.0) if pf > 0 else 0)
        else:
            _koy(tuval, ust_yazi, W / 2, UST_Y - 60 * (1 - p), alfa=p)
        if yilbasi:  # göz kırpan ışıklar ve sallanan toplar
            tuval.alpha_composite(isiklar((W, 140), t))
            tuval.alpha_composite(top_susler((W, 260), salinim=0.12 * math.sin(t * 2.2)))

        # kitap: aşağıdan yaylanarak gelir ve döner
        p_gir = _ilerleme(t, 0.3, INIS)
        dy = (1 - ease_back(p_gir, 1.4)) * 1100
        donus = ease_out(p_gir)
        if t > INIS:  # hafif süzülme ve salınım
            dy = -14 * math.sin((t - INIS) * 2.4)
            donus = 1 - 0.08 * (0.5 - 0.5 * math.cos((t - INIS) * 2.0))
        parlama = None
        for bas in (INIS + 0.1, 5.6):
            if bas <= t <= bas + 0.7:
                parlama = ease_out((t - bas) / 0.7)
        _kitap(tuval, kapak, W / 2, KITAP_UST + dy, KITAP_GEN, KITAP_YUK, donus, parlama, r["golge"])

        # başlık
        p = ease_out(_ilerleme(t, 1.4, 2.0))
        _koy(tuval, bas_yazi, W / 2, 230 + 50 * (1 - p), alfa=p)

        # kategori hapı: zıplayarak büyür
        p = _ilerleme(t, 2.0, 2.5)
        _koy(tuval, hap, W / 2, 1420 + (1 - p) * 20, alfa=min(1, p * 2), olcek=ease_back(p, 2.2) if p > 0 else 0)

        # kitapora.com düğmesi: gelir, sonra nabız gibi atar
        p = _ilerleme(t, 2.8, 3.3)
        nabiz = 1 + 0.07 * max(0.0, math.sin((t - 3.3) * 6.0)) if t > 3.3 else 1
        olcek = (ease_back(p, 2.0) if p > 0 else 0) * nabiz
        _koy(tuval, cta, W / 2, 1600 - (cta.height * (olcek - 1)) / 2, alfa=min(1, p * 2), olcek=olcek)
        p = ease_out(_ilerleme(t, 3.3, 3.8))
        _koy(tuval, alt_yazi, W / 2, 1735 + 20 * (1 - p), alfa=p)

        # önde, alt köşelerden konfeti topları
        _konfeti_ciz(tuval, on_konfeti, t)

        # kamera vuruşları
        olcek = 1.0
        for bas, guc in ((INIS, 0.055), (3.0, 0.03), (5.6, 0.03)) + (((FINAL, 0.04),) if yilbasi else ()):
            if bas <= t <= bas + 0.35:
                olcek = max(olcek, 1 + guc * (1 - ease_out((t - bas) / 0.35)))
        tuval = _vurus(tuval, olcek)

        # son 0.4 sn: hafif kararma
        if t > sure - 0.4:
            tuval = Image.blend(tuval, Image.new("RGBA", tuval.size, r["zemin"] + (255,)), (t - (sure - 0.4)) / 0.4 * 0.5)

        islem.stdin.write(tuval.convert("RGB").tobytes())
    islem.stdin.close()
    if islem.wait() != 0:
        raise RuntimeError("Video oluşturulamadı")
    return cikti
