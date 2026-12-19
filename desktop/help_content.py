"""User guide, release news and shortcut list, separate from developer documentation.

A section body is plain text: a line starting with '- ' is a list item and a
line of the form 'key | description' is a shortcut row. Everything else is a
paragraph.
"""
import html
from .credits import credits_text

LIBRARY_KEYS = {
    'tr': [
        ('F1', 'Yardım'), ('F2', 'Çalanı bildir'), ('F3 / F4', 'Önceki / sonraki istasyon, bölüm veya parça'),
        ('Shift+F3 / Shift+F4', 'Önceki / sonraki podcast, kitap kısmı veya müzik kutusu öğesi'),
        ('F5 / F6', 'Sesi azalt / artır'), ('F7', 'Duraklat veya sürdür'), ('F8', 'Durdur veya son dinleneni oynat'),
        ('F9', 'Seçili favoriyi yeniden adlandır'), ('F11', 'Ses çıkış aygıtını seç'), ('F12', 'Bulunduğunuz yere yer imi ekle'),
        ('Alt+1 … Alt+8', 'Sekmeye geç'), ('Ctrl+Tab / Ctrl+Shift+Tab', 'Sonraki / önceki sekme'),
        ('Alt+R', 'İstasyon arama alanı'), ('Alt+V', 'Seçili istasyonu favorilere ekle'),
        ('Alt+Sol / Alt+Sağ', '1 saniye geri / ileri'), ('Ctrl+1 … Ctrl+0', 'Ses efektlerini aç veya kapat'),
        ('Enter', 'Listede seçili öğeyi oynat'), ('Uygulamalar tuşu veya Shift+F10', 'Seçili öğenin menüsü'),
        ('Nokta', 'Öğeyi toplu silme için işaretle'), ('Shift+Home / Shift+End', 'Başa / sona kadar işaretle'),
        ('Delete', 'Seçili veya işaretli öğeleri listeden kaldır'),
        ('Virgül', 'Favoriyi veya müzik kutusu öğesini taşı: önce öğede, sonra yeni yerinde basın'),
        ('Esc', 'Kütüphaneyi kapat; çalma sürer')],
    'en': [
        ('F1', 'Help'), ('F2', 'Announce what is playing'), ('F3 / F4', 'Previous / next station, episode or track'),
        ('Shift+F3 / Shift+F4', 'Previous / next podcast, book part or jukebox entry'),
        ('F5 / F6', 'Decrease / increase volume'), ('F7', 'Pause or resume'), ('F8', 'Stop, or play the last media'),
        ('F9', 'Rename the selected favourite'), ('F11', 'Choose the audio output device'), ('F12', 'Add a bookmark at the current position'),
        ('Alt+1 … Alt+8', 'Go to a tab'), ('Ctrl+Tab / Ctrl+Shift+Tab', 'Next / previous tab'),
        ('Alt+R', 'Station search field'), ('Alt+V', 'Add the selected station to favourites'),
        ('Alt+Left / Alt+Right', 'Back / forward 1 second'), ('Ctrl+1 … Ctrl+0', 'Turn audio effects on or off'),
        ('Enter', 'Play the item selected in a list'), ('Applications key or Shift+F10', 'Menu of the selected item'),
        ('Period', 'Mark an item for removal together with others'), ('Shift+Home / Shift+End', 'Mark up to the start / end'),
        ('Delete', 'Remove the selected or marked items from the list'),
        ('Comma', 'Move a favourite or jukebox entry: press on the item, then at its new place'),
        ('Esc', 'Close the library; playback continues')],
}

MAIN_KEYS = {
    'tr': [('Alt veya F10', 'Menü çubuğu'), ('F1', 'Yardım'), ('F5 / F6', 'Sesi azalt / artır'),
           ('F8', 'Durdur; yeniden basınca son dinleneni oynat')],
    'en': [('Alt or F10', 'Menu bar'), ('F1', 'Help'), ('F5 / F6', 'Decrease / increase volume'),
           ('F8', 'Stop; press again to play the last media')],
}

