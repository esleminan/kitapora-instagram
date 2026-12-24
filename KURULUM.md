# Kitapora Instagram otomasyonu: kurulum

Her gün GitHub'da kendi kendine çalışır (bilgisayarın açık olması gerekmez):

| Saat (TSİ) | Paylaşım |
|---|---|
| 09:00 | Gönderi + aynı kitabın hikâyesi |
| 12:00 | "Kitabın Sana Mesaj Atsaydı" serisi (sohbet videosu, yaklaşık 30 saniye) |
| 14:00 | Gönderi + hikâye |
| 17:00 | Sesli Reels (konuşmalı kitap tanıtımı, yaklaşık 45 saniye) |
| 19:00 | Gönderi + hikâye |
| 21:00 | Reels (10 saniyelik, konfetili ve müzikli animasyon) |

19 Aralık – 1 Ocak arası yılbaşı teması kendiliğinden devreye girer.
Kitaplar kitapora.com'dan rastgele seçilir: stokta olan, görseli ve açıklaması bulunan kitaplar. Aynı kitap iki kez paylaşılmaz; yayınlananlar `yayinlananlar.json` dosyasında tutulur.
GitHub'ın zamanlayıcısı paylaşımları 5–30 dakika geciktirebilir.

Sesli Reels rastgele değildir: `sesli/kuyruk.json` sırasıyla ilerler. Her kitabın metni, ses dosyaları ve kelime zamanları `sesli/<kitap>/` içindedir. Kuyruk bitince o saatteki çalışma hata verir ve GitHub e-posta gönderir; yeni kitap eklemek gerekir.

Mesaj serisi `mesaj/NN.json` numara sırasıyla ilerler: bir gün Bilinmeyen Numara, bir gün grup sohbeti. Bölümler bitince çalışma hata verir; yeni numaralı dosya eklemek yeterlidir. Paylaşmadan denemek için GitHub'da "Mesaj serisi denemesi" akışı çalıştırılır.

## 1. Meta erişim anahtarı (tamamlandı)

- Uygulama: **Kitapora Paylasim** (App ID 1518982350114612), Instagram API, **Unified login** kurulumu.
- Anahtar türü: sistem kullanıcısı anahtarı, süresi **dolmaz**; yenileme gerekmez.
- **IG_USER_ID**: 17841460338236872 (kitapora.tr)
- Anahtar bu bilgisayarda `IG_ACCESS_TOKEN` ortam değişkeninde kayıtlı. Sohbete veya dosyalara yazılmaz.

Anahtar yeniden gerekirse: developers.facebook.com → uygulama → Use cases → Customize → API setup with Unified login → 2. Generate access tokens → **Generate token** → **Instagram ile devam et**.

## 2. GitHub deposu

1. github.com'da hesap açın (yoksa).
2. **New repository** ile `kitapora-instagram` adlı, **Public** bir depo oluşturun. Instagram görselleri herkese açık bir adresten aldığı için depo açık olmalı. Depoda şifre ya da anahtar bulunmaz.
3. Bu klasördeki dosyaları depoya yükleyin (Claude yükleyebilir).

## 3. Gizli bilgileri kaydetme

Depoda **Settings → Secrets and variables → Actions → New repository secret** ile:

| Ad | Değer |
|---|---|
| `IG_ACCESS_TOKEN` | Meta anahtarı |
| `IG_USER_ID` | 17841460338236872 |

## 4. İlk deneme

Depoda **Actions → Günlük Instagram paylaşımı → Run workflow** ile türü seçip elle çalıştırın. Yeşil tik çıkarsa paylaşım Instagram'da görünür. Kırmızı çıkarsa kayıttaki hata mesajını Claude'a gönderin.

## Yerelde önizleme (paylaşmadan)

```
python bot/onizleme.py 3
```
`onizleme/` klasörüne 3 örnek gönderi, hikâye ve açıklama üretir.
