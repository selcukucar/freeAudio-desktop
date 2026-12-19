"""Explicit adapters for services previously supplied by NVDA.

The upstream modules stay separate from this host, making upstream merges possible.
No NVDA installation or NVDA Python process is used.
"""
import gettext
import inspect
import logging
import sys
import time
import types
import threading
from pathlib import Path
from .version import VERSION
import wx
import wx.lib.scrolledpanel


def module(name, **values):
    result = types.ModuleType(name)
    result.__dict__.update(values)
    sys.modules[name] = result
    return result


class AlertAccessible(wx.Accessible):
    def GetName(self, childId):
        return wx.ACC_OK, self.GetWindow().GetLabelText()

    def GetRole(self, childId):
        return wx.ACC_OK, wx.ROLE_SYSTEM_ALERT


class CheckListAccessible(wx.Accessible):
    """Expose checklist items as individually named, checkable objects."""
    def GetChildCount(self):
        return wx.ACC_OK, self.GetWindow().GetCount()

    def GetName(self, childId):
        window = self.GetWindow()
        if childId == 0:
            return wx.ACC_OK, window.GetName()
        if 1 <= childId <= window.GetCount():
            return wx.ACC_OK, window.GetString(childId - 1)
        return wx.ACC_NOT_IMPLEMENTED, ''

    def GetRole(self, childId):
        return wx.ACC_OK, wx.ROLE_SYSTEM_LIST if childId == 0 else wx.ROLE_SYSTEM_CHECKBUTTON

    def GetState(self, childId):
        window = self.GetWindow()
        state = wx.ACC_STATE_SYSTEM_FOCUSABLE
        if not window.IsEnabled():
            state |= wx.ACC_STATE_SYSTEM_UNAVAILABLE
        if childId == 0:
            if window.HasFocus():
                state |= wx.ACC_STATE_SYSTEM_FOCUSED
        elif 1 <= childId <= window.GetCount():
            state |= wx.ACC_STATE_SYSTEM_SELECTABLE
            if window.IsChecked(childId - 1):
                state |= wx.ACC_STATE_SYSTEM_CHECKED
            if window.GetSelection() == childId - 1:
                state |= wx.ACC_STATE_SYSTEM_SELECTED
                if window.HasFocus():
                    state |= wx.ACC_STATE_SYSTEM_FOCUSED
        else:
            return wx.ACC_NOT_IMPLEMENTED, 0
        return wx.ACC_OK, state

    def DoDefaultAction(self, childId):
        window = self.GetWindow()
        if not window.IsEnabled() or not 1 <= childId <= window.GetCount():
            return wx.ACC_NOT_SUPPORTED
        window.Check(childId - 1, not window.IsChecked(childId - 1))
        event = wx.CommandEvent(wx.EVT_CHECKLISTBOX.typeId, window.GetId())
        event.SetInt(childId - 1)
        event.SetEventObject(window)
        window.ProcessWindowEvent(event)
        return wx.ACC_OK


class AccessibleCheckListBox(wx.CheckListBox):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.SetAccessible(CheckListAccessible(self))
        self.Bind(wx.EVT_CHECKLISTBOX, self.changed)

    def changed(self, event):
        wx.Accessible.NotifyEvent(wx.ACC_EVENT_OBJECT_STATECHANGE, self,
                                  wx.OBJID_CLIENT, event.GetInt() + 1)
        event.Skip()


