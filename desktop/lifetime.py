"""Process start, restart and end."""
import ctypes
import logging
import os
from pathlib import Path
import subprocess
import sys
import time
import wx


def install_safe_callbacks():
    """Background work may finish after the windows are gone; that is no error."""
    original = wx.CallAfter

    def CallAfter(function, *args, **kwargs):
        if wx.GetApp() is None:
            return
        try:
            original(function, *args, **kwargs)
        except (AssertionError, RuntimeError):
            if wx.GetApp() is not None:
                raise
    wx.CallAfter = CallAfter


def hold_running_mutex():
    """The uninstaller checks this name before it removes files."""
    create = ctypes.windll.kernel32.CreateMutexW
    create.restype = ctypes.c_void_p
    return create(None, False, 'freeAudioDesktopRunning')


def request_activation(directory, timeout=4):
    """Ask the running copy to show its window; False if it does not answer."""
    request = Path(directory) / 'activate.request'
    try:
        ctypes.windll.user32.AllowSetForegroundWindow(-1)
        request.write_text('', encoding='ascii')
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if not request.exists():
                return True
            time.sleep(.1)
        request.unlink(missing_ok=True)
    except OSError:
        logging.exception('Could not contact the running application')
    return False


def restart(args):
    command = [sys.executable] if getattr(sys, 'frozen', False) else [sys.executable, str(Path(sys.argv[0]).resolve())]
    if args.portable:
        command.append('--portable')
    if args.data_dir:
        command += ['--data-dir', str(args.data_dir.resolve())]
    # A one-folder PyInstaller process must not inherit this process's state.
    subprocess.Popen(command, close_fds=True, env=dict(os.environ, PYINSTALLER_RESET_ENVIRONMENT='1'))


def finish(code):
    """Leave without interpreter teardown.

    Everything is saved and the audio host is stopped by now. Network and audio
    helper threads may still be inside native code, which must not be unloaded
    under them.
    """
    logging.shutdown()
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.flush()
        except (AttributeError, OSError, ValueError):
            pass
    os._exit(int(code or 0))
