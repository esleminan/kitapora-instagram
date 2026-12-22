"""Onaylanan 3D kitap şablonuyla gönderi (1080x1350), hikâye (1080x1920) ve Reels videosu üretir."""
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

from tema import isiklar, kar, renk, top_susler

W, H = 1080, 1350
BG = (241, 228, 188)
GREEN = (22, 48, 46)
ORANGE = (242, 140, 40)
INK = (74, 60, 46)
PAGE = (222, 208, 176)

FONT_KALIN = ["C:/Windows/Fonts/arialbd.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"]
FONT_NORMAL = ["C:/Windows/Fonts/arial.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]


def font(adaylar, boyut):
    for yol in adaylar:
        if Path(yol).exists():
            return ImageFont.truetype(yol, boyut)
    raise FileNotFoundError("Yazı tipi bulunamadı: " + ", ".join(adaylar))


def _katsayi(src, dst):
    A, B = [], []
    for (x, y), (u, v) in zip(dst, src):
        A.append([x, y, 1, 0, 0, 0, -u * x, -u * y]); B.append(u)
        A.append([0, 0, 0, x, y, 1, -v * x, -v * y]); B.append(v)
    return np.linalg.solve(np.array(A, float), np.array(B, float)).tolist()


def _genislik(d, metin, f):
    b = d.textbbox((0, 0), metin, font=f)
    return b[2] - b[0]


def _sar(d, metin, f, maks, satir_sayisi):
    """Metni en fazla `satir_sayisi` satıra böler; sığmazsa son satırı … ile kısaltır."""
    kelimeler, satirlar, simdiki = metin.split(), [], ""
    for k in kelimeler:
        deneme = (simdiki + " " + k).strip()
        if _genislik(d, deneme, f) <= maks:
            simdiki = deneme
        else:
            satirlar.append(simdiki)
            simdiki = k
    satirlar.append(simdiki)
    if len(satirlar) > satir_sayisi:
        satirlar = satirlar[:satir_sayisi]
        son = satirlar[-1]
        while son and _genislik(d, son + "…", f) > maks:
            son = son.rsplit(" ", 1)[0] if " " in son else son[:-1]
        satirlar[-1] = son.rstrip(",;:") + "…"
    return satirlar


def _zemin(boyut, r, merkez_y):
    w, h = boyut
    yy, xx = np.mgrid[0:h, 0:w]
    a = np.clip(1 - np.sqrt((xx - w / 2) ** 2 + (yy - merkez_y) ** 2) / 620, 0, 1) * r["parilti_guc"]
    arr = np.full((h, w, 3), r["zemin"], float)
    arr = arr * (1 - a[..., None]) + np.array(r["parilti"], float) * a[..., None]
    return Image.fromarray(arr.astype(np.uint8))


def gonderi(kapak: Image.Image, baslik: str, kategori: str, ozet: str = "", tema: str = "normal") -> Image.Image:
    r = renk(tema)
    yilbasi = tema == "yilbasi"
    canvas = _zemin((W, H), r, 640)
    if yilbasi:
        canvas = canvas.convert("RGBA")
        canvas.alpha_composite(kar((W, H), tohum=len(baslik)))
        canvas = canvas.convert("RGB")
    d = ImageDraw.Draw(canvas)

    # Başlık: tek satıra sığdır, olmazsa iki satır
    f_title = None
    for boyut in (50, 46, 42):
        f = font(FONT_KALIN, boyut)
        if _genislik(d, baslik, f) <= 800:
            f_title, baslik_satirlari = f, [baslik]
            break
    if f_title is None:
        f_title = font(FONT_KALIN, 40)
        baslik_satirlari = _sar(d, baslik, f_title, 800, 2)
    kaydir = 22 if len(baslik_satirlari) > 1 else 0

    kapak = kapak.resize((620, 880), Image.LANCZOS)
    cw, ch = kapak.size
    x0, y0, x1, y1, k = 215, 190 + kaydir, 865, 1110, 46
    dst = [(x0, y0), (x1, y0 + k), (x1, y1 - k), (x0, y1)]
    coeffs = _katsayi([(0, 0), (cw, 0), (cw, ch), (0, ch)], dst)
    sayfa = [(x1, y0 + k), (x1 + 22, y0 + k + 14), (x1 + 22, y1 - k - 14), (x1, y1 - k)]

    sh = Image.new("L", (W, H), 0)
    ImageDraw.Draw(sh).polygon([(x0 + 10, y0 + 44), (x1 + 52, y0 + k + 44), (x1 + 52, y1 - k + 44), (x0 + 10, y1 + 44)], fill=200)
    sh = sh.filter(ImageFilter.GaussianBlur(34))
    canvas = Image.composite(Image.new("RGB", (W, H), r["golge"]), canvas, sh.point(lambda v: int(v * 0.8)))
    ImageDraw.Draw(canvas).polygon(sayfa, fill=PAGE)

    mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(mask).polygon(dst, fill=255)
    mask = mask.filter(ImageFilter.MinFilter(5))
    warped = kapak.transform((W, H), Image.PERSPECTIVE, coeffs, Image.BICUBIC)
    canvas.paste(warped, (0, 0), mask)

    spine = Image.new("L", (W, H), 0)
    ImageDraw.Draw(spine).polygon([(x0, y0), (x0 + 26, y0 + 4), (x0 + 26, y1 - 4), (x0, y1)], fill=190)
    canvas = Image.composite(Image.new("RGB", (W, H), (30, 22, 14)), canvas, spine.filter(ImageFilter.GaussianBlur(6)))

    refl_mask = mask.transform((W, H), Image.AFFINE, (1, 0, 0, 0, -1, 2 * y1), Image.BILINEAR)
    refl_img = warped.transform((W, H), Image.AFFINE, (1, 0, 0, 0, -1, 2 * y1), Image.BILINEAR)
    fade = Image.new("L", (W, H), 0)
    fd = ImageDraw.Draw(fade)
    for yv in range(y1, y1 + 70):
        fd.line([(0, yv), (W, yv)], fill=int(255 * r["yansima"] * (1 - (yv - y1) / 70)))
    canvas.paste(refl_img, (0, 0), ImageChops.multiply(refl_mask, fade))

    d = ImageDraw.Draw(canvas)
    d.polygon([(528, 1098), (562, 1098), (562, 1172), (545, 1156), (528, 1172)], fill=r["kurdele"])
    d.rectangle([30, 30, W - 30, H - 30], outline=r["cerceve"], width=3)
    if yilbasi:
        canvas = canvas.convert("RGBA")
        canvas.alpha_composite(isiklar((W, H)))
        canvas.alpha_composite(top_susler((W, H)))
        canvas = canvas.convert("RGB")
        d = ImageDraw.Draw(canvas)
    else:
        bx, by = 975, 104
        d.polygon([(bx, by - 6), (bx - 22, by - 12), (bx - 30, by + 16), (bx, by + 20)], fill=GREEN)
        d.polygon([(bx, by - 6), (bx + 22, by - 12), (bx + 30, by + 16), (bx, by + 20)], fill=GREEN)
        d.line([(bx, by - 6), (bx, by + 20)], fill=ORANGE, width=3)

    def orta(metin, f, y, renk_):
        b = d.textbbox((0, 0), metin, font=f)
        d.text((W / 2 - (b[2] - b[0]) / 2 - b[0], y), metin, font=f, fill=renk_)

    if yilbasi:
        orta("kitapora.com", font(FONT_KALIN, 32), 1272, r["marka"])
        satir_y = 120 if len(baslik_satirlari) == 1 else 112
    else:
        orta("kitapora.com", font(FONT_KALIN, 30), 62, r["marka"])
        satir_y = 108 if len(baslik_satirlari) == 1 else 100
    for s in baslik_satirlari:
        orta(s, f_title, satir_y, r["baslik"])
        satir_y += 50

    f_tag = font(FONT_KALIN, 28)
    etiket = kategori.replace("i", "İ").replace("ı", "I").upper()
    b = d.textbbox((0, 0), etiket, font=f_tag)
    tw, th = b[2] - b[0], b[3] - b[1]
    px0, py0 = W / 2 - tw / 2 - 26, (1190 if yilbasi else 1206)
    d.rounded_rectangle([px0, py0, px0 + tw + 52, py0 + th + 22], radius=28, fill=r["hap"])
    d.text((W / 2 - tw / 2 - b[0], py0 + 11 - b[1]), etiket, font=f_tag, fill=r["hap_yazi"])
    return canvas


def hikaye(gonderi_gorseli: Image.Image, tema: str = "normal") -> Image.Image:
    """Gönderi görselini 1080x1920 hikâye kadrajına yerleştirir."""
    r = renk(tema)
    SH = 1920
    canvas = Image.new("RGB", (W, SH), r["zemin"])
    if tema == "yilbasi":
        canvas = canvas.convert("RGBA")
        canvas.alpha_composite(kar((W, SH), tohum=3, adet=200))
        canvas = canvas.convert("RGB")
    canvas.paste(gonderi_gorseli, (0, (SH - H) // 2))
    d = ImageDraw.Draw(canvas)
    f1, f2 = font(FONT_KALIN, 52), font(FONT_KALIN, 40)
    for metin, f, y, renk_ in ((r["ust_yazi"], f1, 150, r["ust_renk"]), ("kitapora.com", f2, 1735, r["alt_renk"])):
        b = d.textbbox((0, 0), metin, font=f)
        d.text((W / 2 - (b[2] - b[0]) / 2 - b[0], y), metin, font=f, fill=renk_)
    return canvas


def reels_video(hikaye_png: Path, cikti: Path, sure: int = 9) -> Path:
    """Hikâye görselinden yavaş yakınlaşan, sessiz ses izli bir MP4 (H.264/AAC) üretir."""
    kare = sure * 30
    filtre = (
        "scale=2160:-1,"
        f"zoompan=z='min(1+0.0006*on,1.15)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={kare}:s=1080x1920:fps=30,"
        "format=yuv420p"
    )
    import shutil
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:  # yerelde: pip install imageio-ffmpeg
        import imageio_ffmpeg
        ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    subprocess.run([
        ffmpeg, "-y", "-loop", "1", "-i", str(hikaye_png),
        "-f", "lavfi", "-i", "anullsrc=channel_layout=stereo:sample_rate=44100",
        "-vf", filtre, "-t", str(sure), "-c:v", "libx264", "-profile:v", "high", "-preset", "medium",
        "-c:a", "aac", "-b:a", "128k", "-shortest", "-movflags", "+faststart", str(cikti),
    ], check=True)
    return cikti
