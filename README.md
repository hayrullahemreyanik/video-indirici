# Video İndirici

YouTube, X (Twitter), Instagram, TikTok, Vimeo ve [yt-dlp](https://github.com/yt-dlp/yt-dlp)'nin desteklediği diğer sitelerden video ya da ses indiren küçük bir Windows masaüstü programı.

Linki yapıştırırsın, kaliteyi seçersin, **İndir**'e basarsın.

## Özellikler

- Kalite seçimi: En iyi, 1080p, 720p, 480p ya da **Sadece ses (MP3)**
- İsteğe bağlı olarak oynatma listesinin tamamını indirme
- İlerleme çubuğu, hız ve kalan süre, **İptal** düğmesi
- Kayıt klasörü seçimi (seçim hatırlanır), **Klasörü aç** düğmesi
- Site değiştiğinde yt-dlp'yi tek tıkla yenileyen **Güncelle** düğmesi
- Türkçe hata mesajları

## Kurulum

Gerekenler:

- Python 3.10 veya üstü (tkinter ile birlikte; Windows kurulumunda varsayılan olarak gelir)
- [ffmpeg](https://ffmpeg.org/): yüksek kalitede görüntü ile sesi birleştirmek ve MP3'e çevirmek için
  ```powershell
  winget install Gyan.FFmpeg
  ```
- İsteğe bağlı: [Node.js](https://nodejs.org/) ya da [Deno](https://deno.com/). YouTube'un bütün kaliteleri için yt-dlp'nin bir JavaScript motoruna ihtiyacı var.

Ardından:

```powershell
git clone https://github.com/hayrullahemreyanik/video-indirici.git
cd video-indirici
py -3 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\pythonw indirici.py
```

Masaüstü kısayolu için hedefi `.venv\Scripts\pythonw.exe`, bağımsız değişkeni `indirici.py` olan bir kısayol oluşturabilirsin.

## Yasal not

Bu araç yalnızca indirme hakkına sahip olduğun içerikler için kullanılmalıdır: kendi videoların, Creative Commons gibi serbest lisanslı içerikler ya da sahibinin izin verdiği içerikler. Birçok platformun kullanım koşulları indirmeyi kısıtlar; sorumluluk kullanıcıya aittir.

Kopya korumalı (DRM'li) yayınlar (Netflix, Disney+, Prime Video vb.) **desteklenmez** ve bu proje DRM aşmaya yönelik katkıları kabul etmez.

## Lisans

[MIT](LICENSE). İndirme işini yapan yt-dlp [Unlicense](https://github.com/yt-dlp/yt-dlp/blob/master/LICENSE) lisanslıdır.
