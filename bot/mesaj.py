"""'Kitabın Sana Mesaj Atsaydı': mesaj/NN.json sırasındaki, henüz paylaşılmamış ilk bölümü bulur."""
import json
from pathlib import Path

import requests

from urun import API, kapak_indir, yayinlananlar

MESAJ = Path(__file__).resolve().parent.parent / "mesaj"


def _sade(s):
    s = (s or "").replace("İ", "i").replace("I", "ı").lower()
    for a, b in (("é", "e"), ("â", "a"), ("’", "'"), ("`", "'")):
        s = s.replace(a, b)
    return s.strip()


def _bul(ad, yazar, urun, ara=None):
    """Seçilen baskıyı, stokta yoksa aynı kitabın başka baskısını getirir."""
    r = requests.get(API, params={"q": ara or ad}, timeout=30)
    r.raise_for_status()
    soyad = _sade(yazar).split()[-1]
    u = [x for x in r.json().get("urunler", []) if x.get("gorsel") and (x.get("stok") or 0) > 0
         and (x["id"] == urun or (_sade(x.get("ad")) == _sade(ad) and soyad in _sade(x.get("yazar"))))]
    u.sort(key=lambda x: x["id"] != urun)
    return u[0] if u else None


def kapaklari_indir(b, hedef):
    """Bölümün kapaklarını indirir; stokta olmayan kitap varsa False döner."""
    kitaplar = {f"kapak-{k}": x for k, x in b["uyeler"].items()} if b.get("uyeler") else {"kapak": dict(b, ad=b["kitap"])}
    for dosya, x in kitaplar.items():
        u = _bul(x["ad"], x["yazar"], x["urun"], x.get("ara"))
        if not u:
            print("Stokta yok:", x["ad"])
            return False
        kapak_indir(u["gorsel"]).save(Path(hedef) / f"{dosya}.png")
    return True


def bolum(no):
    return json.loads((MESAJ / f"{int(no):02}.json").read_text(encoding="utf-8"))


def siradaki(kapak_klasoru):
    """(bölüm, bu paylaşımdan sonra kalan bölüm sayısı)"""
    paylasilan = {y.get("mesaj") for y in yayinlananlar()}
    bekleyen = [n for n in sorted(int(f.stem) for f in MESAJ.glob("*.json")) if n not in paylasilan]
    for n in bekleyen:
        b = bolum(n)
        if kapaklari_indir(b, kapak_klasoru):
            return b, len(bekleyen) - 1
    raise SystemExit("Mesaj serisinde paylaşılacak bölüm kalmadı. mesaj/ klasörüne yeni bölüm ekleyin.")
