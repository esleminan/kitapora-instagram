"""Onaylanan açıklama şablonu."""
import re

from urun import cumleler

TESVIK = {
    "Edebiyat": "Bu hikâyenin dünyasıyla tanışmak isterseniz, kitabı profildeki bağlantıdan sipariş edebilirsiniz.",
    "Çocuk & Gençlik": "Çocuğunuzla birlikte bu kitabın dünyasına adım atmak isterseniz, kitabı profildeki bağlantıdan sipariş edebilirsiniz.",
    "Sınav & Eğitim": "Hazırlığınızı bu kaynakla desteklemek isterseniz, kitabı profildeki bağlantıdan sipariş edebilirsiniz.",
    "Din & Maneviyat": "Bu eserin manevi dünyasıyla tanışmak isterseniz, kitabı profildeki bağlantıdan sipariş edebilirsiniz.",
    "Tarih & Siyaset": "Tarihin bu sayfasını yakından tanımak isterseniz, kitabı profildeki bağlantıdan sipariş edebilirsiniz.",
    "Kişisel Gelişim": "Kendinize yeni bir bakış açısı kazandırmak isterseniz, kitabı profildeki bağlantıdan sipariş edebilirsiniz.",
    "Diğer Kitaplar": "Bu kitabın dünyasıyla tanışmak isterseniz, kitabı profildeki bağlantıdan sipariş edebilirsiniz.",
}

KATEGORI_ETIKET = {
    "Edebiyat": "edebiyat",
    "Çocuk & Gençlik": "cocukkitaplari",
    "Sınav & Eğitim": "sinavhazirlik",
    "Din & Maneviyat": "dinikitaplar",
    "Tarih & Siyaset": "tarih",
    "Kişisel Gelişim": "kisiselgelisim",
    "Diğer Kitaplar": "kitaponerisi",
}

TR = str.maketrans("çğıöşüÇĞİÖŞÜâîû", "cgiosucgiosuaiu")


def etiket(metin: str) -> str:
    return re.sub(r"[^a-z0-9]", "", metin.translate(TR).lower())[:30]


def ozet_cumlesi(u: dict) -> str:
    """Görselin altındaki tek cümlelik özet."""
    return cumleler(u["temiz"])[0].strip("\"“”«»' ")


YILBASI_TESVIK = ("Yeni yıla bu kitapla girmek ya da sevdiklerinize hediye etmek isterseniz, "
                  "kitabı profildeki bağlantıdan sipariş edebilirsiniz.")


def tl(fiyat) -> str:
    """725.76 -> '725,76 TL', 2461.97 -> '2.461,97 TL'"""
    return f"{float(fiyat):,.2f}".replace(",", "X").replace(".", ",").replace("X", ".") + " TL"


def detaylar(u: dict) -> str:
    satirlar = ["Ürün detayları"]
    if u.get("yazar"):
        satirlar.append(f"Yazar: {u['yazar']}")
    if u.get("yayinevi"):
        satirlar.append(f"Yayınevi: {u['yayinevi']}")
    try:
        if float(u.get("fiyat") or 0) > 0:
            satirlar.append(f"Fiyat: {tl(u['fiyat'])}")
    except (TypeError, ValueError):
        pass
    return "\n".join(satirlar) if len(satirlar) > 1 else ""


def aciklama(u: dict, tema: str = "normal") -> str:
    bas = u["ad"] + (f", {u['yazar']}" if u.get("yazar") else "")
    ozet = " ".join(cumleler(u["temiz"])[:2])
    if len(ozet) > 600:
        ozet = ozet[:600].rsplit(" ", 1)[0] + "…"
    kat = u["kategori"]
    etiketler = ["#kitapora", "#" + KATEGORI_ETIKET.get(kat, "kitap")]
    ana_ad = re.split(r"\s[-–(:]|\s\d+\s*(Kitap|Cilt|Set)", u["ad"])[0]
    kitap = etiket(" ".join(ana_ad.split()[:4]))
    if 3 <= len(kitap) < 30 and "#" + kitap not in etiketler:
        etiketler.append("#" + kitap)
    if tema == "yilbasi":
        etiketler += ["#yilbasihediyesi", "#yeniyil"]
    return "\n\n".join(b for b in [
        bas,
        ozet,
        detaylar(u),
        YILBASI_TESVIK if tema == "yilbasi" else TESVIK.get(kat, TESVIK["Diğer Kitaplar"]),
        "Yeni üyelere özel: ilk üyelikte %10 indirim, tüm kategorilerde geçerli.",
        "Sipariş için profildeki bağlantıya tıklayın: kitapora.com",
        " ".join(etiketler),
    ] if b)
