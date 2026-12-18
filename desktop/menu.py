"""The application menu bar. Shortcut texts always follow the user's bindings."""
import wx


KEY_NAMES = {'control': 'Ctrl', 'ctrl': 'Ctrl', 'shift': 'Shift', 'alt': 'Alt', 'windows': 'Win', 'win': 'Win',
             'leftarrow': 'Left', 'rightarrow': 'Right', 'uparrow': 'Up', 'downarrow': 'Down',
             'space': 'Space', 'enter': 'Enter'}


def key_text(value, translate=str):
    """'control+shift+leftArrow' -> 'Ctrl+Shift+Left'.

    The text is only shown: the frame's accelerator table handles the keys.
    """
    parts = [part.strip() for part in value.removeprefix('kb:').split('+')] if value else []
    return '+'.join(translate(KEY_NAMES[part.lower()]) if part.lower() in KEY_NAMES else part.upper() for part in parts)


class MainMenu:
    """items: name -> (menu item, label without shortcut, shortcut source)."""
    def __init__(self, frame):
        self.frame, self.items = frame, {}
        _ = frame.translate
        plugin = frame.plugin
        bar = wx.MenuBar()

        def add(menu, name, label, action, local=None, fixed=''):
            item = menu.Append(wx.ID_ANY, _(label))
            frame.Bind(wx.EVT_MENU, lambda event: action(), item)
            self.items[name] = [item, _(label), local, fixed, None]

        media = wx.Menu()
        add(media, 'library', '&Open library', plugin._open_dialog, 'windowLibrary')
        add(media, 'continue', '&Continue listening', frame.show_continue, 'windowContinue')
        add(media, 'downloads', '&Downloads and offline podcasts', frame.show_downloads, 'windowDownloads')
        add(media, 'history', '&Listening history', frame.show_listening_history, 'windowHistory')
        media.AppendSeparator()
        add(media, 'backup', 'Profile &backup and restore', lambda: frame.backup_profile(None), 'windowBackup')
        media.AppendSeparator()
        add(media, 'tray', 'Hide to &notification area', frame.hide_to_tray, 'windowTray')
        add(media, 'exit', 'E&xit', frame.Close, 'windowExit')
        bar.Append(media, _('&File'))

        playback = wx.Menu()
        add(playback, 'stop', '&Stop playback', frame.toggle_playback, fixed='F8')
        add(playback, 'pause', '&Play / pause / resume', frame.pause_playback)
        add(playback, 'previous', 'P&revious episode / chapter', lambda: frame.navigate_media(-1), 'windowPrevious')
        add(playback, 'next', '&Next episode / chapter', lambda: frame.navigate_media(1), 'windowNext')
        playback.AppendSeparator()
        add(playback, 'down', '&Decrease volume', lambda: frame.adjust_volume(-5), fixed='F5')
        add(playback, 'up', '&Increase volume', lambda: frame.adjust_volume(5), fixed='F6')
        add(playback, 'device', '&Output device...', lambda: plugin._request_output_device_selection())
        playback.AppendSeparator()
        add(playback, 'record', 'S&tart radio recording', lambda: plugin._toggle_instant_recording())
        add(playback, 'folder', 'Open recordings &folder', lambda: plugin.script_openRecordingsFolder(None))
        playback.AppendSeparator()
        add(playback, 'sleep', 'Sleep ti&mer', frame.show_sleep, 'windowSleep')
        bar.Append(playback, _('&Playback'))

        library = wx.Menu()
        for name, label, focus in (('stations', '&All stations', 'search'), ('favourites', '&Favourites', 'favorites'),
                                   ('podcasts', '&Podcasts', 'podcasts'), ('books', 'Audio &books', 'audiobooks'),
                                   ('jukebox', '&Jukebox', 'jukebox'), ('liked', '&Liked songs', 4),
                                   ('schedule', '&Scheduled recordings', 2), ('timers', '&Timers and alarms', 3)):
            add(library, name, label, lambda focus=focus: plugin._open_dialog(focus=focus))
        bar.Append(library, _('&Library'))

        tools = wx.Menu()
        add(tools, 'settings', '&Settings...', frame._popupSettingsDialog, 'windowSettings')
        add(tools, 'commands', '&Commands and shortcuts...', lambda: frame.shortcuts.show(frame, _), 'windowCommands')
        add(tools, 'language', '&Language / Dil...', lambda: frame.change_language(None), 'windowLanguage')
        tools.AppendSeparator()
        add(tools, 'messages', '&Notification history', lambda: frame.history(None), 'windowMessages')
        bar.Append(tools, _('&Tools'))

        help_menu = wx.Menu()
        add(help_menu, 'help', '&Help', lambda: frame.help(None), fixed='F1')
        add(help_menu, 'keys', '&Keyboard shortcuts', frame.show_shortcut_list, 'windowKeys')
        add(help_menu, 'news', "&What's new", frame.show_news)
        help_menu.AppendSeparator()
        add(help_menu, 'feedback', 'Send &feedback...', frame.show_feedback, 'windowFeedback')
        add(help_menu, 'updates', 'Check for &updates', frame.open_update_options, 'windowUpdates')
        help_menu.AppendSeparator()
        add(help_menu, 'about', '&About freeAudio Desktop', lambda: frame.about(None), 'windowAbout')
        bar.Append(help_menu, _('&Help'))
        frame.SetMenuBar(bar)
        self.bar = bar

    def set_label(self, name, label):
        self.items[name][1] = label

    def refresh(self):
        shortcuts = self.frame.shortcuts
        active = set(shortcuts.local_registered.values())
        for entry in self.items.values():
            item, label, local, fixed, shown = entry
            key = fixed or (key_text(shortcuts.effective.get(local, ''), self.frame.translate) if local in active else '')
            text = label + ('\t' + key if key else '')
            if text != shown:
                item.SetItemLabel(text)
                entry[4] = text
