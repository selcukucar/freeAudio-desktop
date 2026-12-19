"""Give native controls the accessible name that the source code declares.

wx.Window.SetName() is an internal identifier on Windows: screen readers never
see it. A native list or edit field is only named when a static text happens to
be created immediately before it. Direct Annotation (IAccPropServices) publishes
the name to both MSAA and UI Automation without replacing the native object.
"""
import ctypes
import logging
import wx
from comtypes import COMMETHOD, GUID, HRESULT, IUnknown, CoCreateInstance, CLSCTX_INPROC_SERVER

OBJID_CLIENT = 0xFFFFFFFC
UDM_GETBUDDY = 0x046A
PROPID_ACC_NAME = GUID('{608D3DF8-8128-4AA7-A428-F55E49267291}')
CLSID_AccPropServices = GUID('{B5F8350B-0548-48B1-A6EE-88BD00B4A5E7}')


class IAccPropServices(IUnknown):
    _iid_ = GUID('{6E26E776-04F0-495D-80E4-3330352E3169}')
    _methods_ = [
        COMMETHOD([], HRESULT, 'SetPropValue'),
        COMMETHOD([], HRESULT, 'SetPropServer'),
        COMMETHOD([], HRESULT, 'ClearProps'),
        COMMETHOD([], HRESULT, 'SetHwndProp'),
        COMMETHOD([], HRESULT, 'SetHwndPropStr',
                  (['in'], ctypes.c_void_p, 'hwnd'), (['in'], ctypes.c_ulong, 'idObject'),
                  (['in'], ctypes.c_ulong, 'idChild'), (['in'], GUID, 'idProp'),
                  (['in'], ctypes.c_wchar_p, 'str')),
    ]


_services = None
_original_set_name = None


def spoken_name(label):
    """Drop the mnemonic marker and the trailing colon from a visible label."""
    return label.replace('&&', '\0').replace('&', '').replace('\0', '&').strip().rstrip(':').strip()


def native_handles(window):
    """A wx spin control is an up-down button plus the edit that takes focus."""
    handle = window.GetHandle()
    if isinstance(window, wx.SpinCtrl):
        send = ctypes.windll.user32.SendMessageW
        send.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_void_p, ctypes.c_void_p]
        send.restype = ctypes.c_void_p
        buddy = send(handle, UDM_GETBUDDY, None, None)
        return [item for item in (buddy, handle) if item]
    return [handle] if handle else []


def publish_name(window, name):
    global _services
    name = spoken_name(name)
    if not name or not wx.IsMainThread():
        return False
    try:
        if _services is None:
            _services = CoCreateInstance(CLSID_AccPropServices, IAccPropServices, CLSCTX_INPROC_SERVER)
        for handle in native_handles(window):
            _services.SetHwndPropStr(handle, OBJID_CLIENT, 0, PROPID_ACC_NAME, name)
        return True
    except Exception:
        logging.debug('Could not publish an accessible name', exc_info=True)
        return False


NAMED_CONTROLS = (wx.ListBox, wx.TextCtrl, wx.Choice, wx.ComboBox, wx.SpinCtrl, wx.Gauge, wx.Slider)


def install():
    """Every SetName() call on an input control now reaches screen readers."""
    global _original_set_name
    if _original_set_name is not None:
        return
    _original_set_name = wx.Window.SetName

    def SetName(self, name):
        _original_set_name(self, name)
        if isinstance(self, NAMED_CONTROLS):
            publish_name(self, name)
    wx.Window.SetName = SetName

    show_modal = wx.Dialog.ShowModal

    def ShowModal(self):
        if type(self).__mro__[0].__module__.partition('.')[0] != 'wx':
            unique_mnemonics(self)
        return show_modal(self)
    wx.Dialog.ShowModal = ShowModal


class Pages(wx.Panel):
    """Shows one page at a time and never moves the focus, unlike wx.Simplebook,
    so a list beside it can be browsed with the arrow keys."""
    def __init__(self, parent):
        super().__init__(parent)
        self.pages, self.selection = [], 0
        self.SetSizer(wx.BoxSizer(wx.VERTICAL))

    def AddPage(self, page, title=''):
        self.pages.append(page)
        self.GetSizer().Add(page, 1, wx.EXPAND)
        page.Show(len(self.pages) == 1)

    def GetPage(self, index):
        return self.pages[index]

    def GetPageCount(self):
        return len(self.pages)

    def GetSelection(self):
        return self.selection

    def SetSelection(self, index):
        if index != self.selection:
            self.pages[self.selection].Hide()
            self.selection = index
            self.pages[index].Show()
            self.Layout()


def _letter(label):
    text = label.replace('&&', '  ')
    index = text.find('&')
    return text[index + 1].upper() if 0 <= index < len(text) - 1 else ''


def _with_letter(label, taken):
    """Return *label* with a free mnemonic, preferring the start of a word."""
    plain = label.replace('&&', '\0').replace('&', '')
    starts = [i for i, c in enumerate(plain) if c.isalpha() and (i == 0 or not plain[i - 1].isalnum())]
    others = [i for i, c in enumerate(plain) if c.isalpha() and i not in starts]
    for index in starts + others:
        if plain[index].upper() not in taken:
            return (plain[:index] + '&' + plain[index:]).replace('\0', '&&')
    return plain.replace('\0', '&&')


def unique_mnemonics(window, reserved='', dynamic=()):
    """Make every Alt+letter in a window activate exactly one control.

    *dynamic* maps controls whose text changes later to all of their labels;
    these keep their own letters and other controls avoid them.
    """
    dynamic = dict(dynamic)
    base = set(reserved)
    for labels in dynamic.values():
        base.update(filter(None, map(_letter, labels)))
    kinds = (wx.Button, wx.CheckBox, wx.RadioButton, wx.StaticText)

    def controls(parent):
        for child in parent.GetChildren():
            if isinstance(child, (wx.Notebook, Pages)) or child.IsTopLevel():
                continue
            if isinstance(child, kinds):
                yield child
            else:
                yield from controls(child)

    def assign(parent, taken):
        for control in controls(parent):
            letter = _letter(control.GetLabel())
            if not letter or control in dynamic:
                continue
            if letter in taken:
                control.SetLabel(_with_letter(control.GetLabel(), taken))
                letter = _letter(control.GetLabel())
            if letter:
                taken.add(letter)
        return taken

    common = assign(window, set(base))
    def books(parent):
        for child in parent.GetChildren():
            if isinstance(child, (wx.Notebook, Pages)):
                yield child
            elif not child.IsTopLevel():
                yield from books(child)
    for book in books(window):
        for index in range(book.GetPageCount()):
            assign(book.GetPage(index), set(common))
