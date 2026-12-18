from pathlib import Path
import sys
from PyInstaller.utils.hooks import collect_all

root = Path(SPECPATH)
sys.path.insert(0, str(root))
from version_info import version_info
ao_data, ao_binary, ao_hidden = collect_all('accessible_output2')
ll_data, ll_binary, ll_hidden = collect_all('libloader')
a = Analysis(
    [str(root / 'main.py')], pathex=[str(root / 'vendor')],
    binaries=ao_binary + ll_binary,
    datas=ao_data + ll_data + [(str(root / 'locale'), 'locale'),
                             (str(root / 'docs/desktop.html'), 'docs'),
                             (str(root / 'docs/tr/desktop.html'), 'docs/tr'),
                             (str(root / 'assets/freeAudio.ico'), 'assets'),
                             (str(root / 'LICENSE'), '.'),
                             (str(root / 'release-channel.json'), '.'),
                             (str(root / 'THIRD-PARTY.md'), '.')],
    hiddenimports=ao_hidden + ll_hidden + ['comtypes.client', 'comtypes.stream'],
    hookspath=[], runtime_hooks=[], excludes=[], noarchive=False,
)
# Keep the audio worker's embedded Python distribution isolated. Adding it
# after Analysis prevents binary reclassification from mixing its OpenSSL DLLs
# into the GUI interpreter's DLL directory.
a.datas += Tree(str(root / 'vendor'), prefix='vendor',
                excludes=['__pycache__', '*.pyc', 'ffmpeg.exe'], typecode='DATA')
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name='freeAudioDesktop',
          debug=False, bootloader_ignore_signals=False, strip=False, upx=False,
          console=False, icon=str(root / 'assets/freeAudio.ico'), version=version_info(), disable_windowed_traceback=False,
          manifest=str(root / 'app.manifest'))
coll = COLLECT(exe, a.binaries, a.datas, strip=False, upx=False, name='freeAudioDesktop')