_WINDOW_KEYS = {
    'tr': [('Ctrl+Shift+L', 'Kütüphane'), ('Ctrl+Shift+C', 'Dinlemeye devam et'), ('Ctrl+Shift+D', 'İndirmeler'),
           ('Ctrl+Shift+H', 'Dinleme geçmişi'), ('Ctrl+Shift+T', 'Uyku zamanlayıcısı'),
           ('Ctrl+Shift+Sol / Sağ', 'Önceki / sonraki bölüm'), ('Ctrl+Shift+S', 'Ayarlar'),
           ('Ctrl+Shift+K', 'Komutlar ve kısayollar'), ('Ctrl+Shift+N', 'Bildirim geçmişi'),
           ('Ctrl+Shift+G', 'Dil'), ('Ctrl+Shift+B', 'Profil yedeği'), ('Ctrl+Shift+U', 'Güncellemeleri denetle'),
           ('Ctrl+Shift+F', 'Geri bildirim'), ('Ctrl+Shift+M', 'Bildirim alanına gizle'),
           ('Ctrl+Shift+F1', 'Yardım'), ('Ctrl+Shift+F2', 'Hakkında'), ('Ctrl+Shift+F3', 'Klavye kısayolları listesi'),
           ('Ctrl+Shift+Q', 'Çıkış')],
    'en': [('Ctrl+Shift+L', 'Library'), ('Ctrl+Shift+C', 'Continue listening'), ('Ctrl+Shift+D', 'Downloads'),
           ('Ctrl+Shift+H', 'Listening history'), ('Ctrl+Shift+T', 'Sleep timer'),
           ('Ctrl+Shift+Left / Right', 'Previous / next episode or chapter'), ('Ctrl+Shift+S', 'Settings'),
           ('Ctrl+Shift+K', 'Commands and shortcuts'), ('Ctrl+Shift+N', 'Notification history'),
           ('Ctrl+Shift+G', 'Language'), ('Ctrl+Shift+B', 'Profile backup'), ('Ctrl+Shift+U', 'Check for updates'),
           ('Ctrl+Shift+F', 'Feedback'), ('Ctrl+Shift+M', 'Hide to the notification area'),
           ('Ctrl+Shift+F1', 'Help'), ('Ctrl+Shift+F2', 'About'), ('Ctrl+Shift+F3', 'List of keyboard shortcuts'),
           ('Ctrl+Shift+Q', 'Exit')],
}

_GLOBAL_KEYS = {
    'tr': [('R', 'Kütüphane'), ('O', 'Podcastler'), ('L', 'Sesli kitaplar'), ('U', 'Müzik kutusu'),
           ('P', 'Duraklat veya sürdür'), ('S', 'Durdur'), ('E', 'Anlık kaydı başlat veya durdur'),
           ('I', 'Çalanı bildir'), ('V', 'Çalan istasyonu favorilere ekle; podcast veya kitapsa indir'), ('B', 'Yer imi ekle'),
           ('Yukarı / Aşağı', 'Sesi artır / azalt'), ('Sol / Sağ', 'Önceki / sonraki istasyon'),
           ('F3 / F4', 'Önceki / sonraki istasyon, bölüm veya parça'), ('F5 / F6', 'Önceki / sonraki podcast veya kitap kısmı'),
           ('J / K', '15 saniye geri / ileri'), ('F9 / F10', '1 saniye geri / ileri'),
           ('T', 'Zaman kaydırmayı aç veya kapat'), ('F7 / F8', 'Çalma hızını azalt / artır'),
           ('M', 'Sesi ikinci bir aygıta da ver'), ('W', 'Kayıt klasörünü aç')],
    'en': [('R', 'Library'), ('O', 'Podcasts'), ('L', 'Audio books'), ('U', 'Jukebox'),
           ('P', 'Pause or resume'), ('S', 'Stop'), ('E', 'Start or stop instant recording'),
           ('I', 'Announce what is playing'), ('V', 'Add the station to favourites; downloads an episode or book'), ('B', 'Add a bookmark'),
           ('Up / Down', 'Increase / decrease volume'), ('Left / Right', 'Previous / next station'),
           ('F3 / F4', 'Previous / next station, episode or track'), ('F5 / F6', 'Previous / next podcast or book part'),
           ('J / K', 'Back / forward 15 seconds'), ('F9 / F10', 'Back / forward 1 second'),
           ('T', 'Turn time shift on or off'), ('F7 / F8', 'Decrease / increase playback speed'),
           ('M', 'Mirror audio to a second device'), ('W', 'Open the recordings folder')],
}


def _rows(items, prefix=''):
    return '\n'.join(prefix + key + ' | ' + text for key, text in items)


