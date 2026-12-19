"""Announcement choices, the settings window, visible controls and release notes."""
import ast
import gettext
import importlib
from pathlib import Path
import sys
import tempfile
import types
import unittest
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import wx
from desktop.announcements import Announcements, GROUPS, KEYS, pattern
from desktop.host import Notifications, SettingsDialog, install
from desktop.storage import Settings
from desktop.updates import localized_notes
sys.path.insert(0, str(ROOT / 'tests'))
import test_main_volume


def catalogue(language):
    return gettext.translation('nvda', str(ROOT / 'locale'), languages=[language], fallback=True)


class AnnouncementTests(unittest.TestCase):
    def choice(self, language='tr', **values):
        return Announcements(catalogue(language), {'freeAudio': values})

    def test_every_listed_message_still_exists_in_the_program(self):
        texts = set()
        for path in [ROOT / 'main.py', *(ROOT / 'desktop').glob('*.py'), *(ROOT / 'vendor/freeAudio').glob('*.py')]:
            if path.name != 'announcements.py':
                for node in ast.walk(ast.parse(path.read_text(encoding='utf-8-sig'))):
                    if isinstance(node, ast.Constant) and isinstance(node.value, str):
                        texts.add(node.value)
        for key, label, entries in GROUPS:
            for entry in entries:
                for text in entry if isinstance(entry, tuple) else (entry,):
                    self.assertIn(text, texts)

    def test_finished_messages_are_recognised_in_both_languages(self):
        for language in ('tr', 'en'):
            choice, _ = self.choice(language), catalogue(language)
            for text, group in ((_.gettext('Volume %d') % 35, 'volume'), (_.gettext('Paused'), 'playback'),
                                (_.gettext('%+.2f semitones') % -1.25, 'volume'),
                                (_.ngettext('%d station', '%d stations', 12) % 12, 'results'),
                                (_.gettext('Download complete: %s') % 'C:\\a.mp3', 'downloads'),
                                (_.gettext('Recording started: %s') % 'Radyo\n1', 'recording')):
                self.assertEqual(choice.group(text), group, text)

    def test_errors_and_warnings_are_never_silenced(self):
        choice = self.choice(mute_notifications=True, quiet_announcements=','.join(KEYS))
        _ = catalogue('tr').gettext
        for text in (_('Could not stop playback. Please try again.'), _('Download failed: %s') % 'x',
                     _('Recording failed: could not connect to %(name)s') % {'name': 'x'},
                     _('The computer will shut down within 60 seconds. Use Cancel timer to stop it.'),
                     _('No internet connection. Please check your connection and try again.'),
                     _('No stations found'), _('Notifications muted'), 'Kapalı istasyon'):
            self.assertTrue(choice.allows(text), text)

    def test_groups_are_independent_and_unknown_names_are_ignored(self):
        choice = self.choice(quiet_announcements='volume,something-new')
        _ = catalogue('tr').gettext
        self.assertFalse(choice.allows(_('Volume %d') % 5))
        self.assertTrue(choice.allows(_('Paused')))
        self.assertTrue(choice.allows('Radio name', 'playback'))
        # Track titles have their own setting; only muting everything stops them.
        self.assertTrue(self.choice(quiet_announcements=','.join(KEYS)).allows('Title', 'track'))
        self.assertFalse(self.choice(mute_notifications=True).allows('Title', 'track'))

    def test_a_message_made_only_of_values_is_refused(self):
        with self.assertRaises(ValueError):
            pattern('%s: %s')


class WindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.owns_app = wx.GetApp() is None
        cls.app = wx.GetApp() or wx.App(False)

    @classmethod
    def tearDownClass(cls):
        # An application left to interpreter shutdown crashes the test process.
        if cls.owns_app:
            cls.app.Destroy()

    build_frame = test_main_volume.NativeMainViewTests.build_frame
    cleanup = test_main_volume.NativeMainViewTests.cleanup

    def test_hint_and_quiet_messages_stay_in_history(self):
        frame = wx.Frame(None)
        try:
            notes, output = Notifications(frame), Mock()
            output.is_active.return_value = True
            notes.outputs = [output]
            values = {'freeAudio': {'quiet_announcements': ''}}
            notes.settings, notes.announcements = values, Announcements(catalogue('en'), values)
            notes.message('Playback stopped', hint='The recording continues.')
            output.speak.assert_called_with('Playback stopped The recording continues.', interrupt=False)
            values['freeAudio']['quiet_announcements'] = 'hints'
            notes.message('Playback stopped', hint='The recording continues.')
            output.speak.assert_called_with('Playback stopped', interrupt=False)
            output.speak.reset_mock()
            values['freeAudio']['quiet_announcements'] = 'playback'
            notes.message('Playback stopped', hint='The recording continues.')
            output.speak.assert_not_called()
            self.assertEqual(notes.history, ['Playback stopped The recording continues.'] * 3)
            output.braille.assert_not_called()
            values['freeAudio']['braille_messages'] = True
            notes.message('Paused'); output.braille.assert_not_called()
            notes.message('Volume 5'); output.braille.assert_called_once_with('Volume 5')
        finally:
            frame.Destroy()

    def test_only_controls_that_can_act_are_shown(self):
        frame, directory, translate = self.build_frame('tr')
        try:
            view, player = frame._main_view, frame.plugin._player
            frame.plugin._recorder = Mock()
            frame.plugin._recorder.is_recording.return_value = False

            def shown(ticks=1):
                for _ in range(ticks):
                    frame.refresh_visible_controls()
                return {name for name in ('pause', 'previous', 'following', 'record') if getattr(view, name).IsShown()}
            self.assertEqual(shown(), set())
            player.has_media.return_value = True
            for kind, expected in ((None, {'pause', 'record'}), ('podcast', {'pause', 'previous', 'following'}),
                                   ('audiobook', {'pause', 'previous', 'following'}), ('jukebox', {'pause'})):
                player.get_current_station.return_value = {'media_kind': kind} if kind else {'name': 'Radio'}
                self.assertEqual(shown(5), expected)
            player.has_media.return_value = False
            self.assertEqual(shown(), {'pause'})     # Changing stations does not make it flicker.
            view.pause.HasFocus = lambda: True
            self.assertEqual(shown(9), {'pause'})    # Nor does it vanish under the focus.
            view.pause.HasFocus = lambda: False
            frame.plugin._recorder.is_recording.return_value = True
            self.assertEqual(shown(), {'record'})    # A running recording can always be stopped.
        finally:
            self.cleanup(frame, directory)

    def test_favourites_are_listed_first_and_play_with_enter(self):
        frame, directory, translate = self.build_frame('tr')
        try:
            view = frame._main_view
            stations = [{'stationuuid': str(i), 'name': name, 'url': 'http://example.invalid/%d' % i}
                        for i, name in enumerate(('A & B', 'TRT FM', ''))]
            manager = frame.plugin._manager = Mock()
            manager.get_favorites.side_effect = lambda: list(stations)
            self.assertFalse(view.favourites.IsShown())
            frame.refresh_favourites()
            self.assertTrue(view.favourites.IsShown())
            self.assertEqual(view.favourites.GetStrings(), ['A & B', 'TRT FM', translate('Unknown station')])
            order = [c for c in view.panel.GetChildren() if isinstance(c, (wx.ListBox, wx.Button))]
            self.assertEqual(order[:2], [view.favourites, view.browser])
            view.favourites.SetSelection(1)
            event = Mock(); event.GetKeyCode.return_value = wx.WXK_RETURN
            event.HasAnyModifiers.return_value = event.IsAutoRepeat.return_value = False
            frame.favourite_key(event)
            frame.plugin._play_station.assert_called_once_with(stations[1])
            event.Skip.assert_not_called()
            stations.insert(0, stations.pop(1))             # Moved in the library.
            with patch.object(view.favourites, 'Set', wraps=view.favourites.Set) as rebuilt:
                frame.refresh_favourites(); frame.refresh_favourites()
                rebuilt.assert_called_once()                # An unchanged list is left alone.
            self.assertEqual(view.favourites.GetStringSelection(), 'TRT FM')
            frame.settings['freeAudio']['show_favourites'] = False
            frame.refresh_favourites()
            self.assertFalse(view.favourites.IsShown() or view.favourites_label.IsShown())
            frame.settings['freeAudio']['show_favourites'] = True
            stations.clear(); frame.refresh_favourites()
            self.assertFalse(view.favourites.IsShown())
        finally:
            self.cleanup(frame, directory)

    def settings_window(self, directory):
        settings = Settings(directory)
        settings['freeAudio'].update(volume=35, legacy_migrated=True, enabled_modules='podcast,audiobook,jukebox')
        frame = wx.Frame(None)
        translate, notifications = install(ROOT, settings, frame, 'tr')
        notifications.outputs = []
        frame.notifications, frame.plugin = notifications, None
        with patch.object(sys, 'path', [str(ROOT / 'vendor')] + sys.path):
            module = importlib.import_module('freeAudio.settingsPanel')
            with patch.object(module, '_list_sapi5_voices', return_value=['Voice']):
                dialog = SettingsDialog(frame, module.freeAudioSettingsPanel, settings, translate)
        return settings, frame, dialog

    def act(self, control, kind):
        event = wx.CommandEvent(kind.typeId, control.GetId())
        event.SetEventObject(control)
        if isinstance(control, wx.CheckBox):
            event.SetInt(control.GetValue())
        control.GetEventHandler().ProcessEvent(event)

    def test_apply_appears_with_a_change_saves_and_returns_to_the_categories(self):
        with tempfile.TemporaryDirectory() as directory, patch.dict(sys.modules):
            settings, frame, dialog = self.settings_window(directory)
            try:
                for _ in range(20):
                    self.app.ProcessPendingEvents(); wx.MilliSleep(10)
                panel = dialog.panel
                self.assertFalse(dialog.apply.IsShown())    # Lists filled in the background are no change.
                panel._resume.SetValue(True); self.act(panel._resume, wx.EVT_CHECKBOX)
                self.assertTrue(dialog.apply.IsShown())
                panel._resume.SetValue(False); self.act(panel._resume, wx.EVT_CHECKBOX)
                self.assertFalse(dialog.apply.IsShown())    # Changed back by hand.
                panel.show_page('accessibility')
                panel._announcements.Check(1, False); self.act(panel._announcements, wx.EVT_CHECKLISTBOX)
                self.assertTrue(dialog.apply.IsShown())
                with patch.object(panel._categories, 'SetFocus') as focus:
                    self.act(dialog.apply, wx.EVT_BUTTON)
                    focus.assert_called()
                self.assertFalse(dialog.apply.IsShown())
                self.assertEqual(panel._categories.GetStringSelection(), 'Erişilebilirlik')
                self.assertEqual(Settings(directory)['freeAudio']['quiet_announcements'], 'volume')
                self.assertEqual(frame.notifications.history[-1], 'Ayarlar uygulandı.')
                panel._announcements.Check(1, True); self.act(panel._announcements, wx.EVT_CHECKLISTBOX)
                self.assertTrue(dialog.apply.IsShown())
            finally:
                dialog.Destroy(); frame.Destroy(); self.app.ProcessPendingEvents()

    def test_every_setting_shows_apply_and_failure_keeps_the_window(self):
        with tempfile.TemporaryDirectory() as directory, patch.dict(sys.modules):
            settings, frame, dialog = self.settings_window(directory)
            try:
                for control in dialog.controls():
                    if isinstance(control, wx.CheckBox):
                        change, kind = (lambda c=control: c.SetValue(not c.GetValue())), wx.EVT_CHECKBOX
                    elif isinstance(control, wx.CheckListBox):
                        change, kind = (lambda c=control: c.Check(0, not c.IsChecked(0))), wx.EVT_CHECKLISTBOX
                    elif isinstance(control, wx.Choice) and control.GetCount() > 1:
                        change, kind = (lambda c=control: c.SetSelection((c.GetSelection() + 1) % c.GetCount())), wx.EVT_CHOICE
                    else:
                        continue
                    change(); self.act(control, kind)
                    self.assertTrue(dialog.apply.IsShown(), control.GetName() or control.GetLabel())
                    dialog.remember(); dialog.show_apply()
                dialog.panel._recordings_dir.SetValue('relative')
                self.assertTrue(dialog.apply.IsShown())
                with patch('desktop.host.wx.MessageBox') as box:
                    self.act(dialog.apply, wx.EVT_BUTTON)
                box.assert_called_once()
                self.assertTrue(dialog.apply.IsShown())
                self.assertEqual(dialog.panel._notebook.GetSelection(), 3)
            finally:
                dialog.Destroy(); frame.Destroy(); self.app.ProcessPendingEvents()


    def test_main_window_letters_never_hide_a_menu(self):
        from desktop.accessibility import _letter
        for language in ('tr', 'en'):
            _ = catalogue(language).gettext
            menus = {_letter(_(name)) for name in ('&File', '&Playback', '&Library', '&Tools', '&Help')}
            self.assertEqual(len(menus), 5)
            buttons = [_letter(_(name)) for name in ('&Stop playback (F8)', 'Play last &media (F8)', 'Paus&e', '&Resume', 'Download &update %s...')]
            self.assertEqual(len(set(buttons)), 5)
            self.assertFalse(menus & set(buttons))

    def test_browsing_categories_keeps_the_focus_in_the_list(self):
        with tempfile.TemporaryDirectory() as directory, patch.dict(sys.modules):
            settings, frame, dialog = self.settings_window(directory)
            try:
                with patch.object(wx.Window, 'SetFocus') as focus:
                    for index in range(5):
                        dialog.panel._categories.SetSelection(index)
                        self.act(dialog.panel._categories, wx.EVT_LISTBOX)
                        shown = [page.IsShown() for page in dialog.panel._notebook.pages]
                        self.assertEqual(shown, [i == index for i in range(5)])
                    focus.assert_not_called()
            finally:
                dialog.Destroy(); frame.Destroy(); self.app.ProcessPendingEvents()


class ReleaseNotesTests(unittest.TestCase):
    def test_notes_are_shown_in_one_language_without_markup(self):
        body = '# 2026.12\r\n\r\n## Türkçe\r\n\r\n### Yeni\r\n- Bir\r\n\r\n## English\r\n\r\n### New\r\n- One\r\n'
        self.assertEqual(localized_notes(body, 'tr'), 'Yeni\n- Bir')
        self.assertEqual(localized_notes(body, 'en'), 'New\n- One')
        self.assertEqual(localized_notes('# 2.2.1\n\n- Eski not', 'en'), '2.2.1\n\n- Eski not')

    def test_the_current_changelog_has_both_languages(self):
        from desktop.help_content import NEWS
        from desktop.version import VERSION
        section = (ROOT / 'CHANGELOG.md').read_text(encoding='utf-8').split('\n# ')[0]
        self.assertTrue(section.startswith('# ' + VERSION + '\n'))
        for language in ('tr', 'en'):
            self.assertIn(NEWS[language], localized_notes(section, language))


if __name__ == '__main__':
    unittest.main()
