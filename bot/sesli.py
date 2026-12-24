"""Günlük sesli Reels: sesli/kuyruk.json sırasındaki, henüz paylaşılmamış ilk kitabı bulur."""
import json
from pathlib import Path

import requests

from urun import API, yayinlananlar

SESLI = Path(__file__).resolve().parent.parent / "sesli"


def _kucuk(s):
    return (s or "").replace("İ", "i").replace("I", "ı").lower().replace("é", "e").strip()


def _urun(k):
    """Kuyruktaki ürünü getirir; stokta yoksa aynı kitabın stoktaki başka baskısını seçer."""
    r = requests.get(API, params={"q": k["ad"]}, timeout=30)
    r.raise_for_status()
    soyad = _kucuk(k["yazar"]).split()[-1]
    adaylar = [u for u in r.json().get("urunler", []) if _kucuk(u.get("ad")) == _kucuk(k["ad"]) and soyad in _kucuk(u.get("yazar"))
               and u.get("gorsel") and (u.get("stok") or 0) > 0]
    adaylar.sort(key=lambda u: u["id"] != k["urun"])
    if not adaylar:
        return None
    u = adaylar[0]
    u["kategori"] = u.get("kategori") or "Edebiyat"
    # paylaşım metni: mağaza açıklaması yerine videonun kendi (sürprizi bozmayan) anlatımı
    sahneler = json.loads((SESLI / k["klasor"] / "metin.json").read_text(encoding="utf-8"))["sahneler"]
    u["temiz"] = " ".join(x["metin"] for x in sahneler[1:3])
    return u


def siradaki():
    """(kuyruk kaydı, ürün, bu paylaşımdan sonra kalan kitap sayısı)"""
    kuyruk = json.loads((SESLI / "kuyruk.json").read_text(encoding="utf-8"))
    paylasilan = {y.get("sesli") for y in yayinlananlar()}
    bekleyen = [k for k in kuyruk if k["klasor"] not in paylasilan]
    for k in bekleyen:
        u = _urun(k)
        if u:
            return k, u, len(bekleyen) - 1
        print("Stokta yok, atlandı:", k["ad"])
    raise SystemExit("Sesli Reels kuyruğunda paylaşılacak kitap kalmadı. sesli/kuyruk.json dosyasına yeni kitap ekleyin.")
