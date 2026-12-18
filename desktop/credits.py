"""Publisher, licence and the permanent acknowledgement of the original work."""
ORIGINAL_URL = 'https://github.com/Surveyor123/freeAudio'
PROJECT_URL = 'https://github.com/selcukucar/freeAudio-desktop'


def credits_text(language, version=''):
    name = ('freeAudio Desktop ' + version).strip()
    if language == 'tr':
        return (name + '\n'
                'Radyo, podcast, sesli kitap ve yerel müzik için erişilebilir Windows uygulaması.\n\n'
                'Geliştiren ve yayımlayan: Selçuk Uçar\n'
                'Proje sayfası: ' + PROJECT_URL + '\n\n'
                'Emek ve teşekkür\n'
                'freeAudio Desktop, Çağrı Doğan tarafından geliştirilen freeAudio NVDA eklentisi '
                'temel alınarak Selçuk Uçar tarafından bağımsız bir Windows masaüstü uygulamasına '
                'dönüştürülmüş ve geliştirilmiştir. Özgün eklenti ve temelini oluşturan çalışmalar '
                'için Çağrı Doğan’a teşekkür ederiz. Diğer katkıda bulunanların ve kullanılan '
                'bileşenlerin emekleri ile mevcut telif bildirimleri korunmaktadır.\n'
                'Özgün eklenti: ' + ORIGINAL_URL + '\n\n'
                'Lisans\n'
                'Uygulama kaynak kodu GNU GPL v2 lisansı altında paylaşılmaktadır. '
                'Üçüncü taraf ses bileşenleri kendi lisanslarına tabidir; program klasöründeki '
                'LICENSE ve THIRD-PARTY.md dosyalarına bakınız.')
    return (name + '\n'
            'An accessible Windows application for radio, podcasts, audio books and local music.\n\n'
            'Developed and published by: Selçuk Uçar\n'
            'Project page: ' + PROJECT_URL + '\n\n'
            'Credits and thanks\n'
            'freeAudio Desktop was developed by Selçuk Uçar as an independent Windows application, '
            'based on the freeAudio NVDA add-on by Çağrı Doğan. We thank Çağrı Doğan for the '
            'original add-on and the foundation it provides. The work and copyright notices of other '
            'contributors and bundled components are preserved.\n'
            'Original add-on: ' + ORIGINAL_URL + '\n\n'
            'License\n'
            'The application source is released under the GNU GPL v2. Third-party audio components '
            'have their own licenses; see LICENSE and THIRD-PARTY.md in the program folder.')
