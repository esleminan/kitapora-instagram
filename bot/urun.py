"""kitapora.com API'sinden paylaşılacak kitabı seçer."""
import json
import random
import re
from pathlib import Path

import requests

API = "https://kitapora.com/api/urunler"
URUN_URL = "https://kitapora.com/urun/{id}"
DURUM = Path(__file__).resolve().parent.parent / "yayinlananlar.json"

# Kategori -> API'de bilinen son sayfa (24 ürün/sayfa, 400 üst sınır)
KATEGORILER = {
    "Edebiyat": 400,
    "Çocuk & Gençlik": 400,
    "Sınav & Eğitim": 400,
    "Tarih & Siyaset": 400,
    "Kişisel Gelişim": 264,
    "Din & Maneviyat": 326,
    "Diğer Kitaplar": 400,
}

KESIM = re.compile(r"\s*(Barkod:|Format:|Boyutlar:|Cilt Durumu:|Kağıt Tipi:|Basım Tarihi:).*$", re.S)


def temiz_aciklama(metin: str) -> str:
    metin = re.sub(r"<[^>]+>", " ", metin or "")
    metin = KESIM.sub("", metin)
    return re.sub(r"\s+", " ", metin).strip()


def cumleler(metin: str) -> list[str]:
    return [c.strip() for c in re.split(r"(?<=[.!?…])\s+", metin) if c.strip()]


def yayinlananlar() -> list[dict]:
    if DURUM.exists():
        return json.loads(DURUM.read_text(encoding="utf-8"))
    return []


def kaydet(urun: dict, tur: str, medya_id: str, **ek) -> None:
    from datetime import datetime, timezone

    kayit = yayinlananlar()
    kayit.append({
        "id": urun["id"],
        "ad": urun["ad"],
        "tur": tur,
        "medya_id": medya_id,
        "tarih": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        **ek,
    })
    DURUM.write_text(json.dumps(kayit, ensure_ascii=False, indent=1), encoding="utf-8")


def uygun(u: dict, kullanilan: set) -> bool:
    return (
        u.get("id") not in kullanilan
        and u.get("gorsel")
        and (u.get("stok") or 0) > 0
        and len(temiz_aciklama(u.get("aciklama", ""))) >= 60
    )


def kitap_sec(deneme: int = 15) -> dict:
    kullanilan = {k["id"] for k in yayinlananlar()}
    for _ in range(deneme):
        kategori = random.choice(list(KATEGORILER))
        sayfa = random.randint(1, KATEGORILER[kategori])
        r = requests.get(API, params={"kategori": kategori, "sayfa": sayfa}, timeout=30)
        r.raise_for_status()
        adaylar = [u for u in r.json().get("urunler", []) if uygun(u, kullanilan)]
        if adaylar:
            u = random.choice(adaylar)
            u["kategori"] = u.get("kategori") or kategori
            u["temiz"] = temiz_aciklama(u["aciklama"])
            u["link"] = URUN_URL.format(id=u["id"])
            return u
    raise RuntimeError("Uygun kitap bulunamadı")


def kapak_indir(url: str):
    from io import BytesIO
    from PIL import Image

    if url.startswith("/"):
        url = "https://kitapora.com" + url
    r = requests.get(url, timeout=30)
    r.raise_for_status()
    return Image.open(BytesIO(r.content)).convert("RGB")
