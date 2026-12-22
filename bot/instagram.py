"""Instagram API (Unified login, sistem kullanıcısı anahtarı) üzerinden gönderi, hikâye ve Reels yayınlar.

Gerekli ortam değişkenleri (GitHub'da "Secrets" olarak saklanır, sohbete yazılmaz):
  IG_ACCESS_TOKEN  - süresi dolmayan sistem kullanıcısı anahtarı
  IG_USER_ID       - kitapora.tr hesabının Instagram işletme kimliği
Yerelde anahtar, Windows kullanıcı ortam değişkeninden de okunur.
"""
import os
import time

import requests

API = "https://graph.facebook.com/v23.0"


def _ortam(ad):
    deger = os.environ.get(ad)
    if not deger and os.name == "nt":  # yerelde: yeni kaydedilen kullanıcı değişkeni
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as k:
                deger = winreg.QueryValueEx(k, ad)[0]
        except OSError:
            deger = None
    if not deger:
        raise RuntimeError(f"{ad} tanımlı değil")
    return deger.strip()


def _istek(yontem, yol, **params):
    params["access_token"] = _ortam("IG_ACCESS_TOKEN")
    r = requests.request(yontem, f"{API}/{yol}", data=params if yontem == "POST" else None,
                         params=None if yontem == "POST" else params, timeout=60)
    if not r.ok:
        # Anahtarın kendisi hata mesajında görünmesin
        raise RuntimeError(f"Instagram API hatası {r.status_code}: {r.text[:500]}")
    return r.json()


def _kullanici():
    return _ortam("IG_USER_ID")


def _hazir_bekle(kap_id, en_fazla=300):
    bas = time.time()
    while time.time() - bas < en_fazla:
        durum = _istek("GET", kap_id, fields="status_code,status")
        if durum.get("status_code") == "FINISHED":
            return
        if durum.get("status_code") in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"Medya işlenemedi: {durum}")
        time.sleep(10)
    raise TimeoutError("Medya zamanında hazırlanmadı")


def _yayinla(kap_id):
    _hazir_bekle(kap_id)
    return _istek("POST", f"{_kullanici()}/media_publish", creation_id=kap_id)["id"]


def gonderi(gorsel_url, aciklama):
    kap = _istek("POST", f"{_kullanici()}/media", image_url=gorsel_url, caption=aciklama)["id"]
    return _yayinla(kap)


def hikaye(gorsel_url):
    kap = _istek("POST", f"{_kullanici()}/media", image_url=gorsel_url, media_type="STORIES")["id"]
    return _yayinla(kap)


def reels(video_url, aciklama, kapak_url=None):
    ek = {"cover_url": kapak_url} if kapak_url else {}
    kap = _istek("POST", f"{_kullanici()}/media", video_url=video_url, caption=aciklama,
                 media_type="REELS", share_to_feed="true", **ek)["id"]
    return _yayinla(kap)
