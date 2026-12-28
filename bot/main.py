"""Günlük paylaşım: python bot/main.py gonderi   (gönderi + aynı kitabın hikâyesi)
                  python bot/main.py reels
                  python bot/main.py mesaj     ("Kitabın Sana Mesaj Atsaydı", mesaj/NN.json sırasıyla)
                  python bot/main.py sesli     (konuşmalı kitap tanıtımı, sesli/kuyruk.json sırasıyla)
GitHub Actions içinde çalışır; görselleri depoya yükleyip herkese açık adresini Instagram'a verir."""
import os
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import requests

import instagram
from aciklama import aciklama
from gorsel import gonderi, hikaye
from reels import reels_video
from tema import aktif_tema
from urun import kapak_indir, kaydet, kitap_sec

KOK = Path(__file__).resolve().parent.parent
MEDYA = KOK / "medya"


def git(*args):
    return subprocess.run(["git", *args], cwd=KOK, check=True, capture_output=True, text=True).stdout.strip()


def eski_medyayi_sil(gun=7):
    sinir = time.time() - gun * 86400
    for f in MEDYA.glob("*"):
        if f.stat().st_mtime < sinir:
            f.unlink()


def yukle(dosyalar, mesaj):
    """Dosyaları depoya gönderir ve her biri için herkese açık adres döndürür."""
    git("add", "-A", "medya", "yayinlananlar.json")
    git("commit", "-m", mesaj)
    git("push")
    sha = git("rev-parse", "HEAD")
    depo = os.environ["GITHUB_REPOSITORY"]
    adresler = [f"https://raw.githubusercontent.com/{depo}/{sha}/medya/{f.name}" for f in dosyalar]
    for a in adresler:  # adres erişilebilir olana kadar bekle
        for _ in range(30):
            if requests.head(a, timeout=20).status_code == 200:
                break
            time.sleep(5)
        else:
            raise RuntimeError(f"Medya adresine ulaşılamadı: {a}")
    return adresler


def kaydi_gonder(mesaj):
    git("add", "yayinlananlar.json")
    git("commit", "-m", mesaj)
    git("push")


def sesli_calistir(deneme=False):
    import tempfile

    from sesli import SESLI, siradaki
    from sesli_video import sesli_reels

    MEDYA.mkdir(exist_ok=True)
    eski_medyayi_sil()
    k, u, kalan = siradaki()
    print(f"Sesli Reels: {k['ad']} ({u['id']}), kuyrukta kalan: {kalan}")
    zaman = datetime.now(timezone(timedelta(hours=3))).strftime("%Y%m%d-%H%M")
    vp, kp = MEDYA / f"{zaman}-sesli.mp4", MEDYA / f"{zaman}-sesli-kapak.jpg"
    with tempfile.TemporaryDirectory() as g:
        kapak = Path(g) / "kapak.png"
        kapak_indir(u["gorsel"]).save(kapak)
        sesli_reels(SESLI / k["klasor"], kapak, vp, kp)
    metin = k["soru"] + "\n\n" + aciklama(u, aktif_tema())
    if deneme:  # yalnızca üretir; depoya ve Instagram'a hiçbir şey gitmez
        print(metin)
        return
    v_url, k_url = yukle([vp, kp], f"Medya: {u['ad']} (sesli Reels)")
    medya_id = instagram.reels(v_url, metin, kapak_url=k_url)
    print("Sesli Reels yayınlandı:", medya_id)
    kaydet(u, "sesli", medya_id, sesli=k["klasor"])
    kaydi_gonder(f"Yayınlandı: {u['ad']} (sesli)")


def mesaj_calistir(deneme=None):
    """Sohbet serisi. deneme: bölüm numarası verilirse yalnızca üretir, hiçbir yere göndermez."""
    import tempfile

    from mesaj import bolum, kapaklari_indir, siradaki
    from mesaj_video import mesaj_reels

    MEDYA.mkdir(exist_ok=True)
    zaman = datetime.now(timezone(timedelta(hours=3))).strftime("%Y%m%d-%H%M")
    with tempfile.TemporaryDirectory() as g:
        if deneme:
            b, kalan = bolum(deneme), "-"
            if not kapaklari_indir(b, g):
                sys.exit("Kapak bulunamadı")
            zaman = f"bolum-{b['bolum']:02}"
        else:
            eski_medyayi_sil()
            b, kalan = siradaki(g)
        print(f"Mesaj serisi bölüm {b['bolum']}: {b['baslik']}, kalan: {kalan}")
        vp, kp = MEDYA / f"{zaman}-mesaj.mp4", MEDYA / f"{zaman}-mesaj-kapak.jpg"
        mesaj_reels(b, g, vp, kp)
    if deneme:
        print(b["aciklama"])
        return
    v_url, k_url = yukle([vp, kp], f"Medya: Mesaj serisi {b['bolum']}")
    medya_id = instagram.reels(v_url, b["aciklama"], kapak_url=k_url)
    print("Mesaj serisi yayınlandı:", medya_id)
    kaydet({"id": f"mesaj-{b['bolum']:02}", "ad": b["baslik"]}, "mesaj", medya_id, mesaj=b["bolum"])
    kaydi_gonder(f"Yayınlandı: {b['baslik']} (mesaj serisi)")


