"""Windows file properties of freeAudioDesktop.exe."""
from PyInstaller.utils.win32.versioninfo import (
    FixedFileInfo, StringFileInfo, StringStruct, StringTable, VarFileInfo, VarStruct, VSVersionInfo)
from desktop.version import VERSION


def version_info():
    numbers = tuple(([int(part) for part in VERSION.split('.')] + [0, 0, 0, 0])[:4])
    values = {'CompanyName': 'Selçuk Uçar', 'FileDescription': 'freeAudio Desktop', 'FileVersion': VERSION,
              'InternalName': 'freeAudioDesktop', 'LegalCopyright': '© 2026 Selçuk Uçar; © Çağrı Doğan. GNU GPL v2',
              'OriginalFilename': 'freeAudioDesktop.exe', 'ProductName': 'freeAudio Desktop', 'ProductVersion': VERSION}
    return VSVersionInfo(ffi=FixedFileInfo(filevers=numbers, prodvers=numbers), kids=[
        StringFileInfo([StringTable('041F04B0', [StringStruct(*item) for item in values.items()])]),
        VarFileInfo([VarStruct('Translation', [0x041F, 1200])])])
