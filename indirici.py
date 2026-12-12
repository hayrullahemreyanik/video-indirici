"""Video İndirici: YouTube, X ve yt-dlp'nin desteklediği sitelerden video/ses indirir.

DRM'li platformlar (Netflix, Disney+, Prime vb.) desteklenmez.
"""
import os
import queue
import shutil
import subprocess
import sys
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

import yt_dlp

APP_DIR = Path(__file__).resolve().parent
AYAR_DOSYASI = APP_DIR / "klasor.txt"
VARSAYILAN_KLASOR = Path.home() / "Downloads" / "Video İndirici"

KALITELER = {
    "En iyi kalite": None,
    "1080p": 1080,
    "720p": 720,
    "480p": 480,
    "Sadece ses (MP3)": "mp3",
}


def ffmpeg_yolu():
    yol = shutil.which("ffmpeg")
    if yol:
        return str(Path(yol).parent)
    winget = Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft" / "WinGet" / "Packages"
    for aday in winget.glob("Gyan.FFmpeg*/**/bin/ffmpeg.exe"):
        return str(aday.parent)
    return None


def format_secimi(kalite):
    if kalite == "mp3":
        return "ba/b"
    if kalite is None:
        return "bv*[ext=mp4]+ba[ext=m4a]/bv*+ba/b"
    h = kalite
    return f"bv*[height<={h}][ext=mp4]+ba[ext=m4a]/bv*[height<={h}]+ba/b[height<={h}]/b"


def boyut(b):
    if not b:
        return "?"
    for birim in ("B", "KB", "MB", "GB"):
        if b < 1024:
            return f"{b:.1f} {birim}"
        b /= 1024
    return f"{b:.1f} TB"


class Iptal(Exception):
    pass