def soz_calistir():
    from soz import siradaki_soz, soz_aciklama, soz_gorseli
    from urun import yayinlananlar

    MEDYA.mkdir(exist_ok=True)
    eski_medyayi_sil()
    kullanilan = {k["id"] for k in yayinlananlar() if k.get("tur") == "soz"}
    s = siradaki_soz(kullanilan)
    tema = aktif_tema()
    print(f"Söz {s['no']}: {s['yazar']} (tema: {tema})")
    zaman = datetime.now(timezone(timedelta(hours=3))).strftime("%Y%m%d-%H%M")
    gp = MEDYA / f"{zaman}-soz.jpg"
    soz_gorseli(s["soz"], s["yazar"], tema).save(gp, quality=92)
    (g_url,) = yukle([gp], f"Medya: söz {s['no']} ({s['yazar']})")
    medya_id = instagram.gonderi(g_url, soz_aciklama(s, tema))
    print("Söz yayınlandı:", medya_id)
    kaydet({"id": f"soz-{s['no']:02}", "ad": s["yazar"]}, "soz", medya_id)
    kaydi_gonder(f"Yayınlandı: söz {s['no']} ({s['yazar']})")


def calistir(tur):
    if tur == "soz":
        return soz_calistir()
    if tur == "mesaj":
        return mesaj_calistir()
    if tur == "mesaj-deneme":
        return mesaj_calistir(deneme=sys.argv[2])
    if tur == "sesli":
        return sesli_calistir()
    if tur == "sesli-deneme":
        return sesli_calistir(deneme=True)
    MEDYA.mkdir(exist_ok=True)
    eski_medyayi_sil()
    u = kitap_sec()
    print(f"Seçilen kitap: {u['ad']} ({u['kategori']})")
    zaman = datetime.now(timezone(timedelta(hours=3))).strftime("%Y%m%d-%H%M")
    tema = aktif_tema()
    print("Tema:", tema)
    kapak = kapak_indir(u["gorsel"])
    g = gonderi(kapak, u["ad"], u["kategori"], tema=tema)
    h = hikaye(g, tema)
    metin = aciklama(u, tema)

    if tur == "gonderi":
        gp, hp = MEDYA / f"{zaman}-gonderi.jpg", MEDYA / f"{zaman}-hikaye.jpg"
        g.save(gp, quality=92)
        h.save(hp, quality=92)
        g_url, h_url = yukle([gp, hp], f"Medya: {u['ad']}")
        medya_id = instagram.gonderi(g_url, metin)
        print("Gönderi yayınlandı:", medya_id)
        kaydet(u, "gonderi", medya_id)
        try:
            print("Hikâye yayınlandı:", instagram.hikaye(h_url))
        except Exception as e:  # hikâye hatası gönderiyi geri almaz
            print("Hikâye yayınlanamadı:", e)
    elif tur == "reels":
        vp = MEDYA / f"{zaman}-reels.mp4"
        kp = MEDYA / f"{zaman}-reels-kapak.jpg"
        reels_video(kapak, u["ad"], u["kategori"], vp, tema=tema)
        h.save(kp, quality=92)  # Reels kapağı: kitabın göründüğü tasarım
        v_url, k_url = yukle([vp, kp], f"Medya: {u['ad']} (Reels)")
        medya_id = instagram.reels(v_url, metin, kapak_url=k_url)
        print("Reels yayınlandı:", medya_id)
        kaydet(u, "reels", medya_id)
    else:
        sys.exit("Kullanım: main.py gonderi|reels|soz|sesli|sesli-deneme|mesaj|mesaj-deneme <bölüm>")
    kaydi_gonder(f"Yayınlandı: {u['ad']} ({tur})")


if __name__ == "__main__":
    calistir(sys.argv[1] if len(sys.argv) > 1 else "gonderi")