GUIDES = {
    'tr': [
        ('Başlarken', '''freeAudio Desktop ile radyo, podcast, sesli kitap ve kendi müziklerinizi dinleyebilirsiniz. Uygulama bağımsızdır; bir ekran okuyucunun kurulu olması gerekmez.
İlk yayınınızı açmak için:
- Ana penceredeki Kütüphaneyi aç düğmesine basın.
- Arama alanına istasyonun adını yazın.
- Sonuç listesinde okla istasyonu seçip Enter tuşuna basın.
Yayınlar, arama ve indirme internet bağlantısı gerektirir.'''),
        ('Ana pencere ve menüler', '''Ana pencerede yalnız en çok kullanılan denetimler bulunur: favori istasyonlarınız, Kütüphaneyi aç, durdur veya son dinleneni oynat ve ses düzeyi. Diğer düğmeler işe yarayacakları zaman görünür: bir şey açıkken duraklat, podcast ve kitaplarda önceki ve sonraki bölüm, canlı radyoda kayıt. Favoriler listesi, favoriniz varsa görünür ve uygulama açıldığında odak oradadır; okla seçip Enter ile çalın. Bütün işlevler menü çubuğundadır. Menüye Alt veya F10 ile girin; sağ ve sol okla menüler, aşağı ve yukarı okla seçenekler arasında gezin.
- Dosya: kütüphane, dinlemeye devam et, indirmeler, dinleme geçmişi, profil yedeği, bildirim alanına gizle ve çıkış.
- Oynatma: durdur, duraklat, önceki ve sonraki bölüm, ses düzeyi, çıkış aygıtı, kayıt ve uyku zamanlayıcısı.
- Kütüphane: kütüphanenin her sekmesine doğrudan geçiş.
- Araçlar: ayarlar, komutlar ve kısayollar, dil, bildirim geçmişi.
- Yardım: bu kılavuz, kısayol listesi, yenilikler, geri bildirim, güncelleme ve hakkında.
Bir seçeneğin kısayolu varsa menüde yanında yazar.'''),
        ('Ana pencere kısayolları', 'Bu tuşlar ana pencere etkinken çalışır. Araçlar menüsündeki Komutlar ve kısayollar penceresinden Ctrl+Shift bileşimlerini değiştirebilir veya kapatabilirsiniz.\n'
         + _rows(MAIN_KEYS['tr'] + _WINDOW_KEYS['tr'])),
        ('Kütüphane kısayolları', 'Bu tuşlar kütüphane penceresinde çalışır.\n' + _rows(LIBRARY_KEYS['tr'])),
        ('Her yerde çalışan kısayollar', 'Başka bir programdayken de bu tuşlarla freeAudio’yu yönetebilirsiniz.\n'
         + _rows(_GLOBAL_KEYS['tr'], 'Ctrl+Alt+Shift+') + '\nCtrl+Shift+F7 / F8 | Perdeyi düşür / yükselt\n'
         'Bir bileşim başka bir programca kullanılıyorsa çalışmaz ve Komutlar ve kısayollar penceresinde belirtilir. Aynı pencerede yeni bir tuş atayabilir, kısayolu boş bırakarak kapatabilir veya varsayılana dönebilirsiniz. Güncel atamaların tamamı Yardım menüsündeki Klavye kısayolları penceresindedir.'),
        ('Oynatma ve ses düzeyi', '''F8 çalmayı veya süren bağlantıyı durdurur; yeniden basınca son dinlenen açılır. Duraklat düğmesi çalanı duraklatır; düğmenin adı Sürdür olur ve kaldığı yerden devam ettirir. Durdurmak, süren kayıtları etkilemez.
F5 sesi 5 puan azaltır, F6 artırır. Ses düzeyi alanında okları kullanabilir veya sayı yazıp Enter ile de uygulayabilirsiniz. Aralık 0–200’dür; 100’ün üzeri sesi yükseltir ve bozulmaya yol açabilir. Uygulama yeniden açıldığında ses en çok 100 olur.'''),
        ('Radyo ve favoriler', '''Tüm İstasyonlar sekmesinde istasyon arayın veya ülke seçin. Alt+V seçili istasyonu favorilere ekler. Özel istasyon ekle düğmesiyle kendi yayın adresinizi girebilirsiniz.
Favoriler sekmesinde F9 istasyonu yeniden adlandırır, virgül yerini değiştirir, Delete listeden çıkarır. Her favori için Komutlar ve kısayollar penceresinden ayrı bir tuş atayabilirsiniz.'''),
        ('Radyo kaydı', '''Çalan radyoyu kaydetmek için ana penceredeki Radyo kaydını başlat düğmesini, Oynatma menüsünü veya Ctrl+Alt+Shift+E tuşlarını kullanın. Aynı komut kaydı bitirir ve dosyanın yerini bildirir.
Kayıt, dinlemeden bağımsızdır: yayını durdursanız veya başka bir şey açsanız da sürer. Planlı kayıtları kütüphanenin Kayıt sekmesinden ekleyin. Planlı işlerin başlaması için uygulama açık olmalıdır; bildirim alanında gizli olması yeterlidir.
Kayıt klasörünü Ayarlar’daki Kayıt sayfasından değiştirebilirsiniz. Alan boşsa Belgeler içindeki freeAudio Recordings klasörü kullanılır. Klasör kullanılamıyorsa hata bildirilir, başka bir yere yazılmaz.'''),
        ('Canlı yayında geri alma', 'Zaman kaydırmayı Ayarlar’dan veya Ctrl+Alt+Shift+T ile açın. Ardından Ctrl+Alt+Shift+J 15 saniye geri, K 15 saniye ileri götürür. Canlı yayına yetiştiğinizde K sizi canlı yayına döndürür.'),
        ('Podcastler', '''Podcastler sekmesinde podcast arayın veya RSS adresini girip abone olun. Bölümü seçip Enter ile oynatın. Kaldığınız yer saklanır.
Bir bölümü indirmek için listede Uygulamalar tuşuna veya Shift+F10’a basıp Bölümü indir seçeneğini kullanın. Önizlemeden indirmek için abone olmak gerekmez.'''),
        ('İndirmeler', '''Dosya menüsündeki İndirmeler penceresi süren ve biten indirmeleri gösterir. Podcast adına ve dinlenme durumuna göre süzebilirsiniz. Aynı anda iki bölüm iner; pencereyi kapatmak indirmeyi durdurmaz.
Listeden kaldır dosyayı korur. Dosyayı sil ayrıca onay ister.'''),
        ('Sesli kitaplar', 'LibriVox, Gutenberg ve GETEM kaynakları desteklenir. GETEM için kendi üyeliğiniz gerekir. Kitabı kitaplığınıza eklediğinizde kaldığınız bölüm ve konum saklanır.'),
        ('Dinlemeye devam et ve geçmiş', 'Dinlemeye devam et, yarım kalan podcast ve kitapları konumlarıyla listeler; Enter kaldığı yerden sürdürür. Dinleme geçmişi son 200 farklı medyayı gösterir. Geçmişi temizlemek dosyaları silmez.'),
        ('Müzik kutusu ve yer imleri', '''Müzik Kutusu sekmesine ses dosyaları veya klasörler ekleyin. Dosyayı taşır veya adını değiştirirseniz yeniden eklemeniz gerekir.
Podcast, kitap veya dosya çalarken kütüphanede F12 ile yer imi ekleyin. Yer imine metin veya sesli not iliştirebilirsiniz.'''),
        ('Uyku zamanlayıcısı', '''Oynatma menüsünden açın; 15, 30, 60 dakika veya 1–480 dakika arasında bir süre seçin. Podcast ve kitaplarda bölüm sonunu da seçebilirsiniz. Süre dolunca çalma durur; kayıt ve indirmeler sürer.
Bilgisayarı kapat seçilirse 60 saniye önce uyarı verilir ve iptal edebilirsiniz. Kayıt veya indirme sürüyorsa bilgisayar kapatılmaz. Zamanlayıcı yalnız bu oturum içindir; penceresini kapatmak onu iptal etmez.'''),
        ('Ayarlar', '''Ayarlar Kategoriler listesiyle açılır: Genel, Çalma ve ses, Erişilebilirlik, Kayıt, Kütüphane. Okla kategoriyi seçin, Tab ile ayarlarına geçin. Ctrl+Tab her yerden sonraki kategoriye götürür.
Bir ayarı değiştirdiğinizde Uygula düğmesi görünür. Uygula, pencereyi kapatmadan kaydeder ve sizi kategorilere döndürür; kaydedilmemiş değişiklik kalmayınca düğme kaybolur. Tamam kaydedip kapatır. İptal, son uygulamadan sonraki değişiklikleri ve denediğiniz ses efektlerini geri alır.
- Genel: açılışta son dinleneni sürdürme, favori istasyonları ana pencerede gösterme ve güncelleme denetimi.
- Erişilebilirlik: hangi iletileri duyacağınız. Listede her tür için Boşluk ile işareti kaldırın veya koyun: oynatma, ses düzeyi, kayıt, indirme, arama sonuçları, listelerde gezinme, uyku zamanlayıcısı ve ek açıklamalar. Hatalar, uyarılar ve komutlarınızın yanıtları her zaman okunur. Duymadığınız iletiler de Bildirim geçmişinde kalır. Parça değişikliklerinin hangi sesle okunacağı ve braille seçeneği de buradadır; braille için NVDA veya JAWS ve bir braille ekranı gerekir.
- Kütüphane: kullanmadığınız Podcast, Sesli Kitaplar veya Müzik Kutusu sekmelerini kapatma.
Müzik tanıma ve bazı kayıt dönüştürmeleri için FFmpeg gerekir. Uygulamayla birlikte gelmez; ffmpeg.exe dosyanızı Ayarlar’dan seçin.'''),
        ('Bildirim alanı', 'Dosya menüsündeki Bildirim alanına gizle ana pencereyi kapatmadan gizler; çalma, kayıt, indirme ve her yerde çalışan kısayollar sürer. Geri getirmek için Windows+B ile bildirim alanına gidip freeAudio Desktop üzerinde Enter’a basın veya uygulamayı yeniden başlatın: açık olan pencere öne gelir.'),
        ('Geri bildirim gönderme', '''Yardım menüsünden Geri bildirim gönder’i seçin. Türü, konuyu ve iletinizi tek pencerede yazın. Eklenecek teknik bilgiler pencerede aynen gösterilir; istemezseniz onay kutusunu kaldırın. Dinledikleriniz ve dosya yollarınız eklenmez.
İletiniz bu pencereden gönderilmez. GitHub’da devam et düğmesi, onayınızı aldıktan sonra tarayıcınızda doldurulmuş bir GitHub sayfası açar. GitHub’da oturum açıp formu orada gönderin. GitHub hesabı gerekir ve iletiler herkese açıktır.
Pencereyi göndermeden kapatırsanız yazdıklarınız bir sonraki açılışa kadar saklanır.'''),
        ('Güncelleme', '''Açılışta denetim seçiliyse yeni sürüm bir kez bildirilir ve ana pencerede güncelleme düğmesi görünür. Güncelleme penceresi yenilikleri indirmeden önce gösterir. Siz seçmeden hiçbir şey indirilmez. Güncellemeden sonraki ilk açılışta yenilikler bir kez daha gösterilir. Kurulu sürüm, güncellemeyi indirip kurar ve yeniden açılır; ayarlarınız korunur.
Taşınabilir sürümde yeni ZIP dosyası indirilir. Uygulamayı kapatın, ZIP’i açın ve eski data klasörünüzü koruyun.
Paketler dijital olarak imzalı değildir. İndirilen dosyanın yayımlanan dosyayla aynı olduğu denetlenir, ancak bu bir yayıncı imzası değildir; Windows yayıncıyı bilinmiyor olarak gösterebilir.'''),
        ('Yedekleme', 'Dosya menüsündeki Profil yedekleme ve geri yükleme; ayarları, favorileri, abonelikleri, kitaplıkları, konumları ve yer imlerini bir ZIP dosyasına yazar. Kayıtlar, indirilen dosyalar ve hesap parolaları yedeğe girmez. Geri yükleme uygulamanın sonraki açılışında yapılır; önce mevcut profiliniz yedeklenir.'),
        ('Verileriniz ve kaldırma', '''Kurulu sürümün ayarları ve kitaplıkları AppData\\Roaming\\freeAudioDesktop klasöründedir. Taşınabilir sürüm bunları EXE yanındaki data klasöründe tutar; kaldırmak için klasörü silmeniz yeterlidir.
Kurulu sürümü Windows Ayarlar’dan kaldırdığınızda program dosyaları, kısayollar, ayarlar, kitaplıklar, otomatik yedekler ve günlükler birlikte silinir. Tüm kullanıcılar için kurulduysa bu, bilgisayardaki her Windows hesabı için geçerlidir. Ek bir işlem gerekmez. Ayarlarınızı ileride kullanacaksanız kaldırmadan önce profil yedeği alın ve başka bir klasöre kaydedin.
Kendi ses kayıtlarınız ve indirdiğiniz podcastler sizin dosyalarınızdır; kaldırma bunlara dokunmaz.'''),
        ('Sorun giderme', '''- Ses yok: Oynatma menüsünden çıkış aygıtını ve ses düzeyini denetleyin.
- Kısayol çalışmıyor: Araçlar, Komutlar ve kısayollar penceresinde kullanılamayanlar listesine bakın.
- Bir bildirimi kaçırdınız: Araçlar, Bildirim geçmişi son iletileri gösterir.
- Çok fazla veya çok az ileti duyuyorsunuz: Ayarlar, Erişilebilirlik sayfasından seçin.
- Yayın açılmıyor: istasyon yayında olmayabilir; başka bir istasyonla deneyin.
- Sorun sürüyorsa Yardım menüsünden geri bildirim gönderin.'''),
    ],
    'en': [
        ('Getting started', '''freeAudio Desktop plays radio, podcasts, audio books and your own music. It is a stand-alone application and does not need a screen reader to be installed.
To open your first station:
- Choose Open library in the main window.
- Type the name of a station in the search field.
- Select a station in the results with the arrow keys and press Enter.
Stations, search and downloads need an internet connection.'''),
        ('Main window and menus', '''The main window only contains what is used most: your favourite stations, Open library, stop or play last media, and the volume. Other buttons appear when they can do something: pause while media is open, previous and next for episodes and books, and recording for live radio. The favourites list appears when you have favourites and has the focus when the application opens; choose a station with the arrow keys and press Enter. Every command is in the menu bar. Press Alt or F10 to reach it, Left and Right to move between menus, and Up and Down to move between commands.
- File: library, continue listening, downloads, listening history, profile backup, hide to the notification area and exit.
- Playback: stop, pause, previous and next episode, volume, output device, recording and sleep timer.
- Library: go directly to any library tab.
- Tools: settings, commands and shortcuts, language, notification history.
- Help: this guide, the shortcut list, what’s new, feedback, updates and about.
A command that has a shortcut shows it in the menu.'''),
        ('Main window shortcuts', 'These keys work while the main window is active. The Ctrl+Shift combinations can be changed or turned off in Tools, Commands and shortcuts.\n'
         + _rows(MAIN_KEYS['en'] + _WINDOW_KEYS['en'])),
        ('Library shortcuts', 'These keys work in the library window.\n' + _rows(LIBRARY_KEYS['en'])),
        ('Shortcuts that work everywhere', 'These keys control freeAudio while you are using another program.\n'
         + _rows(_GLOBAL_KEYS['en'], 'Ctrl+Alt+Shift+') + '\nCtrl+Shift+F7 / F8 | Lower / raise pitch\n'
         'A combination that another program already uses does not work and is reported in Commands and shortcuts. There you can assign a different key, leave the shortcut empty to turn it off, or return to the default. Help, Keyboard shortcuts lists all current assignments.'),
        ('Playback and volume', '''F8 stops playback or a pending connection; pressing it again opens the last media. Pause pauses the current media; the button then becomes Resume and continues from the same place. Stopping does not affect recordings.
F5 lowers the volume by 5 and F6 raises it. In the Volume field you can also use the arrow keys, or type a number and press Enter. The range is 0 to 200; values above 100 amplify the sound and may distort it. The volume is at most 100 when the application starts again.'''),
        ('Radio and favourites', '''Search for a station or choose a country on the All Stations tab. Alt+V adds the selected station to your favourites. Add custom station accepts your own stream address.
On the Favourites tab F9 renames a station, comma moves it and Delete removes it. You can assign a separate key to every favourite in Commands and shortcuts.'''),
        ('Recording radio', '''To record the playing station use Start radio recording in the main window, the Playback menu or Ctrl+Alt+Shift+E. The same command ends the recording and reports where the file is.
Recording is independent of listening: it continues if you stop the station or play something else. Add scheduled recordings on the Recording tab of the library. The application must be running for scheduled jobs to start; it may be hidden in the notification area.
Change the recordings folder on the Recording page of Settings. If the field is empty, freeAudio Recordings in Documents is used. If the folder is unavailable you get an error; nothing is written elsewhere.'''),
        ('Rewinding live radio', 'Turn on time shift in Settings or with Ctrl+Alt+Shift+T. Ctrl+Alt+Shift+J then goes back 15 seconds and K goes forward 15 seconds. Once you have caught up, K returns to the live station.'),
        ('Podcasts', '''On the Podcasts tab search for a podcast, or enter an RSS address to subscribe. Select an episode and press Enter to play it. Your position is saved.
To download an episode press the Applications key or Shift+F10 in the list and choose Download episode. Downloading from the preview does not need a subscription.'''),
        ('Downloads', '''File, Downloads shows active and finished downloads. Filter them by podcast or by listened status. Two episodes download at a time, and closing the window does not stop them.
Remove from list keeps the file. Delete downloaded file asks for confirmation.'''),
        ('Audio books', 'LibriVox, Gutenberg and GETEM are supported. GETEM needs your own membership. When a book is in your library, its chapter and position are saved.'),
        ('Continue listening and history', 'Continue listening lists unfinished episodes and books with their positions; Enter resumes one. Listening history shows the last 200 different items. Clearing the history does not delete files.'),
        ('Jukebox and bookmarks', '''Add audio files or folders on the Jukebox tab. Add a file again if you move or rename it.
While an episode, book or file plays, press F12 in the library to add a bookmark. You can attach a text or voice note to it.'''),
        ('Sleep timer', '''Open it from the Playback menu and choose 15, 30 or 60 minutes or any time from 1 to 480 minutes. For podcasts and books you can also choose the end of the episode or chapter. Playback stops when the time is up; recordings and downloads continue.
If you choose to shut down the computer, you are warned 60 seconds before and can cancel. The computer is not shut down while a recording or download is active. The timer lasts for this session only, and closing its window does not cancel it.'''),
        ('Settings', '''Settings opens on the Categories list: General, Playback and sound, Accessibility, Recording and Library. Choose a category with the arrow keys and press Tab to reach its settings. Ctrl+Tab goes to the next category from anywhere.
When you change a setting, the Apply button appears. Apply saves without closing the window and returns you to the categories; the button disappears when nothing is left to save. OK saves and closes. Cancel reverts changes made since the last Apply, including audio effects you were trying out.
- General: resuming the last media at startup, showing favourite stations in the main window and checking for updates.
- Accessibility: which messages you hear. Press Space in the list to turn a kind on or off: playback, volume, recording, downloads, search results, moving in lists, the sleep timer and extra explanations. Errors, warnings and answers to your commands are always spoken. Messages you do not hear stay in Notification history. The voice for track changes and the braille option are here too; braille needs NVDA or JAWS and a braille display.
- Library: turning off the Podcasts, Audio Books or Jukebox tab if you do not use it.
Music recognition and some recording conversions need FFmpeg. It is not included; select your own ffmpeg.exe in Settings.'''),
        ('Notification area', 'File, Hide to notification area hides the main window without closing it. Playback, recordings, downloads and the shortcuts that work everywhere continue. To bring it back press Windows+B, go to freeAudio Desktop and press Enter, or start the application again: the open window comes forward.'),
        ('Sending feedback', '''Choose Send feedback in the Help menu. Enter the type, subject and message in one window. The technical details that will be added are shown exactly as sent; clear the check box to leave them out. What you listen to and your file paths are never added.
Your message is not sent from this window. Continue on GitHub asks you to confirm, then opens a GitHub page in your browser, already filled in. Sign in to GitHub and submit the form there. A GitHub account is needed and messages are public.
If you close the window without sending, your text is kept for the next time.'''),
        ('Updates', '''If checking at startup is on, a new version is announced once and an update button appears in the main window. The update window shows what is new before you download. Nothing is downloaded until you choose it. What is new is shown once more on the first start after the update. An installed copy downloads and installs the update and starts again; your settings are kept.
A portable copy downloads the new ZIP file. Close the application, extract the ZIP and keep your existing data folder.
The packages are not digitally signed. The download is checked against the published file, but that is not a publisher signature; Windows may show the publisher as unknown.'''),
        ('Backup', 'File, Profile backup and restore writes settings, favourites, subscriptions, libraries, positions and bookmarks to a ZIP file. Recordings, downloaded files and account passwords are not included. A restore is applied the next time the application starts, after your current profile has been backed up.'),
        ('Your data and uninstalling', '''An installed copy keeps settings and libraries in AppData\\Roaming\\freeAudioDesktop. A portable copy keeps them in the data folder next to the EXE; delete the folder to remove it.
Uninstalling from Windows Settings removes the program files, shortcuts, settings, libraries, automatic backups and logs together. If it was installed for all users, this applies to every Windows account on the computer. No further steps are needed. If you will want your settings later, create a profile backup first and save it in another folder.
Your own recordings and downloaded podcasts are your files; uninstalling does not touch them.'''),
        ('Troubleshooting', '''- No sound: check the output device and volume in the Playback menu.
- A shortcut does not work: check the list of unavailable shortcuts in Tools, Commands and shortcuts.
- You missed a message: Tools, Notification history shows the latest ones.
- You hear too many or too few messages: choose them on the Accessibility page of Settings.
- A station does not open: it may be off the air; try another one.
- If the problem continues, send feedback from the Help menu.'''),
    ],
}