class Uygulama:
    def __init__(self, kok):
        self.kok = kok
        kok.title("Video İndirici")
        kok.geometry("560x330")
        kok.minsize(480, 310)
        self.olaylar = queue.Queue()
        self.iptal = threading.Event()
        self.calisiyor = False

        klasor = VARSAYILAN_KLASOR
        if AYAR_DOSYASI.exists():
            kayitli = AYAR_DOSYASI.read_text(encoding="utf-8").strip()
            if kayitli:
                klasor = Path(kayitli)
        self.klasor = tk.StringVar(value=str(klasor))
        self.url = tk.StringVar()
        self.kalite = tk.StringVar(value="En iyi kalite")
        self.liste = tk.BooleanVar(value=False)
        self.durum = tk.StringVar(value="Linki yapıştır, kaliteyi seç, İndir'e bas.")

        cer = ttk.Frame(kok, padding=14)
        cer.pack(fill="both", expand=True)
        cer.columnconfigure(0, weight=1)

        ttk.Label(cer, text="Video linki").grid(row=0, column=0, sticky="w")
        satir = ttk.Frame(cer)
        satir.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(2, 10))
        satir.columnconfigure(0, weight=1)
        self.url_kutu = ttk.Entry(satir, textvariable=self.url)
        self.url_kutu.grid(row=0, column=0, sticky="ew")
        ttk.Button(satir, text="Yapıştır", command=self.yapistir).grid(row=0, column=1, padx=(6, 0))

        ayar = ttk.Frame(cer)
        ayar.grid(row=2, column=0, columnspan=2, sticky="ew")
        ttk.Label(ayar, text="Kalite").pack(side="left")
        ttk.Combobox(ayar, textvariable=self.kalite, values=list(KALITELER),
                     state="readonly", width=18).pack(side="left", padx=(6, 14))
        ttk.Checkbutton(ayar, text="Oynatma listesinin tamamı", variable=self.liste).pack(side="left")

        ttk.Label(cer, text="Kayıt klasörü").grid(row=3, column=0, sticky="w", pady=(10, 0))
        ks = ttk.Frame(cer)
        ks.grid(row=4, column=0, columnspan=2, sticky="ew", pady=(2, 10))
        ks.columnconfigure(0, weight=1)
        ttk.Entry(ks, textvariable=self.klasor, state="readonly").grid(row=0, column=0, sticky="ew")
        ttk.Button(ks, text="Değiştir", command=self.klasor_sec).grid(row=0, column=1, padx=(6, 0))

        self.cubuk = ttk.Progressbar(cer, maximum=100)
        self.cubuk.grid(row=5, column=0, columnspan=2, sticky="ew")
        ttk.Label(cer, textvariable=self.durum, wraplength=520).grid(
            row=6, column=0, columnspan=2, sticky="w", pady=(4, 10))

        dugmeler = ttk.Frame(cer)
        dugmeler.grid(row=7, column=0, columnspan=2, sticky="ew")
        self.indir_d = ttk.Button(dugmeler, text="İndir", command=self.baslat)
        self.indir_d.pack(side="left")
        self.iptal_d = ttk.Button(dugmeler, text="İptal", command=self.iptal_et, state="disabled")
        self.iptal_d.pack(side="left", padx=6)
        ttk.Button(dugmeler, text="Klasörü aç", command=self.klasor_ac).pack(side="left")
        self.guncelle_d = ttk.Button(dugmeler, text="Güncelle", command=self.guncelle)
        self.guncelle_d.pack(side="right")

        kok.bind("<Return>", lambda e: self.baslat())
        self.url_kutu.focus_set()
        self.kok.after(100, self.olaylari_isle)
        if not ffmpeg_yolu():
            self.durum.set("Uyarı: ffmpeg bulunamadı; yüksek kalite ve MP3 çalışmayabilir.")

    # --- arayüz yardımcıları ---
    def yapistir(self):
        try:
            self.url.set(self.kok.clipboard_get().strip())
        except tk.TclError:
            pass

    def klasor_sec(self):
        yeni = filedialog.askdirectory(initialdir=self.klasor.get())
        if yeni:
            self.klasor.set(yeni)
            AYAR_DOSYASI.write_text(yeni, encoding="utf-8")

    def klasor_ac(self):
        k = Path(self.klasor.get())
        k.mkdir(parents=True, exist_ok=True)
        os.startfile(k)

    def mesgul(self, evet):
        self.calisiyor = evet
        self.indir_d.config(state="disabled" if evet else "normal")
        self.guncelle_d.config(state="disabled" if evet else "normal")
        self.iptal_d.config(state="normal" if evet else "disabled")

    def iptal_et(self):
        self.iptal.set()
        self.durum.set("İptal ediliyor...")

    # --- indirme ---
    def baslat(self):
        if self.calisiyor:
            return
        url = self.url.get().strip()
        if not url.startswith(("http://", "https://")):
            messagebox.showwarning("Video İndirici", "Geçerli bir link yapıştır (https:// ile başlamalı).")
            return
        self.iptal.clear()
        self.cubuk["value"] = 0
        self.durum.set("Video bilgisi alınıyor...")
        self.mesgul(True)
        threading.Thread(target=self.indir, args=(url,), daemon=True).start()

    def ilerleme(self, d):
        if self.iptal.is_set():
            raise Iptal()
        if d["status"] == "downloading":
            toplam = d.get("total_bytes") or d.get("total_bytes_estimate")
            inen = d.get("downloaded_bytes", 0)
            yuzde = inen / toplam * 100 if toplam else 0
            hiz = d.get("speed")
            kalan = d.get("eta")
            metin = f"İniyor: {boyut(inen)} / {boyut(toplam)}"
            if hiz:
                metin += f"  ·  {boyut(hiz)}/s"
            if kalan:
                metin += f"  ·  {int(kalan)} sn kaldı"
            info = d.get("info_dict") or {}
            if info.get("playlist_index") and info.get("n_entries"):
                metin = f"[{info['playlist_index']}/{info['n_entries']}] " + metin
            self.olaylar.put(("ilerleme", yuzde, metin))
        elif d["status"] == "finished":
            self.olaylar.put(("ilerleme", 100, "Parçalar birleştiriliyor..."))

    def islem(self, d):
        if d["status"] == "started":
            self.olaylar.put(("durum", "Dönüştürülüyor..."))

    def indir(self, url):
        kalite = KALITELER[self.kalite.get()]
        klasor = Path(self.klasor.get())
        klasor.mkdir(parents=True, exist_ok=True)
        ayarlar = {
            "format": format_secimi(kalite),
            "outtmpl": str(klasor / "%(title).150B [%(id)s].%(ext)s"),
            "noplaylist": not self.liste.get(),
            "windowsfilenames": True,
            "progress_hooks": [self.ilerleme],
            "postprocessor_hooks": [self.islem],
            "quiet": True,
            "no_warnings": True,
            "noprogress": True,
        }
        ff = ffmpeg_yolu()
        if ff:
            ayarlar["ffmpeg_location"] = ff
        if shutil.which("deno") is None and shutil.which("node"):
            ayarlar["js_runtimes"] = {"node": {}}  # YouTube'un tüm kaliteleri için
        if kalite == "mp3":
            ayarlar["postprocessors"] = [{
                "key": "FFmpegExtractAudio", "preferredcodec": "mp3", "preferredquality": "192"}]
        else:
            ayarlar["merge_output_format"] = "mp4"
        try:
            with yt_dlp.YoutubeDL(ayarlar) as ydl:
                info = ydl.extract_info(url, download=True)
            baslik = (info or {}).get("title", "Video")
            self.olaylar.put(("bitti", f"Tamam: {baslik}"))
        except Iptal:
            self.olaylar.put(("hata", "İndirme iptal edildi.", False))
        except yt_dlp.utils.DownloadError as e:
            self.olaylar.put(("hata", self.hata_metni(str(e)), True))
        except Exception as e:  # beklenmeyen
            if self.iptal.is_set():
                self.olaylar.put(("hata", "İndirme iptal edildi.", False))
            else:
                self.olaylar.put(("hata", f"Beklenmeyen hata: {e}", True))

    @staticmethod
    def hata_metni(ham):
        k = ham.lower()
        if "drm" in k:
            return "Bu video kopya korumalı (DRM); indirilemez."
        if "unsupported url" in k:
            return "Bu site desteklenmiyor."
        if "sign in" in k or "login" in k or "private" in k:
            return "Bu video giriş istiyor ya da gizli; indirilemedi."
        if "http error 403" in k or "unable to extract" in k:
            return "Site değişmiş olabilir. 'Güncelle'ye basıp tekrar dene.\n\n" + ham[:300]
        return ham.replace("ERROR: ", "")[:400]

    # --- güncelleme ---
    def guncelle(self):
        if self.calisiyor:
            return
        self.mesgul(True)
        self.durum.set("yt-dlp güncelleniyor...")
        threading.Thread(target=self.guncelle_calistir, daemon=True).start()

    def guncelle_calistir(self):
        python = Path(sys.executable)
        if python.name.lower() == "pythonw.exe":
            python = python.with_name("python.exe")
        sonuc = subprocess.run(
            [str(python), "-m", "pip", "install", "-q", "--upgrade", "yt-dlp[default]"],
            capture_output=True, text=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        if sonuc.returncode == 0:
            self.olaylar.put(("bitti", "Güncellendi. Değişikliğin geçmesi için programı kapatıp aç."))
        else:
            self.olaylar.put(("hata", "Güncelleme başarısız:\n" + sonuc.stderr[-400:], True))

    # --- olay döngüsü ---
    def olaylari_isle(self):
        try:
            while True:
                olay = self.olaylar.get_nowait()
                tur = olay[0]
                if tur == "ilerleme":
                    self.cubuk["value"] = olay[1]
                    self.durum.set(olay[2])
                elif tur == "durum":
                    self.durum.set(olay[1])
                elif tur == "bitti":
                    self.cubuk["value"] = 100
                    self.durum.set(olay[1])
                    self.mesgul(False)
                elif tur == "hata":
                    self.cubuk["value"] = 0
                    self.durum.set(olay[1].splitlines()[0])
                    self.mesgul(False)
                    if olay[2]:
                        messagebox.showerror("Video İndirici", olay[1])
        except queue.Empty:
            pass
        self.kok.after(100, self.olaylari_isle)


if __name__ == "__main__":
    kok = tk.Tk()
    try:
        ttk.Style().theme_use("vista")
    except tk.TclError:
        pass
    Uygulama(kok)
    kok.mainloop()