class Notifications:
    def __init__(self, parent):
        self.control = wx.StaticText(parent, label='')
        self.control.SetName('Notifications')
        self.control.SetAccessible(AlertAccessible(self.control))
        self.history = []
        self.times = []
        self.outputs = []
        self.announcements = self.settings = None
        for name, class_name in [('nvda', 'NVDA'), ('jaws', 'Jaws')]:
            try:
                from importlib import import_module
                output = getattr(import_module('accessible_output2.outputs.' + name), class_name)()
                self.outputs.append(output)
            except Exception:
                logging.debug('Screen reader bridge unavailable: %s', name, exc_info=True)

    def active_output(self):
        for output in self.outputs:
            try:
                if output.is_active():
                    return output
            except Exception:
                logging.debug('Screen reader detection failed', exc_info=True)
        return None

    def log_text(self):
        """Newest first, so the latest message is read as the window opens."""
        return '\n'.join(when + '  ' + text for when, text in reversed(list(zip(self.times, self.history))))

    def braille(self, text):
        if not wx.IsMainThread():
            wx.CallAfter(self.braille, text)
            return
        output = self.active_output()
        if output is not None:
            try:
                output.braille(str(text))
            except Exception:
                logging.debug('Braille notification failed', exc_info=True)

    def message(self, text, *args, hint='', group=None, **kwargs):
        """Show and keep every message; speak the ones the user wants to hear.

        hint is an explanation the message makes sense without. group names the
        kind of a message whose text alone does not tell it, such as a station.
        """
        if not wx.IsMainThread():
            wx.CallAfter(self.message, text, hint=hint, group=group)
            return
        if not self.control:
            return
        spoken = str(text)
        text = spoken + ' ' + hint if hint else spoken
        choice = self.announcements
        if choice is not None:
            if not choice.allows(spoken, group):
                spoken = ''
            elif hint and choice.allows(hint, 'hints'):
                spoken = text
        else:
            spoken = text
        self.history.append(text)
        self.history = self.history[-100:]
        self.times = (self.times + [time.strftime('%H:%M')])[-100:]
        self.control.SetLabelText(text)
        if getattr(self, 'on_layout', None) is not None:
            try:
                self.on_layout()
            except Exception:
                logging.exception('Could not lay out notification')
        logging.info('Notification: %s', text)
        if not spoken:
            return
        if self.settings is not None and self.settings['freeAudio'].get('braille_messages', False):
            self.braille(spoken)
        output = self.active_output()
        delivered = False
        if output is not None:
            try:
                output.speak(spoken, interrupt=False)
                delivered = True
            except Exception:
                logging.debug('Speech notification failed', exc_info=True)
        if not delivered:
            wx.Accessible.NotifyEvent(wx.ACC_EVENT_SYSTEM_ALERT, self.control,
                                      wx.OBJID_CLIENT, 0)


class BoxSizerHelper:
    def __init__(self, parent, orientation=wx.VERTICAL, sizer=None):
        self.parent = parent
        self.sizer = sizer if sizer is not None else wx.BoxSizer(orientation)

    def addItem(self, item, flag=wx.EXPAND, **kwargs):
        self.sizer.Add(item, flag=flag | wx.ALL, border=5, **kwargs)
        return item

    def addLabeledControl(self, label, controlClass, **kwargs):
        self.addItem(wx.StaticText(self.parent, label=label))
        control = controlClass(self.parent, **kwargs)
        control.SetName(label.replace('&', '').rstrip(':'))
        self.addItem(control)
        return control


class ButtonHelper:
    def __init__(self, orientation=wx.HORIZONTAL):
        self.sizer = wx.BoxSizer(orientation)

    def addButton(self, parent, **kwargs):
        button = wx.Button(parent, **kwargs)
        self.sizer.Add(button, flag=wx.ALL, border=5)
        return button


class SettingsPanel(wx.Panel):
    def __init__(self, parent):
        super().__init__(parent)
        sizer = wx.BoxSizer(wx.VERTICAL)
        self.makeSettings(sizer)
        self.SetSizer(sizer)

    def postInit(self):
        pass