NEWS = {
    'tr': '''Ana pencere ve menüler
- Bütün işlevler menü çubuğunda toplandı. Ana pencerede Tab ile yalnız o anda işe yarayan birkaç denetime uğrarsınız.
- Favori istasyonlarınız uygulama açılır açılmaz ana pencerede listelenir; okla seçip Enter ile çalın. Ayarlar’ın Genel bölümünden kapatılabilir.
- Uygulamanın kendi simgesi var. Bildirim alanına gizlenebilir; yeniden başlatınca açık pencere öne gelir.
- Pencere işlevlerine Ctrl+Shift kısayolları geldi; Komutlar ve kısayollar penceresinden değiştirilir.

Ayarlar ve erişilebilirlik
- Hangi iletileri duyacağınızı seçebilirsiniz: oynatma, ses düzeyi, kayıt, indirme, arama, listeler, uyku zamanlayıcısı ve ek açıklamalar. Hatalar her zaman okunur.
- Uygulama daha az konuşur: durdurunca tek ileti verir, kaydın sürdüğünü yalnız gerçekten kayıt varken söyler.
- Ayarlar, kategori listesiyle açılır. Bir şey değişince Uygula düğmesi çıkar; pencereyi kapatmadan kaydeder ve kategorilere döner.
- NVDA eklentisinden kalan seçenekler kaldırıldı. Adı okunmayan alanlara ad verildi, çakışan Alt kısayolları ayrıldı.

Dinleme ve indirme
- Dinlemeye devam et, yarım kalan podcast ve kitapları konumlarıyla listeler.
- İndirmeler podcast adına ve dinlenme durumuna göre süzülür; disk kullanımı gösterilir.
- Uyku zamanlayıcısı süreyle veya bölüm sonunda durdurur; isterseniz bilgisayarı da kapatır.

Yardım ve güncelleme
- Yenilikler güncellemeden önce ve güncelledikten sonraki ilk açılışta kendi dilinizde gösterilir.
- Yardım baştan yazıldı; güncel kısayol listesi ve geri bildirim penceresi eklendi. Geri bildirim GitHub sayfasında gönderilir ve bu önceden söylenir.

Düzeltmeler
- İndirmeler, geçmiş veya uyku zamanlayıcısı açıkken çıkınca oluşabilen çökme giderildi.
- Windows sesleri ayarlarda listelenmiyordu; düzeltildi.
- Ayarlar açıkken kısayolla değiştirilen ses düzeyi artık geri alınmaz.
- Bozulan liste dosyaları onarılmadan önce saklanır; kilitli dosyalar listeden kaybolmaz.
- Kaldırma; ayarları, kitaplıkları ve günlükleri de siler. Kayıtlarınıza dokunmaz.''',
    'en': '''Main window and menus
- Every command is in a menu bar. In the main window Tab visits only the few controls that can act now.
- Your favourite stations are listed in the main window as soon as the application opens; choose one and press Enter. This can be turned off under General in Settings.
- The application has its own icon. It can hide in the notification area; starting it again brings the open window forward.
- Window commands have Ctrl+Shift shortcuts, which can be changed in Commands and shortcuts.

Settings and accessibility
- Choose which messages you hear: playback, volume, recording, downloads, searches, lists, the sleep timer and extra explanations. Errors are always spoken.
- The application says less: stopping gives one message, and it mentions a recording only when one is running.
- Settings opens on a list of categories. Apply appears when something changes; it saves without closing and returns to the categories.
- Options left over from the NVDA add-on are gone. Fields without a spoken name now have one, and clashing Alt shortcuts are separate.

Listening and downloads
- Continue listening lists unfinished podcasts and books with their positions.
- Downloads can be filtered by podcast and listened status, and show the disk space used.
- The sleep timer stops after a time or at the end of an episode, and can shut down the computer.

Help and updates
- What is new is shown in your language before an update and on the first start after it.
- Help is rewritten, with a current shortcut list and a feedback window. Feedback is submitted on a GitHub page, and you are told so first.

Fixes
- Fixed a crash that could occur when exiting with downloads, history or the sleep timer open.
- Windows voices were not listed in Settings; fixed.
- A volume changed with a shortcut while Settings is open is no longer reverted.
- Damaged list files are kept before they are repaired, and locked files no longer vanish from lists.
- Uninstalling also removes settings, libraries and logs. It does not touch your recordings.''',
}


