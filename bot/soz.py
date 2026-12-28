"""Kitaplarla ilgili ünlü yazar sözleri için görsel (1080x1350)."""
import json
from pathlib import Path

from PIL import Image, ImageDraw

from gorsel import FONT_KALIN, H, W, _genislik, _zemin, font
from tema import isiklar, kar, renk, top_susler

FONT_SOZ = [
    "C:/Windows/Fonts/georgiai.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSerif-Italic.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Italic.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf",
]
FONT_TIRNAK = ["C:/Windows/Fonts/georgiab.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"]


def _satirlara_bol(d, metin, f, maks):
    satirlar, s = [], ""
    for k in metin.split():
        aday = (s + " " + k).strip()
        if _genislik(d, aday, f) <= maks:
            s = aday
        else:
            satirlar.append(s)
            s = k
    if s:
        satirlar.append(s)
    return satirlar


def soz_gorseli(soz: str, yazar: str, tema: str = "normal") -> Image.Image:
    r = renk(tema)
    yilbasi = tema == "yilbasi"
    canvas = _zemin((W, H), r, H / 2)
    if yilbasi:
        canvas = canvas.convert("RGBA")
        canvas.alpha_composite(kar((W, H), tohum=len(soz)))
        canvas.alpha_composite(isiklar((W, H)))
        canvas.alpha_composite(top_susler((W, H)))
        canvas = canvas.convert("RGB")
    d = ImageDraw.Draw(canvas)
    vurgu = r["marka"] if yilbasi else r["cerceve"]
    yazi = r["baslik"]

    # Sözü sığdır: büyükten küçüğe dene
    for boyut in (66, 60, 54, 48, 44):
        f = font(FONT_SOZ, boyut)
        satirlar = _satirlara_bol(d, soz, f, 860)
        # Satırları dengele: aynı satır sayısını koruyarak genişliği daralt (tek kelimelik son satır olmasın)
        maks = 860
        while maks > 400 and len(_satirlara_bol(d, soz, f, maks - 20)) == len(satirlar):
            maks -= 20
        satirlar = _satirlara_bol(d, soz, f, maks)
        aralik = int(boyut * 1.42)
        if len(satirlar) * aralik <= 620:
            break

    f_tirnak = font(FONT_TIRNAK, 220)
    f_yazar = font(FONT_KALIN, 40)
    blok = len(satirlar) * aralik
    ust = (H - blok) / 2 - 20

    # Büyük tırnak işareti
    b = d.textbbox((0, 0), "\u201c", font=f_tirnak)
    d.text((W / 2 - (b[2] - b[0]) / 2 - b[0], ust - 190 - b[1] + 40), "\u201c", font=f_tirnak, fill=vurgu)

    y = ust
    for s in satirlar:
        d.text((W / 2 - _genislik(d, s, f) / 2, y), s, font=f, fill=yazi)
        y += aralik

    # Ayraç çizgisi ve yazar
    y += 30
    d.line([(W / 2 - 60, y), (W / 2 + 60, y)], fill=vurgu, width=4)
    y += 34
    ad = yazar.upper().replace("İ", "İ")
    d.text((W / 2 - _genislik(d, ad, f_yazar) / 2, y), ad, font=f_yazar, fill=vurgu)

    f_marka = font(FONT_KALIN, 32)
    d.text((W / 2 - _genislik(d, "kitapora.com", f_marka) / 2, H - 92), "kitapora.com", font=f_marka, fill=vurgu)
    return canvas


SOZLER = Path(__file__).resolve().parent / "sozler.json"
SOZ_ETIKET = "#kitapora #kitapsözleri #okumak #kitap #kitaptavsiyesi"


def siradaki_soz(kullanilan: set) -> dict | None:
    """Daha önce paylaşılmamış ilk söz; hepsi bittiyse en baştan döner."""
    sozler = json.loads(SOZLER.read_text(encoding="utf-8"))
    for s in sozler:
        if f"soz-{s['no']:02}" not in kullanilan:
            return s
    return sozler[(len(kullanilan)) % len(sozler)]


def soz_aciklama(s: dict, tema: str = "normal") -> str:
    etiket = SOZ_ETIKET + (" #yeniyil" if tema == "yilbasi" else "")
    return f"{s['soz']} — {s['yazar']}\n\n{s['soru']} Yorumlarda paylaşın.\n\n{etiket}".replace(
        "paylaşın. Yorumlarda paylaşın.", "paylaşın.")


if __name__ == "__main__":
    import sys
    from pathlib import Path

    from tema import aktif_tema

    cikti = Path(__file__).resolve().parent.parent / "onizleme" / "soz.png"
    cikti.parent.mkdir(exist_ok=True)
    soz_gorseli(
        "Okuyan biri ölmeden önce bin hayat yaşar. Hiç okumayan ise yalnızca bir tane.",
        "George R. R. Martin",
        sys.argv[1] if len(sys.argv) > 1 else aktif_tema(),
    ).save(cikti)
    print(cikti)