class SettingsDialog(wx.Dialog):
    """Categories, OK and Cancel. Apply exists only while something is unsaved:
    it saves, disappears and returns to the categories, so several settings can
    be tried in turn before OK closes the window."""
    categoryClasses = []

    def __init__(self, parent, panelClass, settings, translate):
        super().__init__(parent, title=translate('Settings'), size=(840, 680),
                         style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER)
        self.settings, self._ = settings, translate
        self.plugin = getattr(parent, 'plugin', None)
        self.notifications = getattr(parent, 'notifications', None)
        self.panel = panelClass(self)
        if not settings['desktop'].get('update_repository'):
            self.panel._auto_check_updates.Hide()
        outer = wx.BoxSizer(wx.VERTICAL)
        outer.Add(self.panel, 1, wx.EXPAND | wx.ALL, 8)
        row = wx.BoxSizer(wx.HORIZONTAL)
        row.AddStretchSpacer()
        self.ok = wx.Button(self, wx.ID_OK)
        self.cancel = wx.Button(self, wx.ID_CANCEL)
        self.apply = wx.Button(self, wx.ID_APPLY, translate('&Apply'))
        for button in (self.ok, self.cancel, self.apply):
            row.Add(button, 0, wx.LEFT, 8)
        self.apply.Hide()
        self.ok.SetDefault()
        outer.Add(row, 0, wx.EXPAND | wx.ALL, 8)
        self.SetSizer(outer)
        self.panel.postInit()
        from .accessibility import unique_mnemonics
        unique_mnemonics(self)
        self.remember()
        self.panel._loaded = self.loaded
        for kind in (wx.EVT_CHECKBOX, wx.EVT_CHOICE, wx.EVT_SPINCTRL, wx.EVT_TEXT, wx.EVT_CHECKLISTBOX):
            self.Bind(kind, self.changed)
        self.Bind(wx.EVT_CHAR_HOOK, self.on_key)
        self.ok.Bind(wx.EVT_BUTTON, lambda event: self.save() and self.EndModal(wx.ID_OK))
        self.apply.Bind(wx.EVT_BUTTON, self.on_apply)
        self.cancel.Bind(wx.EVT_BUTTON, self.on_cancel)
        self.panel._categories.SetFocus()

    def controls(self):
        pending = [self.panel]
        while pending:
            for child in pending.pop().GetChildren():
                if isinstance(child, (wx.CheckBox, wx.Choice, wx.SpinCtrl, wx.TextCtrl, wx.CheckListBox)):
                    yield child
                else:
                    pending.append(child)

    @staticmethod
    def value(control):
        if isinstance(control, wx.CheckListBox):
            return tuple(control.GetCheckedItems())
        if isinstance(control, wx.Choice):
            return control.GetSelection(), control.GetStringSelection()
        return control.GetValue()

    def remember(self):
        """What is saved now; Cancel and Apply are measured against it."""
        values = self.settings['freeAudio']
        self.saved = {control: self.value(control) for control in self.controls()}
        self.live = {key: values[key] for key in values if key == 'audio_fx' or key.startswith('eq_gain_')}
        self.modules = values.get('enabled_modules')

    def loaded(self, control):
        self.saved[control] = self.value(control)
        self.show_apply()

    def is_changed(self):
        return (not getattr(self.panel, '_settings_were_reset', False)
                and any(self.value(control) != value for control, value in self.saved.items()))

    def show_apply(self):
        wanted = self.is_changed()
        if self.apply.IsShown() != wanted:
            if not wanted and self.apply.HasFocus():
                self.panel._categories.SetFocus()
            self.apply.Show(wanted)
            self.Layout()

    def changed(self, event):
        event.Skip()
        self.show_apply()

    def on_key(self, event):
        step = 0
        if event.ControlDown() and not event.AltDown():
            if event.GetKeyCode() == wx.WXK_TAB:
                step = -1 if event.ShiftDown() else 1
            elif event.GetKeyCode() in (wx.WXK_PAGEUP, wx.WXK_PAGEDOWN):
                step = -1 if event.GetKeyCode() == wx.WXK_PAGEUP else 1
        if not step:
            event.Skip()
            return
        categories = self.panel._categories
        self.panel.show_category(categories.GetSelection() + step)
        categories.SetFocus()

    def on_apply(self, event):
        if not self.save():
            return
        self.remember()
        self.panel._categories.SetFocus()
        self.show_apply()
        if self.notifications is not None:
            self.notifications.message(self._('Settings applied.'))

    def save(self):
        try:
            self.panel.onSave()
            self.settings.save()
            library = getattr(self.plugin, '_dialog', None)
            if library and self.settings['freeAudio'].get('enabled_modules') != self.modules:
                # Tabs are created with the library window; build it again.
                library._force_destroy()
                self.plugin._dialog = None
        except Exception as error:
            logging.exception('Settings save failed')
            wx.MessageBox(str(error), self._('Error'), wx.OK | wx.ICON_ERROR, self)
            return False
        return True

    def on_cancel(self, event):
        # Effects are previewed while the window is open; Cancel undoes them.
        values = self.settings['freeAudio']
        if not getattr(self.panel, '_settings_were_reset', False):
            changed = {key: value for key, value in self.live.items() if values.get(key) != value}
            values.update(changed)
            try:
                for key, value in changed.items():
                    if key == 'audio_fx':
                        self.plugin._player.set_fx(value)
                    else:
                        self.plugin._player.set_eq_gain(key.removeprefix('eq_gain_'), value)
            except Exception:
                logging.exception('Could not restore audio effects')
        self.EndModal(wx.ID_CANCEL)


