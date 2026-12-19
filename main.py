"""freeAudio Desktop: standalone, native Windows application."""
import argparse
import json
import logging
from logging.handlers import RotatingFileHandler
import os
from pathlib import Path
import sys
import threading
import time
import traceback
import wx
import wx.lib.scrolledpanel
from desktop.storage import Settings, data_directory
from desktop.host import install, SettingsDialog
from desktop.version import VERSION

ROOT = Path(__file__).resolve().parent
APP_DIR = Path(sys.executable).resolve().parent if getattr(sys, 'frozen', False) else ROOT


class DesktopFrame(wx.Frame):
    def prePopup(self):
        pass

    def postPopup(self):
        pass

    def _popupSettingsDialog(self, dialogClass=None, panelClass=None):
        if panelClass is None:
            from freeAudio.settingsPanel import freeAudioSettingsPanel
            panelClass = freeAudioSettingsPanel
        with SettingsDialog(self, panelClass, self.settings, self.translate) as dialog:
            dialog.ShowModal()

    def build(self, plugin, settings, translate, notifications):
        from desktop.shortcuts import Shortcuts
        self.plugin, self.settings, self.translate = plugin, settings, translate
        self.notifications = notifications
        self._closing = False
        self._downloads_window = self._listening_window = None
        self._continue_window = self._sleep_window = None
        self._feedback_window = self._tray = None
        self._restart = False
        plugin._desktop_shortcut_text = self.shortcut_text
        from desktop.sleep_timer import SleepTimer
        self.sleep_timer = SleepTimer()
        self._power_pending_since = None
        self._power_launching = False
        from desktop.downloads import DownloadManager
        from desktop.catalog import ListeningHistory
        def download_episode(*args, **kwargs):
            from freeAudio.podcast import download_episode_file
            return download_episode_file(*args, **kwargs)
        def download_destination(title, url):
            from freeAudio.podcast import episode_download_target
            return episode_download_target(title, url)[0]
        self.downloads = DownloadManager(settings.directory, download_episode,
                                        lambda item: wx.CallAfter(self.download_finished, item), download_destination)
        self.listening_history = ListeningHistory(settings.directory)
        self.plugin._desktop_downloads = self.downloads
        try:
            for item in self.downloads.snapshot():
                if (item['state'] == 'completed' and item.get('listened_override') is None
                        and plugin._player.get_podcast_position(item['url']) == -1):
                    self.downloads.mark_finished(item['url'])
        except Exception:
            logging.exception('Could not migrate completed episode status')
        for catalog in (self.downloads,self.listening_history):
            if catalog.recovery:
                wx.CallAfter(notifications.message, translate('A library list could not be changed safely. Existing data was kept: %s' if catalog.read_only else 'A library list needed recovery. The original data was kept at: %s') % catalog.recovery)
        self._download_shutdown_requested = False
        self._exit_recordings_confirmed = False
        self._history_error_reported = False
        self._update_check_running = False
        self._update_manual_requested = False
        self._startup_update_timer = None
        self._available_update = None
        self._announced_update = None
        self._save_error_reported = False
        self._pending_update = None
        self._stop_pending = None
        self._resume_after_stop = False
        _ = translate
        self.SetTitle('freeAudio Desktop ' + VERSION)
        self.set_icon()
        local_actions = {
            'windowPrevious': (_('Previous episode / chapter'), 'control+shift+leftArrow', lambda: self.navigate_media(-1)),
            'windowNext': (_('Next episode / chapter'), 'control+shift+rightArrow', lambda: self.navigate_media(1)),
            'windowLibrary': (_('Open library'), 'control+shift+l', lambda: plugin._open_dialog()),
            'windowContinue': (_('Continue listening'), 'control+shift+c', self.show_continue),
            'windowSleep': (_('Sleep timer'), 'control+shift+t', self.show_sleep),
            'windowDownloads': (_('Downloads and offline podcasts'), 'control+shift+d', self.show_downloads),
            'windowHistory': (_('Listening history'), 'control+shift+h', self.show_listening_history),
            'windowSettings': (_('Settings'), 'control+shift+s', self._popupSettingsDialog),
            'windowCommands': (_('Commands and shortcuts'), 'control+shift+k', lambda: self.shortcuts.show(self, _)),
            'windowMessages': (_('Notification history'), 'control+shift+n', lambda: self.history(None)),
            'windowLanguage': (_('Language / Dil'), 'control+shift+g', lambda: self.change_language(None)),
            'windowUpdates': (_('Check for updates'), 'control+shift+u', self.open_update_options),
            'windowBackup': (_('Profile backup and restore'), 'control+shift+b', lambda: self.backup_profile(None)),
            'windowHelp': (_('Help'), 'control+shift+f1', lambda: self.help(None)),
            'windowAbout': (_('About freeAudio Desktop'), 'control+shift+f2', lambda: self.about(None)),
            'windowFeedback': (_('Send feedback'), 'control+shift+f', self.show_feedback),
            'windowKeys': (_('Keyboard shortcuts'), 'control+shift+f3', self.show_shortcut_list),
            'windowTray': (_('Hide to notification area'), 'control+shift+m', self.hide_to_tray),
            'windowExit': (_('Exit'), 'control+shift+q', self.Close),
        }
        self.shortcuts = Shortcuts(self, plugin, settings, notifications.message, local_actions)
        from desktop.main_view import build_main_view
        view = build_main_view(self, notifications, _, plugin._player.get_volume())
        self._main_view = view
        self._stop_button, self._playback_status = view.stop, view.status
        self._update_status, self._updates_button = view.update_status, view.updates
        self._volume_control = view.volume
        self._syncing_volume = False
        browser, pause = view.browser, view.pause
        from desktop.menu import MainMenu
        self._menu = MainMenu(self)
        self._navigation_request = None
        plugin._desktop_navigate = self.navigate_media
        view.previous.Bind(wx.EVT_BUTTON, lambda event: self.navigate_media(-1))
        view.following.Bind(wx.EVT_BUTTON, lambda event: self.navigate_media(1))
        view.record.Bind(wx.EVT_BUTTON, lambda event: plugin._toggle_instant_recording())
        self._volume_control.Bind(wx.EVT_SPINCTRL, self.on_volume_input)
        self._volume_control.Bind(wx.EVT_TEXT_ENTER, self.on_volume_input)
        self._volume_control.Bind(wx.EVT_KILL_FOCUS, self.on_volume_input)
        self._stop_button.Bind(wx.EVT_BUTTON, lambda event: self.toggle_playback())
        pause.Bind(wx.EVT_BUTTON, lambda event: self.pause_playback())
        browser.Bind(wx.EVT_BUTTON, lambda event: plugin._open_dialog())
        view.updates.Bind(wx.EVT_BUTTON, lambda event: self.open_update_options())
        from desktop.accessibility import unique_mnemonics
        _labels = lambda *names: [_(name) for name in names]
        menu_letters = ''.join(label[label.index('&') + 1].upper() for label in
                               (self._menu.bar.GetMenuLabel(i) for i in range(self._menu.bar.GetMenuCount())) if '&' in label)
        unique_mnemonics(view.panel, reserved=menu_letters, dynamic={
            view.pause: _labels('Paus&e', '&Resume'),
            view.stop: _labels('&Stop playback (F8)', 'Play last &media (F8)'),
            view.record: [], view.updates: []})
        view.favourites.Bind(wx.EVT_CHAR_HOOK, self.favourite_key)
        view.favourites.Bind(wx.EVT_LISTBOX_DCLICK, lambda event: self.play_favourite())
        self.refresh_favourites()
        self.Bind(wx.EVT_CLOSE, self.exit)
        if settings['freeAudio'].get('resume_on_start') and settings['freeAudio'].get('last_station_url'):
            self._stop_button.SetFocus()
        elif view.favourites.IsShown():
            view.favourites.SetFocus()
        else:
            browser.SetFocus()
        self.Bind(wx.EVT_CHAR_HOOK, self.playback_key)
        self._playback_timer = wx.Timer(self)
        self.Bind(wx.EVT_TIMER, self.refresh_playback_status, self._playback_timer)
        self._playback_timer.Start(500)
        if self.shortcuts.failures:
            wx.CallAfter(notifications.message, _('Some shortcuts are unavailable. Open Commands and shortcuts for details.'))
        self._autosave = wx.Timer(self)
        def autosave(event):
            self.persist_settings()
            self.shortcuts.refresh_catalog()
        self.Bind(wx.EVT_TIMER, autosave, self._autosave)
        self._autosave.Start(10000)

    def playback_key(self, event):
        if event.GetKeyCode() in (wx.WXK_F5, wx.WXK_F6) and not event.HasAnyModifiers():
            self.adjust_volume(-5 if event.GetKeyCode() == wx.WXK_F5 else 5)
        elif event.GetKeyCode() == wx.WXK_F8 and not event.HasAnyModifiers():
            if not event.IsAutoRepeat():
                self.toggle_playback()
        elif event.GetKeyCode() == wx.WXK_F1 and not event.HasAnyModifiers():
            self.help(None)
        else:
            event.Skip()

    def refresh_playback_status(self, event=None):
        if self._closing:
            return
        if getattr(self, '_activation_request', None) is not None:
            self.check_activation()
        if hasattr(self, "sleep_timer"):
            self.sleep_tick()
        player = self.plugin._player
        if getattr(self, "_main_view", None) is not None:
            self.refresh_main_media_controls()
            self.refresh_visible_controls()
            self.refresh_favourites()
            self.refresh_local_shortcut_labels()
        if not player.has_media() and hasattr(self, 'listening_history'):
            self.listening_history.last_key = None
        if player.is_playing() and hasattr(self, 'listening_history'):
            try:
                self.listening_history.observe(player.get_current_station())
            except Exception:
                if not self._history_error_reported:
                    logging.exception('Could not save listening history')
                    self._history_error_reported = True
                    self.notifications.message(self.translate('Listening history could not be saved. Playback continues.'))
        if player.has_media():
            label = self.translate('Current media: %s' if player.is_playing() else 'Paused: %s') % player.get_current_name()
        else:
            label = self.translate('Playback stopped')
        if getattr(self, '_last_playback_label', None) != label:
            self._last_playback_label = label
            self._playback_status.SetLabel(label)
            if getattr(self, '_main_view', None) is not None:
                self._main_view.relayout()
        if getattr(self, '_volume_control', None) is not None:
            self.sync_main_volume()
        pending = getattr(self, '_stop_pending', None) is not None
        if pending and time.monotonic() > getattr(self, '_stop_announcement_due', float('inf')):
            self._stop_announcement_due = float('inf')
            self.notifications.message(self.translate('Stopping playback...'))
        gate = getattr(self, '_playback_gate', None)
        connecting = gate is not None and gate.pending is not None and gate.pending == gate.current
        stopping = getattr(self, '_resume_after_stop', False) if pending else player.has_media() or connecting
        button_label = self.translate('&Stop playback (F8)' if stopping else 'Play last &media (F8)')
        for button in (self._stop_button, getattr(getattr(self.plugin, '_dialog', None), '_stop_btn', None)):
            if button and button.GetLabel() != button_label:
                button.SetLabel(button_label)
        if getattr(self, '_menu', None) is not None:
            self._menu.set_label('stop', self.translate('&Stop playback' if stopping else 'Play l&ast media'))

    def refresh_local_shortcut_labels(self):
        from desktop.menu import key_text
        active = set(self.shortcuts.local_registered.values())
        changed = False
        for name, button in (('windowPrevious', self._main_view.previous), ('windowNext', self._main_view.following),
                             ('windowLibrary', self._main_view.browser)):
            label = button.GetLabel()
            old = getattr(button, '_shortcut_suffix', '')
            if old and label.endswith(old): label = label[:-len(old)]
            key = key_text(self.shortcuts.effective.get(name, ''), self.translate) if name in active else ''
            suffix = ' (' + key + ')' if key else ''
            button._shortcut_suffix = suffix
            if button.GetLabel() != label + suffix:
                button.SetLabel(label + suffix); changed = True
        self._menu.refresh()
        if changed: self._main_view.relayout()

    def shortcut_text(self, command):
        """The key that currently works for a command, or an empty string."""
        from desktop.menu import key_text
        active = {item[0] for item in self.shortcuts.registered.values()} | set(self.shortcuts.local_registered.values())
        return key_text(self.shortcuts.effective.get(command, ''), self.translate) if command in active else ''

    def refresh_main_media_controls(self):
        view = self._main_view
        recorder = getattr(self.plugin, '_recorder', None)
        active = bool(recorder and recorder.is_recording())
        busy = bool(getattr(self.plugin, '_instant_record_busy', False))
        key = self.shortcuts.effective.get('toggleRecord', '')
        from desktop.menu import key_text
        key_label = key_text(key, self.translate)
        unavailable = any(item.startswith('toggleRecord:') for item in self.shortcuts.failures)
        label = self.translate('Stop radio recording' if active else 'Start radio recording')
        if key and not unavailable: label += ' (' + key_label + ')'
        if view.record.GetLabel() != label: view.record.SetLabel(label)
        self._menu.set_label('record', self.translate('S&top radio recording' if active else 'S&tart radio recording'))
        hint = self.translate('Recording continues independently of playback.') if active else ''
        if getattr(self, '_recording_hint_text', None) != hint:
            self._recording_hint_text = hint
            view.record_hint.Show(bool(hint))
            view.relayout()

    def refresh_visible_controls(self):
        """Offer only the buttons that can do something now.

        A button never disappears under the user's focus, nor during the short
        gap while one station or episode replaces another.
        """
        view, player = self._main_view, self.plugin._player
        station = player.get_current_station() if player.has_media() else None
        loaded = isinstance(station, dict)
        kind = station.get('media_kind') if loaded else None
        recorder = getattr(self.plugin, '_recorder', None)
        recording = bool(recorder and recorder.is_recording()) or bool(getattr(self.plugin, '_instant_record_busy', False))
        episodes = kind in ('podcast', 'audiobook')
        changed = False
        label = self.translate('Paus&e' if player.is_playing() else '&Resume')
        if view.pause.GetLabel() != label:
            view.pause.SetLabel(label)
        for button, wanted in ((view.pause, loaded), (view.previous, episodes), (view.following, episodes),
                               (view.record, recording or loaded and not episodes and kind != 'jukebox')):
            button._idle_ticks = 0 if wanted else getattr(button, '_idle_ticks', 0) + 1
            show = wanted or button.IsShown() and (button.HasFocus() or button._idle_ticks < 4)
            if button.IsShown() != show:
                button.Show(show)
                changed = True
        if changed:
            view.relayout()

    def refresh_favourites(self):
        """Keep the main window's favourites in step with the library."""
        view, manager = self._main_view, getattr(self.plugin, '_manager', None)
        wanted = manager is not None and self.settings['freeAudio'].get('show_favourites', True)
        stations = manager.get_favorites() if wanted else []
        names = [str(station.get('name') or '').strip() or self.translate('Unknown station') for station in stations]
        keys = [station.get('stationuuid') or station.get('url') for station in stations]
        if (names, keys) == getattr(self, '_favourites_shown', ([], [])):
            self._favourites = stations
            return
        box, old_keys = view.favourites, getattr(self, '_favourites_shown', ([], []))[1]
        index = box.GetSelection()
        selected = old_keys[index] if 0 <= index < len(old_keys) else None
        if not stations and box.HasFocus():
            view.browser.SetFocus()
        self._favourites, self._favourites_shown = stations, (names, keys)
        box.Set(names)
        if stations:
            box.SetSelection(keys.index(selected) if selected in keys else max(0, min(index, len(keys) - 1)))
        if box.IsShown() != bool(stations):
            view.favourites_label.Show(bool(stations))
            box.Show(bool(stations))
            view.relayout()

    def favourite_key(self, event):
        if event.GetKeyCode() in (wx.WXK_RETURN, wx.WXK_NUMPAD_ENTER) and not event.HasAnyModifiers():
            if not event.IsAutoRepeat():
                self.play_favourite()
        else:
            event.Skip()

    def play_favourite(self):
        index = self._main_view.favourites.GetSelection()
        if not self._closing and 0 <= index < len(self._favourites):
            self.plugin._play_station(self._favourites[index])

    def navigate_media(self, direction):
        if self._closing: return
        player = self.plugin._player
        station = dict(player.get_current_station() or {})
        if not player.has_media() or station.get('media_kind') not in ('podcast','audiobook'):
            self.notifications.message(self.translate('Select a podcast episode or audio book chapter first.'))
            return
        gate = self._playback_gate
        if self._navigation_request == gate.current:
            self.notifications.message(self.translate('An episode is already being opened.'))
            return
        token = gate.request()
        self._navigation_request = token
        self.notifications.message(self.translate('Opening episode / chapter...'))
        def work():
            target = commit = error = None
            try:
                from desktop.navigation import adjacent_media
                target, commit = adjacent_media(self.plugin,station,direction,self.downloads)
            except Exception as exc: error = str(exc)
            wx.CallAfter(self.navigation_done,token,target,commit,error)
        threading.Thread(target=work,daemon=True,name='desktop-navigation').start()

    def navigation_done(self, token, target, commit, error):
        if not self or self._closing or self._playback_gate.current != token: return
        self._navigation_request = None
        if error:
            self._playback_gate.cancel()
            self.notifications.message(self.translate(error))
            return
        try:
            if commit: commit()
            self.plugin._play_station(target)
            if target.get('media_kind') == 'audiobook':
                self.plugin._nav_sync_dialog_audiobook(target.get('getem_detail_url'))
        except Exception as exc:
            self._playback_gate.cancel()
            self.notifications.message(self.translate('Operation failed: %s') % str(exc))

    def adjust_volume(self, delta):
        if not self._closing:
            self.set_main_volume(self.plugin._player.get_volume() + delta)

    def set_main_volume(self, value):
        if self._closing:
            return
        try:
            volume = max(0, min(200, int(value)))
            self.plugin._player.set_volume(volume)
            self.settings['freeAudio']['volume'] = min(100, volume)
            self.plugin._sync_dialog_volume(volume)
            self.sync_main_volume(force=True)
            self.notifications.message(self.translate('Volume %d') % volume)
        except Exception:
            logging.exception('Could not change volume')
            self.notifications.message(self.translate('Could not change volume. Please try again.'))

    def on_volume_input(self, event):
        if not self._closing and not self._syncing_volume:
            value = self._volume_control.GetValue()
            if value != self.plugin._player.get_volume():
                self.set_main_volume(value)
        event.Skip()

    def sync_main_volume(self, force=False):
        if self._closing:
            return
        control = self._volume_control
        focus = wx.Window.FindFocus()
        if not force and focus is not None and (focus == control or control.IsDescendant(focus)):
            return
        volume = max(0, min(200, int(self.plugin._player.get_volume())))
        if control.GetValue() != volume:
            self._syncing_volume = True
            try:
                control.SetValue(volume)
            finally:
                self._syncing_volume = False

    def toggle_playback(self):
        if self._closing:
            return
        if getattr(self, '_stop_pending', None) is not None:
            self._resume_after_stop = not self._resume_after_stop
            self.refresh_playback_status()
            self.notifications.message(self.translate('Playback will restart after stopping.' if self._resume_after_stop
                                                       else 'Playback will remain stopped.'))
        elif self.plugin._player.has_media() or (
                getattr(self, '_playback_gate', None) is not None and
                self._playback_gate.pending is not None and self._playback_gate.pending == self._playback_gate.current):
            self.stop_playback()
        else:
            self.pause_playback()

    def stop_playback(self):
        if self._closing:
            return
        token = self._playback_gate.cancel()
        self._stop_pending = token
        self._last_stop_succeeded = None
        self._resume_after_stop = False
        timer = getattr(self.plugin, '_pause_resume_timer', None)
        if timer:
            timer.Stop()
            self.plugin._pause_resume_timer = None
        # Usually playback stops at once and one message is enough; the status
        # timer announces a stop that takes longer.
        self._stop_announcement_due = time.monotonic() + .9
        def finish(error):
            if self._closing:
                return
            if token != self._playback_gate.current:
                if self._stop_pending == token:
                    self._stop_pending = None
                    self._resume_after_stop = False
                    self.refresh_playback_status()
                return
            restart = self._resume_after_stop and not error
            self._last_stop_succeeded = token if not error and not restart else None
            self._stop_pending = None
            self._resume_after_stop = False
            self.refresh_playback_status()
            recorder = getattr(self.plugin, '_recorder', None)
            if error:
                self.notifications.message(self.translate('Could not stop playback. Please try again.'))
            elif not restart:
                recording = bool(recorder and recorder.is_recording())
                self.notifications.message(self.translate('Playback stopped'),
                                           hint=self.translate('The recording continues.') if recording else '')
            if restart:
                self.pause_playback()
        def work():
            error = None
            try:
                def stop():
                    self.plugin._player.stop()
                    self.plugin._stations = []
                    self.plugin._current_index = -1
                self._playback_gate.run(token, stop)
            except Exception as exc:
                logging.exception('Could not stop playback')
                error = exc
            wx.CallAfter(finish, error)
        threading.Thread(target=work, daemon=True, name='desktop-stop-playback').start()

    def pause_playback(self):
        if self._closing:
            return
        if getattr(self, '_stop_pending', None) is not None:
            self._resume_after_stop = True
            self.refresh_playback_status()
            return
        player = self.plugin._player
        if not player.has_media():
            if self.settings['freeAudio'].get('last_station_url', '').strip():
                self.plugin._resume_last_station()
            else:
                self.notifications.message(self.translate('No media is playing. Open the library to choose media.'))
            return
        # A native button is one action per activation, independent of the
        # optional double/triple-press actions configured for global hotkeys.
        if player.is_playing():
            player.pause()
            self.notifications.message(self.translate('Paused'))
        else:
            player.resume()
            self.notifications.message(self.translate('Playing'))

    def history(self, event):
        _ = self.translate
        with wx.Dialog(self, title=_('Notification history'), size=(700, 450),
                       style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER) as dialog:
            outer = wx.BoxSizer(wx.VERTICAL)
            text = wx.TextCtrl(dialog, value=self.notifications.log_text() or _('No notifications yet.'),
                               style=wx.TE_MULTILINE | wx.TE_READONLY)
            text.SetName(_('Notifications'))
            outer.Add(text, 1, wx.EXPAND | wx.ALL, 10)
            outer.Add(dialog.CreateButtonSizer(wx.CLOSE), 0, wx.ALL, 10)
            dialog.SetSizer(outer)
            dialog.SetEscapeId(wx.ID_CLOSE)
            text.SetFocus()
            dialog.ShowModal()

    def show_continue(self, event=None):
        from desktop.listening_dialogs import ContinueDialog
        if not self._continue_window:
            self._continue_window = ContinueDialog(self)
        else:
            self._continue_window.refresh()
        self._continue_window.Show(); self._continue_window.Raise()
        wx.CallAfter(self._continue_window.list.SetFocus)

    def show_sleep(self, event=None, focus_cancel=False):
        from desktop.listening_dialogs import SleepDialog
        if not self._sleep_window:
            self._sleep_window = SleepDialog(self)
        self._sleep_window.Show(); self._sleep_window.Raise()
        wx.CallAfter((self._sleep_window.cancel if focus_cancel else self._sleep_window.mode).SetFocus)

    def sleep_status(self):
        timer = self.sleep_timer
        if self._power_pending_since is not None:
            return self.translate('Preparing computer shutdown. Cancel is still available.')
        if timer.mode is None:
            return self.translate('No sleep timer is active.')
        action = self.translate('Shut down the computer' if timer.action == 'shutdown' else 'Stop playback')
        if timer.mode == 'end':
            return action + ' — ' + self.translate('At the end of this episode / chapter')
        from desktop.continue_listening import time_label
        return action + ' — ' + self.translate('Remaining: %s') % time_label(timer.remaining())

    def cancel_sleep(self):
        self.sleep_timer.cancel()
        self._power_pending_since = None
        self.notifications.message(self.translate('Sleep timer cancelled.'))
        if self._sleep_window: self._sleep_window.refresh()

    def scheduled_sleep_stop(self, expected_station, generation=None):
        if (not self._closing and self._playback_gate.pending is None
                and (generation is None or generation == self._playback_gate.current)
                and self.plugin._player.get_current_station() == expected_station):
            self.stop_playback()

    def has_background_jobs(self):
        recorder = self.plugin._recorder
        return (recorder.is_recording() or bool(recorder.get_active_scheduled())
                or any(x['state'] in self.downloads.ACTIVE for x in self.downloads.snapshot()))

    def handle_media_finished(self, station):
        if self._closing: return True
        try:
            if station.get('media_kind') == 'podcast':
                self.downloads.mark_finished(station.get('podcast_resume_key') or station.get('url'))
        except Exception:
            logging.exception('Could not save listened episode status')
        from desktop.sleep_timer import media_identity
        current = media_identity(self.plugin._player.get_current_station())
        if self._playback_gate.pending is not None or (current is not None and current != media_identity(station)):
            self.sleep_timer.changed_media(current)
            return True  # A late finish callback must not stop or advance new media.
        action = self.sleep_timer.finished(media_identity(station))
        if action:
            self.stop_playback()
            return True
        return False

    def sleep_tick(self):
        import time
        if self._closing or self._power_launching: return
        from desktop.sleep_timer import media_identity
        timer = self.sleep_timer
        station = self.plugin._player.get_current_station()
        if timer.changed_media(media_identity(station)):
            self.notifications.message(self.translate('End-of-episode sleep timer cancelled because the media changed.'))
        if ((timer.action == 'shutdown' or self._power_pending_since is not None) and self.has_background_jobs()):
            self.cancel_sleep()
            self.notifications.message(self.translate('Computer shutdown cancelled: a recording or download is active.'))
            return
        action = timer.poll()
        if action == 'warning':
            self.notifications.message(self.translate('The computer will shut down within 60 seconds. Use Cancel timer to stop it.'))
            self.show_sleep(focus_cancel=True)
        elif action == 'stop':
            self.stop_playback()
        elif action == 'shutdown':
            self._power_pending_since = time.monotonic()
            self.stop_playback()
            self._power_stop_token = self._playback_gate.current
        if self._power_pending_since is not None:
            if (self._playback_gate.current != self._power_stop_token or self._resume_after_stop
                    or (self._stop_pending is None and (self._last_stop_succeeded != self._power_stop_token
                                                       or self.plugin._player.has_media()))):
                self.cancel_sleep()
                self.notifications.message(self.translate('Computer shutdown cancelled because playback changed or could not be stopped.'))
            elif time.monotonic() - self._power_pending_since > 30:
                self._power_pending_since = None
                self.notifications.message(self.translate('Computer shutdown cancelled because playback did not stop in time.'))
            elif self._stop_pending is None:
                if not self.persist_settings():
                    self._power_pending_since = None
                    return
                self._power_launching = True
                self._power_pending_since = None
                test_mode = getattr(self, '_no_power_actions', False)
                def work():
                    error = None
                    try:
                        from desktop.sleep_timer import request_windows_shutdown
                        request_windows_shutdown(test_mode=test_mode)
                    except Exception as exc: error = str(exc)
                    wx.CallAfter(self.shutdown_result,error)
                threading.Thread(target=work,daemon=True,name='desktop-power-request').start()
        if getattr(self, '_menu', None) is not None:
            self._menu.set_label('sleep', self.translate('Sleep ti&mer (active)' if timer.mode or self._power_pending_since else 'Sleep ti&mer'))

    def shutdown_result(self, error):
        if not self or self._closing: return
        self._power_launching = False
        if error:
            self.notifications.message(self.translate('Computer shutdown could not be started: %s') % error)

    def show_downloads(self, event=None):
        from desktop.media_dialogs import DownloadsDialog
        if not self._downloads_window:
            self._downloads_window = DownloadsDialog(self)
        self._downloads_window.Show()
        self._downloads_window.Raise()
        wx.CallAfter(self._downloads_window.list.SetFocus)

    def show_listening_history(self, event=None):
        from desktop.media_dialogs import HistoryDialog
        if not self._listening_window:
            self._listening_window = HistoryDialog(self)
        self._listening_window.Show()
        self._listening_window.Raise()
        wx.CallAfter(self._listening_window.list.SetFocus)

    def download_finished(self, item):
        if self._closing or not self or self._download_shutdown_requested:
            return
        state = item['state']
        if state == 'completed':
            message = self.translate('Download complete: %s') % self.downloads.resolve_path(item)
        elif state == 'cancelled':
            message = self.translate('Download cancelled: %s') % item['title']
        else:
            message = self.translate('Download failed: %s') % (item['title'] + ': ' + item['error'])
        self.notifications.message(message)

    def play_history(self, station):
        station = dict(station)
        if station.get('getem_detail_url'):
            token = self._playback_gate.request()
            self.notifications.message(self.translate('Opening saved media...'))
            def work():
                try:
                    rebuilt = self.plugin._rebuild_getem_resume_url(station['getem_detail_url'], station.get('getem_chapter_index', 0))
                    def ready():
                        if not self or self._closing or self._playback_gate.current != token:
                            return
                        if rebuilt:
                            self.plugin._play_station(rebuilt)
                        else:
                            self._playback_gate.cancel()
                            self.notifications.message(self.translate('Saved media could not be opened. Check your account and library.'))
                    wx.CallAfter(ready)
                except Exception:
                    logging.exception('Could not rebuild history media')
                    wx.CallAfter(self.history_open_failed, token)
            threading.Thread(target=work, daemon=True).start()
            return
        url = station.get('url', '')
        if not url.lower().startswith(('http://', 'https://')) and not Path(url).is_file():
            self.notifications.message(self.translate('The downloaded file is not available'))
            return
        self.plugin._play_station(station)

    def history_open_failed(self, token):
        if self and not self._closing and self._playback_gate.current == token:
            self._playback_gate.cancel()
            self.notifications.message(self.translate('Saved media could not be opened. Check your account and library.'))

    def set_icon(self):
        path = ROOT / 'assets' / 'freeAudio.ico'
        self._icon = None
        if path.is_file():
            self.SetIcons(wx.IconBundle(str(path), wx.BITMAP_TYPE_ICO))
            self._icon = wx.Icon(str(path), wx.BITMAP_TYPE_ICO, 32, 32)

    def hide_to_tray(self):
        """Playback, recordings, downloads and global shortcuts keep working."""
        if self._closing or self._icon is None:
            return
        if self._tray is None:
            from desktop.tray import TrayIcon
            self._tray = TrayIcon(self, self._icon)
        self.Hide()
        key = self.shortcut_text('openDialog')
        self.notifications.message(self.translate('freeAudio Desktop is in the notification area and keeps working.'),
                                   hint=self.translate('Open the library with %s.') % key if key else '')

    def show_from_tray(self):
        if self._closing:
            return
        if self._tray is not None:
            self._tray.Destroy()
            self._tray = None
        self.Show()
        if self.IsIconized():
            self.Iconize(False)
        self.Raise()
        self._stop_button.SetFocus()

    def check_activation(self):
        """A second start of the application asks this one to come forward."""
        if self._activation_request.exists():
            try:
                self._activation_request.unlink()
            except OSError:
                return
            self.show_from_tray()

    def text_window(self, title, name, value, link=None):
        _ = self.translate
        with wx.Dialog(self, title=title, size=(720, 540),
                       style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER) as dialog:
            outer = wx.BoxSizer(wx.VERTICAL)
            outer.Add(wx.StaticText(dialog, label=name), 0, wx.LEFT | wx.RIGHT | wx.TOP, 12)
            text = wx.TextCtrl(dialog, value=value, style=wx.TE_MULTILINE | wx.TE_READONLY)
            text.SetName(name)
            outer.Add(text, 1, wx.EXPAND | wx.ALL, 12)
            for label, url in link or ():
                from wx.adv import HyperlinkCtrl
                outer.Add(HyperlinkCtrl(dialog, label=label, url=url), 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 12)
            close = wx.Button(dialog, wx.ID_CLOSE, _('&Close'))
            close.Bind(wx.EVT_BUTTON, lambda event: dialog.EndModal(wx.ID_CLOSE))
            outer.Add(close, 0, wx.ALL | wx.ALIGN_RIGHT, 12)
            dialog.SetSizer(outer)
            dialog.SetEscapeId(wx.ID_CLOSE)
            text.SetInsertionPoint(0)
            text.SetFocus()
            dialog.ShowModal()

    def about(self, event=None):
        from desktop.credits import credits_text, ORIGINAL_URL, PROJECT_URL
        _ = self.translate
        self.text_window(_('About freeAudio Desktop'), _('Credits and license'),
                         credits_text(self.settings['desktop'].get('language', 'tr'), VERSION),
                         [(_('freeAudio Desktop on GitHub'), PROJECT_URL),
                          (_('Original freeAudio NVDA add-on'), ORIGINAL_URL)])

    def show_news_after_update(self, previous):
        """Once, on the first start of a new version."""
        def show():
            if not self._closing and self.IsShown() and not self.IsIconized():
                self.show_news(previous)
        self._news_timer = wx.CallLater(1500, show)

    def show_news(self, previous=None):
        from desktop.help_content import news_text
        _ = self.translate
        text = news_text(self.settings['desktop'].get('language', 'tr'))
        if previous:
            text = _('Updated from version %(old)s to %(new)s.') % {'old': previous, 'new': VERSION} + '\n\n' + text
        self.text_window(_("What's new in version %s") % VERSION, _("What's new"), text)

    def show_shortcut_list(self):
        from desktop.help_content import shortcut_list
        _ = self.translate
        self.text_window(_('Keyboard shortcuts'), _('Keyboard shortcuts'),
                         shortcut_list(self.settings['desktop'].get('language', 'tr'), self.shortcuts, self.shortcut_text))

    def show_feedback(self, event=None):
        from desktop.feedback import FeedbackDialog, read_targets
        if not self._feedback_window:
            self._feedback_window = FeedbackDialog(self, read_targets(ROOT / 'release-channel.json'))
        window = self._feedback_window
        window.Show(); window.Raise()
        wx.CallAfter(window.kind.SetFocus)

    def change_language(self, event):
        _ = self.translate
        before = self.settings['desktop'].get('language')
        with wx.SingleChoiceDialog(self, _('Choose the application language.'),
                                   'Language / Dil', ['Türkçe', 'English']) as dialog:
            dialog.SetSelection(0 if self.settings['desktop'].get('language') == 'tr' else 1)
            if dialog.ShowModal() != wx.ID_OK:
                return
            chosen = ['tr', 'en'][dialog.GetSelection()]
        if chosen == before:
            return
        self.settings['desktop']['language'] = chosen
        if not self.persist_settings():
            self.settings['desktop']['language'] = before
            return
        if wx.MessageBox(_('The new language is used after a restart. Restart freeAudio Desktop now?'),
                         'Language / Dil', wx.YES_NO | wx.ICON_QUESTION, self) == wx.YES:
            self._restart = True
            self.Close()
            if not self._closing and not self._download_shutdown_requested:
                self._restart = False  # The user kept a recording or download running.

    def help(self, event):
        path = ROOT / 'docs' / ('tr' if self.settings['desktop'].get('language') == 'tr' else '') / 'desktop.html'
        try:
            os.startfile(str(path))
        except OSError:
            logging.exception('Could not open help')
            self.notifications.message(self.translate('The help page could not be opened.'))

    def check_updates(self, silent=False):
        # The desktop has its own release channel. Never install an NVDA add-on.
        if getattr(self, '_closing', False):
            return
        if not wx.IsMainThread():
            wx.CallAfter(self.check_updates, silent)
            return
        from desktop.updates import check_release
        _ = self.translate
        repository = self.settings['desktop'].get('update_repository', '')
        if not repository:
            if not silent:
                self.notifications.message(_('The update channel has not been published yet.'))
            return
        if self._update_check_running:
            if not silent:
                self._update_manual_requested = True
            return
        self._update_check_running = True
        self._update_manual_requested = not silent
        def finish(result, error):
            if getattr(self, '_closing', False) or not self:
                return
            self._update_check_running = False
            automatic = silent and not self._update_manual_requested
            self._update_manual_requested = False
            if error is not None:
                if not automatic:
                    self.notifications.message(_('The update check could not be completed. Please try again later.'))
                return
            if result is None:
                self.clear_update_notice()
                if not automatic:
                    self.notifications.message(_('No newer release was found.'))
            else:
                version, url = result
                self.show_update_notice(version, url, announce=automatic)
                if not automatic:
                    self.offer_update(version, url)
        def work():
            try:
                result = check_release(repository, VERSION)
                wx.CallAfter(finish, result, None)
            except Exception as error:
                logging.exception('Update check failed')
                wx.CallAfter(finish, None, str(error))
        threading.Thread(target=work, daemon=True).start()

    def schedule_startup_update(self):
        if self._closing or not self.settings['desktop'].get('update_repository') or self._startup_update_timer is not None:
            return
        if not self.settings['freeAudio'].get('auto_check_updates', True):
            return
        def check():
            self._startup_update_timer = None
            if not self._closing and self.settings['freeAudio'].get('auto_check_updates', True):
                self.check_updates(silent=True)
        self._startup_update_timer = wx.CallLater(5000, check)

    def show_update_notice(self, version, url, announce=True):
        if self._closing:
            return
        self._available_update = (version, url)
        message = self.translate('Version %s is available. Use the update button to download it.') % version
        self._update_notice_text = message
        self._update_status.SetLabel(message)
        if getattr(self, '_menu', None) is not None:
            self._menu.set_label('updates', self.translate('Download &update %s...') % version)
        self._update_status.Show()
        self._updates_button.Show()
        self._update_status.Wrap(680)
        self._updates_button.SetLabel(self.translate('Download &update %s...') % version)
        if getattr(self, '_main_view', None) is not None:
            self._main_view.relayout()
        else:
            self._update_status.GetParent().Layout()
        if announce and self._announced_update != version:
            self.notifications.message(message)
        self._announced_update = version

    def clear_update_notice(self):
        self._available_update = None
        self._update_notice_text = ''
        self._update_status.SetLabel('')
        self._update_status.Hide()
        if self._updates_button.HasFocus(): self._stop_button.SetFocus()
        self._updates_button.Hide()
        self._updates_button.SetLabel(self.translate('Check for &updates'))
        if getattr(self, '_menu', None) is not None:
            self._menu.set_label('updates', self.translate('Check for &updates'))
        if getattr(self, '_main_view', None) is not None:
            self._main_view.relayout()
        else:
            self._update_status.GetParent().Layout()

    def open_update_options(self):
        if self._closing:
            return
        if self._available_update:
            self.offer_update(*self._available_update)
        else:
            self.check_updates()

    def offer_update(self, version, url):
        _ = self.translate
        portable = (APP_DIR / 'portable.flag').exists()
        installed = bool(getattr(sys, 'frozen', False) and not portable)
        first = _('Download and install update (application restarts)') if installed else _('Download portable update ZIP')
        choices = [first, _('Download only'), _('Open release page')]
        from desktop.update_dialog import UpdateOptionsDialog
        with UpdateOptionsDialog(self, self.settings['desktop']['update_repository'], version, choices, _) as choice:
            if choice.ShowModal() != wx.ID_OK:
                return
            selection = choice.GetSelection()
        if selection == 2:
            import webbrowser
            webbrowser.open(url)
            return
        from desktop.update_dialog import UpdateDownloadDialog
        repository = self.settings['desktop']['update_repository']
        with UpdateDownloadDialog(self, repository, version, portable or not installed,
                                  self.settings.directory / 'updates', _) as dialog:
            if dialog.ShowModal() != wx.ID_OK or dialog.result is None:
                return
            asset, path = dialog.result
        if installed and selection == 0:
            if not self.persist_settings():
                return
            self._pending_update = (asset, path)
            self.Close()
        else:
            wx.MessageBox(_('The verified update was saved to: %s') % str(path) + '\n\n' +
                          (_('For portable updates, close the application and preserve your data folder when extracting the new ZIP.') if asset.portable else ''),
                          _('Application update'), wx.OK | wx.ICON_INFORMATION, self)
            os.startfile(str(path.parent))

    def backup_profile(self, event):
        from desktop.backup import export_profile, prepare_restore
        _ = self.translate
        with wx.SingleChoiceDialog(self, _('Choose a profile action.'),
                                   _('Profile backup and restore'),
                                   [_('Create a backup'), _('Restore a backup at next startup')]) as choice:
            if choice.ShowModal() != wx.ID_OK:
                return
            restore = choice.GetSelection() == 1
        style = wx.FD_OPEN | wx.FD_FILE_MUST_EXIST if restore else wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT
        with wx.FileDialog(self, _('Profile backup'), wildcard='freeAudio Desktop (*.zip)|*.zip',
                           defaultFile='freeAudio-profile.zip', style=style) as picker:
            if picker.ShowModal() != wx.ID_OK:
                return
            path = picker.GetPath()
        try:
            if restore:
                if wx.MessageBox(_('Restore settings and libraries from this backup at the next startup? Your current profile will be backed up first.'),
                                 _('Restore profile'), wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION, self) != wx.YES:
                    return
                prepare_restore(self.settings.directory, path)
                self.notifications.message(_('Backup checked. Restart the application to restore it.'))
            else:
                self.settings.save()
                export_profile(self.settings.directory, path, VERSION)
                self.notifications.message(_('Profile backup saved. Recordings, downloads and account credentials are not included.'))
        except Exception as error:
            logging.exception('Profile operation failed')
            wx.MessageBox(_('The profile operation could not be completed.') + '\n' + str(error),
                          _('Error'), wx.OK | wx.ICON_ERROR, self)

    def persist_settings(self):
        try:
            self.settings.save()
            self._save_error_reported = False
            return True
        except Exception:
            logging.exception('Could not save the application profile')
            if not self._save_error_reported:
                self._save_error_reported = True
                self.notifications.message(self.translate('Settings could not be saved. Check that the profile folder is writable.'))
            return False

    def exit(self, event):
        if self._closing:
            return
        recorder = self.plugin._recorder
        if event.CanVeto() and not getattr(self, "_exit_recordings_confirmed", False) and (recorder.is_recording() or recorder.get_active_scheduled()):
            if wx.MessageBox(self.translate('A recording is in progress. Stop recording and exit?'),
                             'freeAudio Desktop', wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION, self) != wx.YES:
                self._pending_update = None
                self._restart = False
                event.Veto()
                return
        self._exit_recordings_confirmed = True
        pending_update = getattr(self, '_pending_update', None)
        if pending_update is not None and not getattr(self, '_download_shutdown_requested', False):
            try:
                from desktop.updates import verify_download
                verify_download(*pending_update)
                if not self.persist_settings():
                    self._pending_update = None
                    if event.CanVeto():
                        event.Veto()
                    return
            except Exception:
                logging.exception('Update changed before installation')
                self._pending_update = None
                wx.MessageBox(self.translate('The update could not be verified. Installation was cancelled.'),
                              self.translate('Error'), wx.OK | wx.ICON_ERROR, self)
                if event.CanVeto():
                    event.Veto()
                return
        manager = getattr(self, 'downloads', None)
        if manager is not None:
            active = any(item['state'] in manager.ACTIVE for item in manager.snapshot())
            if active and not self._download_shutdown_requested and event.CanVeto():
                if wx.MessageBox(self.translate('Downloads are in progress. Cancel them and exit?'),
                                 'freeAudio Desktop', wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION, self) != wx.YES:
                    self._pending_update = None
                    self._exit_recordings_confirmed = False
                    self._restart = False
                    event.Veto()
                    return
            if active or self._download_shutdown_requested:
                if not self._download_shutdown_requested:
                    self._download_shutdown_requested = True
                    manager.close()
                    self.notifications.message(self.translate('Cancelling downloads before exit...'))
                if any(worker.is_alive() for worker in manager.workers) and event.CanVeto():
                    event.Veto()
                    wx.CallLater(100, self.Close)
                    return
        self._closing = True
        # A wx.Timer must not outlive its window. Destroying the frame would
        # delete these windows without stopping their refresh timers.
        for name in ('_downloads_window', '_listening_window', '_continue_window',
                     '_sleep_window', '_feedback_window'):
            window = getattr(self, name, None)
            if window:
                window.Close(True)
        if getattr(self, '_tray', None) is not None:
            self._tray.Destroy()
            self._tray = None
        if hasattr(self, "sleep_timer"): self.sleep_timer.cancel()
        self._power_pending_since = None
        if manager is not None and not manager.closed:
            manager.close()
        if getattr(self, '_startup_update_timer', None) is not None:
            self._startup_update_timer.Stop()
            self._startup_update_timer = None
        if hasattr(self, '_playback_gate'):
            self._playback_gate.cancel()
        if hasattr(self, '_playback_timer'):
            self._playback_timer.Stop()
        self._autosave.Stop()
        self.shortcuts.close()
        try:
            self.plugin.terminate()
        finally:
            try:
                saved = self.persist_settings()
                if pending_update is not None and saved:
                    try:
                        from desktop.updates import launch_installer
                        launch_installer(*pending_update, APP_DIR, self.settings['desktop'].get('language', 'tr'))
                    except Exception:
                        logging.exception('Could not start the downloaded installer')
                        wx.MessageBox(self.translate('The installer could not be started. The verified download is kept in your profile updates folder.'),
                                      self.translate('Error'), wx.OK | wx.ICON_ERROR, self)
            finally:
                self.Destroy()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--version', action='version', version='freeAudio Desktop ' + VERSION)
    parser.add_argument('--portable', action='store_true')
    parser.add_argument('--data-dir', type=Path)
    parser.add_argument('--language', choices=['tr', 'en'])
    parser.add_argument('--smoke-test', action='store_true')
    args = parser.parse_args()
    app = wx.App(False)
    from desktop.lifetime import install_safe_callbacks, request_activation, hold_running_mutex
    from desktop import accessibility
    install_safe_callbacks()
    accessibility.install()
    from desktop.standard_translation import LocalizedMessageDialog, localized_message_box
    wx.MessageDialog = LocalizedMessageDialog
    wx.MessageBox = localized_message_box
    directory = args.data_dir or data_directory(APP_DIR, args.portable)
    directory.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(handlers=[RotatingFileHandler(directory / 'desktop.log',
                        maxBytes=1024 * 1024, backupCount=3, encoding='utf-8')],
                        level=logging.INFO, format='%(asctime)s %(levelname)s %(name)s %(message)s')
    frame = None
    try:
        import hashlib
        app._instance = wx.SingleInstanceChecker('freeAudioDesktop-' + hashlib.sha256(str(directory.resolve()).encode()).hexdigest()[:16])
        if app._instance.IsAnotherRunning():
            if request_activation(directory):
                return 0
            wx.MessageBox('freeAudio Desktop is already running. / Uygulama zaten çalışıyor.', 'freeAudio Desktop')
            return 1
        app._running_mutex = hold_running_mutex()
        (directory / 'activate.request').unlink(missing_ok=True)
        from desktop.backup import apply_pending_restore, export_profile
        try:
            apply_pending_restore(directory, VERSION)
        except Exception:
            logging.exception('Profile restore failed; continuing with existing settings')
            pending = directory / 'restore-pending.zip'
            if pending.exists():
                os.replace(pending, directory / 'restore-rejected.zip')
            wx.MessageBox('Profile restore failed. Existing settings were kept. / Yedek geri yüklenemedi. Mevcut ayarlar korundu.', 'freeAudio Desktop')
        settings = Settings(directory)
        from desktop.updates import read_channel
        published_repository = read_channel(ROOT / 'release-channel.json')
        if not settings['desktop'].get('update_repository') and published_repository:
            settings['desktop']['update_repository'] = published_repository
        backup_warning = False
        if settings['desktop'].get('last_version') != VERSION and settings.path.exists():
            try:
                export_profile(directory, directory / ('backups/profile-before-' + VERSION + '.zip'), VERSION)
            except Exception:
                logging.exception('Automatic pre-upgrade profile backup failed')
                backup_warning = True
        previous_version = settings['desktop'].get('last_version') if settings.path.exists() else None
        settings['desktop']['last_version'] = VERSION
        language = args.language or settings['desktop'].get('language', 'tr')
        settings['desktop']['language'] = language
        settings['freeAudio']['legacy_migrated'] = True
        if not settings['desktop'].get('update_repository'):
            settings['freeAudio']['auto_check_updates'] = False
        frame = DesktopFrame(None, title='freeAudio Desktop')
        frame._no_power_actions = args.smoke_test
        frame._activation_request = directory / 'activate.request'
        translate, notifications = install(ROOT, settings, frame, language)
        sys.path.insert(0, str(ROOT / 'vendor'))
        import freeAudio
        from freeAudio.radioDialog import RadioDialog
        RadioDialog._open_help = lambda self: frame.help(None)
        import globalPluginHandler
        # Replace host-specific actions; playback/content modules remain upstream.
        freeAudio.GlobalPlugin._build_tools_menu = lambda self: None
        freeAudio.GlobalPlugin._desktop_managed_updates = True
        freeAudio.GlobalPlugin._check_for_updates = lambda self, silent=False: frame.check_updates(silent)
        freeAudio._cleanup_orphaned_timeshift_buffers = lambda: None
        from desktop.playback import PlaybackGate, install_playback_gate
        frame._playback_gate = PlaybackGate()
        install_playback_gate(freeAudio.GlobalPlugin, frame._playback_gate)
        freeAudio.GlobalPlugin._stop_from_dialog = lambda self: frame.stop_playback()
        freeAudio.GlobalPlugin._toggle_from_dialog = lambda self: frame.toggle_playback()
        original_stop = freeAudio.GlobalPlugin.script_stop
        def desktop_stop(self, gesture):
            frame.stop_playback()
        desktop_stop.__dict__.update(original_stop.__dict__)
        desktop_stop.__doc__ = original_stop.__doc__
        freeAudio.GlobalPlugin.script_stop = desktop_stop
        original_finished = freeAudio.GlobalPlugin._on_podcast_finished_ui
        def desktop_finished(self, station):
            if hasattr(frame, 'sleep_timer') and frame.handle_media_finished(station):
                return
            original_finished(self, station)
        freeAudio.GlobalPlugin._on_podcast_finished_ui = desktop_finished
        plugin = freeAudio.GlobalPlugin()
        globalPluginHandler.runningPlugins.append(plugin)
        frame.build(plugin, settings, translate, notifications)
        plugin._timer_manager._desktop_stop = frame.scheduled_sleep_stop
        plugin._timer_manager._desktop_generation = lambda: frame._playback_gate.current
        if backup_warning:
            wx.CallAfter(notifications.message, translate('The automatic backup could not be created. Your existing profile was not changed.'))
        app.SetTopWindow(frame)
        frame.Show()
        if not args.smoke_test:
            frame.schedule_startup_update()
            if previous_version and previous_version != VERSION:
                frame.show_news_after_update(str(previous_version))
        if settings['freeAudio'].get('resume_on_start') and settings['freeAudio'].get('last_station_url'):
            wx.CallAfter(frame._stop_button.SetFocus)
        exit_code = 0
        if args.smoke_test:
            def smoke_checks():
                from desktop.installation import installation_scope
                installed_scope = installation_scope(APP_DIR)
                if frame._volume_control.GetName() != translate('Volume (%)'):
                    raise RuntimeError('Main volume accessible name regression')
                if frame._volume_control.GetValue() != plugin._player.get_volume():
                    raise RuntimeError('Main volume synchronization regression')
                frame.refresh_playback_status()
                expected_transport = translate('&Stop playback (F8)' if plugin._player.has_media() else 'Play last &media (F8)')
                if frame._stop_button.GetLabel() != expected_transport:
                    raise RuntimeError('Main stop button label regression')
                plugin._open_dialog()
                frame.refresh_playback_status()
                if plugin._dialog._stop_btn.GetLabel() != expected_transport:
                    raise RuntimeError('Library stop button label regression')
                from freeAudio.settingsPanel import freeAudioSettingsPanel
                settings_dialog = SettingsDialog(frame, freeAudioSettingsPanel, settings, translate)
                panel = settings_dialog.panel
                from desktop.accessibility import spoken_name
                if spoken_name(panel._resume.GetLabel()) != spoken_name(translate('&Resume last media when the application starts')):
                    raise RuntimeError('Desktop resume label regression')
                if panel._track_change_voice.GetString(0) != translate('Screen reader'):
                    raise RuntimeError('Desktop voice label regression')
                if plugin.script_openDialog.__doc__ != plugin.script_openDialog.description:
                    raise RuntimeError('Localized command descriptions must be preserved')
                if not settings['desktop'].get('update_repository') and panel._auto_check_updates.IsShown():
                    raise RuntimeError('Unconfigured update controls must be hidden')
                resume_label = panel._resume.GetLabel()
                braille_label = panel._braille_messages.GetLabel()
                standard_labels = [settings_dialog.FindWindow(button_id).GetLabel().replace('&','')
                                   for button_id in (wx.ID_OK,wx.ID_CANCEL)]
                expected_labels = ['Tamam','İptal'] if language == 'tr' else ['OK','Cancel']
                if standard_labels != expected_labels:
                    raise RuntimeError('Standard dialog button translation regression: '+str(standard_labels))
                settings_dialog.Destroy()
                import wave
                import time
                wave_path = directory / 'smoke-silence.wav'
                with wave.open(str(wave_path), 'wb') as sound:
                    sound.setparams((1, 2, 16000, 0, 'NONE', 'not compressed'))
                    sound.writeframes(b'\0\0' * 16000 * 5)
                audio_ok = None  # CI runners may have no audio output device.
                if os.environ.get('FREEAUDIO_SKIP_AUDIO_DEVICE_TEST') != '1':
                    engine = freeAudio.radioPlayer._BassEngine(str(Path(freeAudio.__file__).parent))
                    try:
                        if not engine.load():
                            raise RuntimeError('Packaged BASS host failed: ' + str(engine.get_stderr_tail()))
                        if not engine.play(str(wave_path.resolve()), volume_0_1=0, seekable=True):
                            raise RuntimeError('Packaged audio playback failed')
                        time.sleep(.1)
                        audio_ok, position, length = engine.timeshift_seek(2)
                        if not audio_ok or length < 4.9:
                            raise RuntimeError('Packaged audio seek failed')
                    finally:
                        engine.unload()
                (directory / 'smoke-test.json').write_text(json.dumps({
                    'version': VERSION, 'language': language,
                    'installation_scope': installed_scope,
                    'tabs': plugin._dialog._notebook.GetPageCount(),
                    'commands': len(frame.shortcuts.commands),
                    'shortcut_failures': frame.shortcuts.failures,
                    'audio_devices': plugin._player.get_audio_devices(),
                    'windows_voices': freeAudio._list_sapi5_voices(),
                    'icon': frame._icon is not None,
                    'engine_module_path': freeAudio.__file__,
                    'local_audio_play_and_seek': audio_ok,
                    'screen_reader_bridges': [type(item).__name__ for item in notifications.outputs],
                    'main_volume_name': frame._volume_control.GetName(),
                    'main_volume': frame._volume_control.GetValue(),
                    'resume_label': resume_label,
                    'braille_label': braille_label,
                    'standard_dialog_labels': standard_labels,
                }, ensure_ascii=False, indent=2), encoding='utf-8')
                frame.Close()
            def smoke():
                nonlocal exit_code
                try:
                    smoke_checks()
                except Exception:
                    exit_code = 1
                    details = traceback.format_exc()
                    (directory / 'smoke-error.txt').write_text(details, encoding='utf-8')
                    print(details, file=sys.stderr)
                    frame.Close()
            wx.CallLater(1000, smoke)
        app.MainLoop()
        if frame and getattr(frame, '_restart', False):
            from desktop.lifetime import restart
            del app._instance  # The new process must not find this one.
            restart(args)
        return exit_code
    except Exception:
        details = traceback.format_exc()
        logging.exception('Application startup failed')
        (directory / 'startup-error.txt').write_text(details, encoding='utf-8')
        if args.smoke_test:
            print(details, file=sys.stderr)
        else:
            wx.MessageBox('freeAudio Desktop\n' + details, 'Startup error / Başlatma hatası', wx.OK | wx.ICON_ERROR)
        if frame:
            frame.Destroy()
        return 1


if __name__ == '__main__':
    result = main()
    from desktop.lifetime import finish
    finish(result)