def news_text(language):
    return NEWS['tr' if language == 'tr' else 'en']


def shortcut_list(language, shortcuts, shortcut_text):
    """The assignments in effect now, unlike the defaults printed in the guide."""
    language = 'tr' if language == 'tr' else 'en'
    titles = {'tr': ('Ana pencere', 'Her yerde', 'Kütüphane penceresi'),
              'en': ('Main window', 'Everywhere', 'Library window')}[language]

    def assigned(names):
        return [(shortcut_text(name), shortcuts.commands[name][0]) for name in names if shortcut_text(name)]
    groups = (MAIN_KEYS[language] + assigned(shortcuts.command_names(local=True)),
              assigned(shortcuts.command_names() + shortcuts.command_names(library=True)),
              LIBRARY_KEYS[language])
    return '\n\n'.join(title + '\n' + '\n'.join(key + ': ' + text for key, text in rows)
                       for title, rows in zip(titles, groups) if rows)


def _body_html(body, language):
    turkish = language == 'tr'
    tags = {'list': ('<ul>', '</ul>'),
            'table': ('<table><thead><tr><th scope="col">' + ('Tuş' if turkish else 'Key') +
                      '</th><th scope="col">' + ('İşlev' if turkish else 'Action') +
                      '</th></tr></thead><tbody>', '</tbody></table>')}
    output, kind = [], None
    for line in body.splitlines() + [None]:
        new = (None if line is None else 'list' if line.startswith('- ')
               else 'table' if ' | ' in line else 'text')
        if new != kind:
            if kind in tags:
                output.append(tags[kind][1])
            if new in tags:
                output.append(tags[new][0])
        kind = new
        if new == 'list':
            output.append('<li>' + html.escape(line[2:]) + '</li>')
        elif new == 'table':
            key, text = line.split(' | ', 1)
            output.append('<tr><th scope="row"><kbd>' + html.escape(key) + '</kbd></th><td>' +
                          html.escape(text) + '</td></tr>')
        elif new == 'text' and line:
            output.append('<p>' + html.escape(line) + '</p>')
    return ''.join(output)


