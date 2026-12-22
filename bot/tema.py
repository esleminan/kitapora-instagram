"""Görsel temaları. Yılbaşı teması 19 Aralık – 1 Ocak arasında kendiliğinden açılır.
Elle seçmek için: TEMA=normal veya TEMA=yilbasi ortam değişkeni."""
import math
import os
import random
from datetime import date, datetime, timedelta, timezone

from PIL import Image, ImageDraw, ImageFilter

ALTIN = (226, 186, 92)
KIRMIZI = (196, 36, 52)
KREM = (250, 240, 220)

TEMALAR = {
    "normal": {
        "zemin": (241, 228, 188), "parilti": (252, 246, 222), "parilti_guc": 0.6,
        "cerceve": (242, 140, 40), "baslik": (22, 48, 46), "marka": (22, 48, 46),
        "kurdele": (242, 140, 40), "hap": (242, 140, 40), "hap_yazi": (255, 255, 255),
        "golge": (110, 90, 70), "ust_yazi": "Bugünün kitap önerisi", "ust_renk": (22, 48, 46),
        "alt_renk": (242, 140, 40), "cta": (22, 48, 46), "cta_yazi": (255, 255, 255),
        "aciklama_renk": (74, 60, 46), "isin": (255, 196, 110), "isin_guc": 70,
        "parcacik": [(242, 140, 40), (255, 255, 255), (255, 214, 150)],
        "konfeti": [(242, 140, 40), (255, 170, 60), (255, 118, 20), (255, 205, 90), (255, 255, 255), (230, 95, 30)],
        "yansima": 0.2,
    },
    "yilbasi": {
        "zemin": (14, 48, 40), "parilti": (40, 104, 82), "parilti_guc": 0.75,
        "cerceve": ALTIN, "baslik": KREM, "marka": ALTIN,
        "kurdele": KIRMIZI, "hap": KIRMIZI, "hap_yazi": (255, 255, 255),
        "golge": (0, 0, 0), "ust_yazi": "Yeni yıla yeni bir kitap", "ust_renk": ALTIN,
        "alt_renk": ALTIN, "cta": ALTIN, "cta_yazi": (14, 48, 40),
        "aciklama_renk": KREM, "isin": (240, 200, 110), "isin_guc": 38,
        "parcacik": [(255, 255, 255)],
        "konfeti": [ALTIN, (245, 215, 130), KIRMIZI, (230, 70, 80), (255, 255, 255), (200, 205, 215)],
        "yansima": 0.12,
    },
}


def aktif_tema(gun: date | None = None) -> str:
    secim = os.environ.get("TEMA", "").strip().lower()
    if secim in TEMALAR:
        return secim
    gun = gun or datetime.now(timezone(timedelta(hours=3))).date()
    if (gun.month == 12 and gun.day >= 19) or (gun.month == 1 and gun.day <= 1):
        return "yilbasi"
    return "normal"


def renk(tema: str) -> dict:
    return TEMALAR[tema]


# --- yılbaşı süsleri ---
def kar(boyut, tohum=7, adet=150, buyuk=12):
    """Sabit kar taneleri ve bulanık ışık noktaları (RGBA katman)."""
    w, h = boyut
    rnd = random.Random(tohum)
    katman = Image.new("RGBA", boyut, (0, 0, 0, 0))
    bokeh = Image.new("RGBA", boyut, (0, 0, 0, 0))
    bd = ImageDraw.Draw(bokeh)
    for _ in range(buyuk):
        x, y, r = rnd.uniform(0, w), rnd.uniform(0, h), rnd.uniform(14, 30)
        bd.ellipse([x - r, y - r, x + r, y + r], fill=(255, 240, 200, rnd.randint(25, 45)))
    katman.alpha_composite(bokeh.filter(ImageFilter.GaussianBlur(6)))
    d = ImageDraw.Draw(katman)
    for _ in range(adet):
        x, y, r = rnd.uniform(0, w), rnd.uniform(0, h), rnd.uniform(1.5, 4.2)
        d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 255, rnd.randint(90, 220)))
    return katman


def _tel_y(x, w, ust=30, sarkma=45):
    u = (x - w / 2) / (w / 2 - 40)
    return ust + sarkma * (1 - u * u)


AMPUL = [ALTIN, KIRMIZI, (255, 250, 235), (120, 200, 140)]


def isiklar(boyut, t=None, ust=30, sarkma=45):
    """Üstte sarkan yılbaşı ışıkları. t verilirse ampuller göz kırpar."""
    w = boyut[0]
    katman = Image.new("RGBA", boyut, (0, 0, 0, 0))
    isik = Image.new("RGBA", boyut, (0, 0, 0, 0))
    d, gd = ImageDraw.Draw(katman), ImageDraw.Draw(isik)
    noktalar = [(x, _tel_y(x, w, ust, sarkma)) for x in range(40, w - 39, 10)]
    d.line(noktalar, fill=(20, 26, 22, 255), width=3)
    for i, x in enumerate(range(70, w - 60, 58)):
        y = _tel_y(x, w, ust, sarkma) + 12
        c = AMPUL[i % len(AMPUL)]
        parlak = 1.0 if t is None else 0.55 + 0.45 * math.sin(t * 4 + i * 1.7)
        gd.ellipse([x - 20, y - 20, x + 20, y + 20], fill=c + (int(110 * parlak),))
        d.rectangle([x - 4, y - 14, x + 4, y - 7], fill=(60, 60, 55, 255))
        d.ellipse([x - 7, y - 9, x + 7, y + 10], fill=tuple(int(v * (0.6 + 0.4 * parlak)) for v in c) + (255,))
    isik = isik.filter(ImageFilter.GaussianBlur(9))
    isik.alpha_composite(katman)
    return isik


def top_susler(boyut, xler=(110, 970), salinim=0.0, ust=30, sarkma=45):
    """Işık telinden sarkan yılbaşı topları."""
    w = boyut[0]
    katman = Image.new("RGBA", boyut, (0, 0, 0, 0))
    d = ImageDraw.Draw(katman)
    for i, x in enumerate(xler):
        y0 = _tel_y(x, w, ust, sarkma)
        aci = salinim * (1 if i % 2 == 0 else -1)
        uzunluk = 95 if i % 2 == 0 else 120
        cx, cy = x + uzunluk * math.sin(aci), y0 + uzunluk * math.cos(aci)
        renk_ = KIRMIZI if i % 2 == 0 else ALTIN
        d.line([(x, y0), (cx, cy - 26)], fill=(230, 220, 190, 255), width=2)
        d.rectangle([cx - 8, cy - 32, cx + 8, cy - 24], fill=(200, 170, 90, 255))
        d.ellipse([cx - 27, cy - 27, cx + 27, cy + 27], fill=renk_ + (255,))
        d.ellipse([cx - 15, cy - 17, cx - 3, cy - 5], fill=(255, 255, 255, 150))
    return katman