class PluginBase:
    def __init__(self):
        pass

    def terminate(self):
        pass


_repeat = 0
_last_command = None
_last_time = 0


def invoke(command, gesture):
    global _repeat, _last_command, _last_time
    now = time.monotonic()
    _repeat = _repeat + 1 if _last_command == command and now - _last_time < .5 else 0
    _last_command, _last_time = command, now
    try:
        command(gesture)
    except Exception as error:
        logging.exception('Command failed')
        sys.modules['ui'].message(str(error))


def install(root, settings, frame, language):
    from .standard_translation import configure_standard_translation
    configure_standard_translation(root,language)
    translation = gettext.translation('nvda', str(Path(root) / 'locale'),
                                      languages=[language], fallback=True)
    def initTranslation():
        caller = inspect.currentframe().f_back.f_globals
        caller['_'] = translation.gettext
        caller['ngettext'] = translation.ngettext
    module('addonHandler', initTranslation=initTranslation,
           getCodeAddon=lambda: types.SimpleNamespace(path=str(root), manifest={'version': VERSION}))
    module('globalVars', appArgs=types.SimpleNamespace(configPath=str(settings.directory)))
    module('languageHandler', getLanguage=lambda: language)
    module('config', conf=settings)
    notifications = Notifications(frame)
    from .announcements import Announcements
    notifications.settings = settings
    notifications.announcements = Announcements(translation, settings)
    module('ui', message=notifications.message,
           browseableMessage=lambda text, title='', **kwargs: wx.MessageBox(str(text), title, parent=frame))
    module('braille', handler=types.SimpleNamespace(message=notifications.braille))
    speech_state = types.SimpleNamespace(speechMode=0)
    speech = module('speech', speakMessage=notifications.message,
                    getState=lambda: speech_state, setSpeechMode=lambda mode: setattr(speech_state, 'speechMode', mode),
                    SpeechMode=types.SimpleNamespace(talk=0))
    class CallbackCommand:
        def __init__(self, callback):
            self.callback = callback
    def speak(sequence):
        # Text bookmark playback must wait for speech completion. The NVDA
        # controller interface doesn't expose the in-process NVDA callback queue;
        # use synchronous SAPI speech on a worker instead of signalling too early.
        def worker():
            import comtypes
            comtypes.CoInitialize()
            try:
                from comtypes.client import CreateObject
                voice = CreateObject('SAPI.SpVoice', dynamic=True)
                selected = settings['freeAudio'].get('sapi5_voice_name', '')
                if selected:
                    voices = voice.GetVoices()
                    for index in range(voices.Count):
                        candidate = voices.Item(index)
                        if candidate.GetDescription() == selected:
                            voice.Voice = candidate
                            break
                for item in sequence:
                    if not isinstance(item, CallbackCommand):
                        voice.Speak(str(item), 0)
            except Exception:
                logging.exception('Blocking bookmark speech failed')
                for item in sequence:
                    if not isinstance(item, CallbackCommand):
                        notifications.message(item)
            finally:
                comtypes.CoUninitialize()
                for item in sequence:
                    if isinstance(item, CallbackCommand):
                        item.callback()
        threading.Thread(target=worker, daemon=True, name='bookmark-speech').start()
    speech.speak = speak
    speech.commands = module('speech.commands', CallbackCommand=CallbackCommand)
    module('globalPluginHandler', GlobalPlugin=PluginBase, runningPlugins=[])
    module('inputCore')  # Imported by the upstream dynamic command catalogue, no services used.
    def script(**metadata):
        def decorate(function):
            function.__dict__.update(metadata)
            if metadata.get('description'):
                function.__doc__ = metadata['description']
            return function
        return decorate
    module('scriptHandler', script=script, getLastScriptRepeatCount=lambda: _repeat)
    helper = module('gui.guiHelper', BoxSizerHelper=BoxSizerHelper, ButtonHelper=ButtonHelper,
                    BORDER_FOR_DIALOGS=10)
    controls = module('gui.nvdaControls', CustomCheckListBox=AccessibleCheckListBox)
    dialogs = module('gui.settingsDialogs', SettingsPanel=SettingsPanel)
    module('gui', mainFrame=frame, guiHelper=helper, nvdaControls=controls,
           settingsDialogs=dialogs, NVDASettingsDialog=SettingsDialog,
           messageBox=wx.MessageBox)
    return translation.gettext, notifications