def guide_html(language, version):
    turkish = language == 'tr'
    sections = GUIDES[language] + [
        (('Yenilikler: ' if turkish else 'What’s new: ') + version, news_text(language)),
        ('Hakkında' if turkish else 'About', credits_text(language, version))]
    title = 'freeAudio Desktop ' + version + (' yardımı' if turkish else ' help')
    navigation = ('<nav aria-labelledby="contents"><h2 id="contents">' + ('İçindekiler' if turkish else 'Contents') +
                  '</h2><ul>' + ''.join('<li><a href="#s%d">%s</a></li>' % (index, html.escape(name))
                                        for index, (name, text) in enumerate(sections)) + '</ul></nav>')
    body = ''.join('<section><h2 id="s%d" tabindex="-1">%s</h2>%s</section>' %
                   (index, html.escape(name), _body_html(text, language))
                   for index, (name, text) in enumerate(sections))
    return ('<!doctype html>\n<html lang="' + language + '"><head><meta charset="utf-8"><title>' + title + '</title>'
            '<meta name="viewport" content="width=device-width,initial-scale=1"><style>'
            ':root{color-scheme:light dark}body{font:1.1rem/1.6 system-ui,sans-serif;max-width:75ch;margin:2rem auto;padding:1rem}'
            'table{border-collapse:collapse;width:100%}th,td{border:1px solid;padding:.4rem .6rem;text-align:left;vertical-align:top}'
            'tbody th{font-weight:normal;width:38%}kbd{font:inherit;font-weight:600}section{margin-block:2rem}'
            ':focus-visible{outline:3px solid;outline-offset:2px}</style></head>'
            '<body><main><h1>' + title + '</h1>' + navigation + body + '</main></body></html>\n')
