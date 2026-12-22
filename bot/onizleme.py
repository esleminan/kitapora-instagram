"""Instagram'a göndermeden örnek içerik üretir: python bot/onizleme.py [adet]"""
import sys
from pathlib import Path

from aciklama import aciklama
from tema import aktif_tema
from gorsel import gonderi, hikaye
from urun import kapak_indir, kitap_sec

cikti = Path(__file__).resolve().parent.parent / "onizleme"
cikti.mkdir(exist_ok=True)
tema = aktif_tema()
for i in range(int(sys.argv[1]) if len(sys.argv) > 1 else 3):
    u = kitap_sec()
    g = gonderi(kapak_indir(u["gorsel"]), u["ad"], u["kategori"], tema=tema)
    g.save(cikti / f"{i + 1}-gonderi.png")
    hikaye(g, tema).save(cikti / f"{i + 1}-hikaye.png")
    (cikti / f"{i + 1}-aciklama.txt").write_text(aciklama(u, tema) + "\n\n" + u["link"], encoding="utf-8")
    print(i + 1, u["kategori"], "|", u["ad"])
