# freeAudio Desktop 2026.12.1

[Türkçe](#türkçe) · [English](#english)

## Türkçe

Radyo, podcast, sesli kitap ve yerel müzik için erişilebilir Windows uygulaması. Windows 10 ve 11 (x64) üzerinde çalışır. Arayüzü Türkçe ve İngilizcedir. NVDA veya Python kurulu olması gerekmez.

Geliştiren ve yayımlayan: Selçuk Uçar.

### İndirme ve kurma

Dosyalar [Releases](https://github.com/selcukucar/freeAudio-desktop/releases/latest) sayfasındadır.

- **Kurulum:** `win64-setup.exe` dosyasını açın. Tüm kullanıcılar seçeneği Program Files klasörüne kurar ve yönetici izni ister. Yalnız bu kullanıcı seçeneği izin istemez.
- **Taşınabilir:** ZIP dosyasını yazılabilir bir klasöre tamamen çıkarın ve `freeAudioDesktop.exe` dosyasını açın. Ayarlar yanındaki `data` klasöründe tutulur.

Paketler dijital olarak imzalı değildir. Windows bu nedenle yayıncıyı bilinmiyor olarak gösterebilir. Ayrıntı: [SIGNING.md](SIGNING.md).

### Neler yapabilirsiniz

- Binlerce radyo istasyonunda arama, favoriler, canlı yayında geri alma
- Çalan radyoyu dinlemeden bağımsız kaydetme, planlı kayıt
- Podcast aboneliği, bölüm indirme, çevrimdışı dinleme
- LibriVox, Gutenberg ve GETEM sesli kitapları (GETEM için üyelik gerekir)
- Yerel müzik, yer imleri, sesli ve yazılı notlar
- Kaldığınız yerden devam etme, dinleme geçmişi, uyku zamanlayıcısı
- Ses efektleri, hız ve perde ayarı, ikinci bir aygıta ses verme

### Kullanım

Ana pencerede yalnız en çok kullanılan denetimler, menü çubuğunda bütün işlevler bulunur. Menüye **Alt** ile girin. Sık kullanılan tuşlar:

| Tuş | İşlev |
| --- | --- |
| F1 | Yardım |
| F5 / F6 | Sesi azalt / artır |
| F8 | Durdur; yeniden basınca son dinleneni oynat |
| Ctrl+Shift+L | Kütüphane |
| Ctrl+Shift+C | Dinlemeye devam et |
| Ctrl+Alt+Shift+P | Başka programdayken duraklat veya sürdür |
| Ctrl+Alt+Shift+E | Başka programdayken radyo kaydını başlat veya durdur |

Bütün kısayollar Yardım menüsündedir ve Araçlar, Komutlar ve kısayollar penceresinden değiştirilebilir. Hangi iletileri duyacağınızı Ayarlar’ın Erişilebilirlik sayfasından seçin. NVDA eklentisini de kullanıyorsanız aynı tuşların iki yerde işlememesi için birinin kısayollarını değiştirin.

### Verileriniz

Kurulu sürüm ayarları ve kitaplıkları `%APPDATA%\freeAudioDesktop` klasöründe tutar. Güncelleme bunları korur.

**Kaldırma kalıntı bırakmaz:** program dosyaları, kısayollar, ayarlar, kitaplıklar, otomatik yedekler ve günlükler birlikte silinir. Tüm kullanıcılar için kurulduysa bilgisayardaki diğer Windows hesaplarının freeAudio Desktop ayarları da silinir. Ses kayıtlarınıza ve indirdiğiniz podcastlere dokunulmaz. Ayarlarınızı saklamak isterseniz kaldırmadan önce Dosya menüsünden profil yedeği alın.

2.2.1 ve önceki sürümlerin kaldırma işlemi ayarları silmez. Önce 2026.12 sürümüne güncellerseniz temiz kaldırma geçerli olur.

### Bilinen sınırlar

- Müzik tanıma ve bazı MP3 dönüştürmeleri FFmpeg gerektirir. Pakete dahil değildir; Ayarlar’dan seçilir.
- Planlı işler yalnız uygulama açıkken çalışır. Bildirim alanında gizli olması yeterlidir.
- Başka bir programın kullandığı genel kısayol çalışmaz; Komutlar ve kısayollar penceresinde belirtilir.

### Geri bildirim

Uygulamada Yardım, Geri bildirim gönder seçeneğini kullanın. İletiniz doldurulmuş bir GitHub sayfasında açılır ve orada gönderilir; GitHub hesabı gerekir, iletiler herkese açıktır. Doğrudan [GitHub’da da kayıt açabilirsiniz](https://github.com/selcukucar/freeAudio-desktop/issues).

## English

An accessible Windows application for radio, podcasts, audio books and local music. It runs on Windows 10 and 11 (x64) in Turkish and English. Neither NVDA nor Python needs to be installed.

Developed and published by Selçuk Uçar.

- **Setup:** run `win64-setup.exe` from [Releases](https://github.com/selcukucar/freeAudio-desktop/releases/latest). All users installs to Program Files and asks for administrator permission; current user does not.
- **Portable:** extract the whole ZIP to a writable folder and run `freeAudioDesktop.exe`. Settings stay in the `data` folder next to it.
- **Language:** Araçlar (Tools), Dil / Language.

The main window has only the most used controls; every command is in the menu bar (press **Alt**). Choose which messages you hear on the Accessibility page of Settings. F1 opens the guide, F5 and F6 change the volume, and F8 stops or plays the last media. All shortcuts are listed in the Help menu and can be changed in Tools, Commands and shortcuts.

**Uninstalling leaves nothing behind:** program files, shortcuts, settings, libraries, automatic backups and logs are removed together, for every Windows account if it was installed for all users. Your recordings and downloaded podcasts are kept. To keep your settings, create a profile backup from the File menu first. Versions up to 2.2.1 do not delete settings when uninstalled; update to 2026.12 first.

The packages are not digitally signed, so Windows may show the publisher as unknown. Music recognition and some MP3 conversions need your own copy of FFmpeg. Send feedback from the Help menu, which opens a filled-in GitHub page to submit (a GitHub account is needed and messages are public), or [open an issue](https://github.com/selcukucar/freeAudio-desktop/issues).

## Geliştirme / Development

Windows x64, Python 3.14:

```
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements-build.txt
.venv\Scripts\python tools/fetch_vendor.py
.venv\Scripts\python prepare.py
.venv\Scripts\python main.py --data-dir .test-profile --language tr
.venv\Scripts\python -m unittest discover -s tests -v
.venv\Scripts\python main.py --smoke-test --data-dir .smoke-profile --language en
.venv\Scripts\python build.py --build-dir .build --output-dir releases --iscc "C:\tools\Inno Setup\ISCC.exe"
```

- `desktop/` Windows uygulaması; `vendor/freeAudio/` uyarlanmış özgün motor ve içerik modülleri. / The Windows application; the adapted original engine.
- Metinler `desktop/help_content.py` ve `prepare.py` dosyalarındadır; değişiklikten sonra `prepare.py` çalıştırın. / Texts; run `prepare.py` after changing them.
- `release-channel.json`: `repository` güncelleme deposu, `feedback_url` JSON kabul eden HTTPS geri bildirim adresi, `feedback_email` isteğe bağlı e-posta adresi. Boş alanlarda geri bildirim GitHub üzerinden gider. / Update repository, optional HTTPS feedback endpoint and e-mail address; empty values use GitHub.
- Veri biçimi değişirse `storage.py` içindeki `schema_version` için kayıpsız taşıma ekleyin. / Add a lossless migration when the data format changes.
- Yayımlama: [RELEASING.md](RELEASING.md). Önceki doğrulamalar: [TEST-REPORT.md](TEST-REPORT.md).

## Emek ve teşekkür / Credits

freeAudio Desktop, Çağrı Doğan tarafından geliştirilen [freeAudio NVDA eklentisi](https://github.com/Surveyor123/freeAudio) temel alınarak Selçuk Uçar tarafından bağımsız bir Windows uygulamasına dönüştürülmüş ve geliştirilmiştir. / Based on the freeAudio NVDA add-on by Çağrı Doğan.

Temel commit / base commit: f1ade61be7e5badd43dd9b58cba80ae26959148b. Kaynak kodu GNU GPL v2 ile lisanslıdır ([LICENSE](LICENSE)); üçüncü taraf bileşenler / third-party components: [THIRD-PARTY.md](THIRD-PARTY.md).
