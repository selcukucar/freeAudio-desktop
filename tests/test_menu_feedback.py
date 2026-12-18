"""Menu bar, feedback, accessible names, help texts and clean removal."""
import ast
import collections
import gettext
import io
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch
from urllib.parse import parse_qs, urlsplit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import wx
from desktop import accessibility, feedback, help_content
from desktop.menu import key_text
from desktop.version import VERSION
from test_main_volume import NativeMainViewTests as _View


def turkish():
    return gettext.translation('nvda', str(ROOT / 'locale'), languages=['tr']).gettext


class WindowTests(unittest.TestCase):
    setUpClass = classmethod(_View.setUpClass.__func__)
    tearDownClass = classmethod(_View.tearDownClass.__func__)
    build_frame = _View.build_frame
    cleanup = _View.cleanup

    def test_every_menu_letter_is_unique_and_every_command_is_wired(self):
        for language in ('tr', 'en'):
            frame, directory, translate = self.build_frame(language)
            try:
                bar = frame.GetMenuBar()
                groups = [[bar.GetMenuLabel(i) for i in range(bar.GetMenuCount())]]
                groups += [[item.GetItemLabel() for item in bar.GetMenu(i).GetMenuItems() if not item.IsSeparator()]
                           for i in range(bar.GetMenuCount())]
                for labels in groups:
                    letters = [accessibility._letter(label.split('\t')[0]) for label in labels]
                    self.assertTrue(all(letters), labels)
                    self.assertEqual(len(letters), len(set(letters)), labels)
                # Every window shortcut is also reachable from a menu.
                reachable = {entry[2] for entry in frame._menu.items.values()} | {'windowHelp'}
                self.assertEqual(set(frame.shortcuts.local_actions) - reachable, set())
            finally:
                self.cleanup(frame, directory)

    def test_menu_shows_the_users_own_shortcut(self):
        frame, directory, translate = self.build_frame('tr')
        try:
            frame.settings['desktop']['shortcuts'] = {'windowLibrary': 'control+shift+y', 'windowSleep': ''}
            frame.shortcuts.register()
            frame.refresh_local_shortcut_labels()
            self.assertTrue(frame._menu.items['library'][0].GetItemLabel().endswith('\tCtrl+Shift+Y'))
            self.assertNotIn('\t', frame._menu.items['sleep'][0].GetItemLabel())
            listing = help_content.shortcut_list('tr', frame.shortcuts, frame.shortcut_text)
            self.assertIn('Ctrl+Shift+Y: Kütüphaneyi aç', listing)
        finally:
            self.cleanup(frame, directory)

    def test_menu_commands_run_their_action(self):
        frame, directory, translate = self.build_frame('en')
        try:
            for name, focus in (('stations', 'search'), ('podcasts', 'podcasts'), ('liked', 4)):
                item = frame._menu.items[name][0]
                frame.ProcessEvent(wx.CommandEvent(wx.EVT_MENU.typeId, item.GetId()))
                frame.plugin._open_dialog.assert_called_with(focus=focus)
        finally:
            self.cleanup(frame, directory)

    def test_feedback_window_keeps_text_and_shows_exactly_what_is_added(self):
        frame, directory, translate = self.build_frame('tr')
        window = None
        try:
            window = feedback.FeedbackDialog(frame, ('', ''))
            self.assertIsNone(window.content())
            window.subject.SetValue('Konu')
            window.message.SetValue('İleti')
            subject, body = window.content()
            self.assertEqual(subject, 'Sorun bildirme: Konu')
            self.assertEqual(body, 'İleti\n\n---\n' + window.details.GetValue())
            for private in (str(frame.settings.directory), str(Path.home())):
                self.assertNotIn(private, body)
            window.include.SetValue(False)
            self.assertEqual(window.content()[1], 'İleti')
            window.Close(); wx.Yield()
            window = feedback.FeedbackDialog(frame, ('', ''))
            self.assertEqual((window.subject.GetValue(), window.message.GetValue()), ('Konu', 'İleti'))
            # The user learns about GitHub first, on the window, the button and a question.
            self.assertIs(window.GetChildren()[0], window.notice)
            self.assertIn('GitHub', window.notice.GetLabel())
            self.assertIn('GitHub', window.send.GetLabel())
            with patch('desktop.feedback.webbrowser.open', return_value=True) as browser:
                with patch('desktop.feedback.wx.MessageBox', return_value=wx.CANCEL) as question:
                    window.on_send(None)
                self.assertIn('GitHub', question.call_args.args[0])
                browser.assert_not_called()
                with patch('desktop.feedback.wx.MessageBox', return_value=wx.OK):
                    window.on_send(None)
            self.assertTrue(browser.call_args.args[0].startswith('https://github.com/'))
            self.assertEqual(window.message.GetValue(), 'İleti')  # Not lost if GitHub is abandoned.
            window.subject.Clear(); window.message.Clear()
            window.Close(); wx.Yield(); window = None
            self.assertFalse((frame.settings.directory / 'feedback-unsent.json').exists())
        finally:
            if window: window.Destroy()
            self.cleanup(frame, directory)

    def test_direct_feedback_is_one_step_and_failure_keeps_the_text(self):
        frame, directory, translate = self.build_frame('en')
        window = None
        try:
            for error in (OSError('offline'), None):
                window = feedback.FeedbackDialog(frame, ('https://example.org/f', ''))
                self.assertNotIn('GitHub', window.notice.GetLabel() + window.send.GetLabel())
                window.subject.SetValue('S'); window.message.SetValue('M')
                queued = []
                with patch('desktop.feedback.post_feedback', side_effect=error) as post, patch(
                        'desktop.feedback.threading.Thread') as thread, patch(
                        'desktop.feedback.wx.CallAfter', side_effect=lambda f, *a: queued.append((f, a))):
                    window.on_send(None)
                    window.on_send(None)  # A second press must not send twice.
                    self.assertEqual(thread.call_count, 1)
                    thread.call_args.kwargs['target']()
                    queued[0][0](*queued[0][1])
                self.assertEqual(post.call_args.args[1]['message'].splitlines()[0], 'M')
                if error:
                    self.assertEqual(window.message.GetValue(), 'M')
                    window.Destroy()
                window = None
            self.assertIn('Feedback sent. Thank you.', [c.args[0] for c in frame.notifications.message.call_args_list])
        finally:
            self.cleanup(frame, directory)

    def test_exit_stops_window_timers_before_the_windows_are_destroyed(self):
        # A refresh timer outliving its window corrupted the heap on exit.
        frame, directory, translate = self.build_frame('tr')
        destroyed = False
        try:
            frame.plugin._recorder = Mock()
            frame.plugin._recorder.is_recording.return_value = False
            frame.plugin._recorder.get_active_scheduled.return_value = []
            frame.plugin.terminate = Mock()
            frame.plugin._player.get_current_station.return_value = {}
            frame.show_downloads(); frame.show_listening_history(); frame.show_sleep()
            timers = [frame._downloads_window.timer, frame._listening_window.timer, frame._sleep_window.timer]
            self.assertTrue(all(timer.IsRunning() for timer in timers))
            frame.exit(wx.CloseEvent(wx.EVT_CLOSE.typeId))
            self.assertFalse(any(timer.IsRunning() for timer in timers))
            destroyed = True
            frame.plugin.terminate.assert_called_once()
        finally:
            for worker in frame.downloads.workers: worker.join(2)
            if not destroyed:
                self.cleanup(frame, directory)
            else:
                self.app.Yield(); directory.cleanup()

    def test_unique_mnemonics_respects_reserved_and_dynamic_letters(self):
        window = wx.Dialog(None)
        try:
            buttons = [wx.Button(window, label=label) for label in ('&Play', '&Pause', '&Print', 'Plain')]
            accessibility.unique_mnemonics(window, reserved='A', dynamic={buttons[2]: ['&Print', '&Stop']})
            letters = [accessibility._letter(b.GetLabel()) for b in buttons]
            self.assertEqual(letters[2:], ['P', ''])
            self.assertEqual(len(set(letters[:3])), 3)
            self.assertFalse({'A', 'S'} & set(letters[:2]))
            self.assertEqual([b.GetLabelText() for b in buttons], ['Play', 'Pause', 'Print', 'Plain'])
        finally:
            window.Destroy()


class FeedbackTests(unittest.TestCase):
    def test_targets_must_be_secure(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'c.json'
            for data, expected in (({}, ('', '')), ({'feedback_url': 'http://x.org'}, ('', '')),
                                   ({'feedback_url': 'https://x.org/f', 'feedback_email': 'a@b.org'}, ('https://x.org/f', 'a@b.org')),
                                   ({'feedback_email': 'a@b.org?bcc=c@d.org'}, ('', ''))):
                path.write_text(json.dumps(data), encoding='utf-8')
                self.assertEqual(feedback.read_targets(path), expected)

    def test_github_address_carries_the_message_or_says_it_does_not(self):
        url, complete = feedback.github_url('owner/app', 'Başlık & konu', 'Satır 1\nSatır 2')
        query = parse_qs(urlsplit(url).query)
        self.assertTrue(complete)
        self.assertEqual((query['title'], query['body']), (['Başlık & konu'], ['Satır 1\nSatır 2']))
        url, complete = feedback.github_url('owner/app', 'K', 'ğ' * 20000)
        self.assertFalse(complete)
        self.assertNotIn('body', parse_qs(urlsplit(url).query))
        with self.assertRaises(ValueError):
            feedback.github_url('https://evil.example/', 'K', 'x')

    def test_post_is_https_json_and_never_follows_redirects(self):
        with self.assertRaises(ValueError):
            feedback.post_feedback('http://example.org', {})
        opener, response = Mock(), Mock(status=200)
        opener.open.return_value.__enter__ = lambda self: response
        opener.open.return_value.__exit__ = lambda *a: None
        feedback.post_feedback('https://example.org', {'message': 'ğ'}, opener)
        self.assertEqual(json.loads(opener.open.call_args.args[0].data), {'message': 'ğ'})
        with self.assertRaises(ValueError):
            feedback.NoRedirect().redirect_request(None, None, 302, '', {}, 'https://other.example')


class HelpTests(unittest.TestCase):
    def test_both_guides_cover_the_same_sections_and_window_keys_match_the_code(self):
        self.assertEqual(len(help_content.GUIDES['tr']), len(help_content.GUIDES['en']))
        for name in ('LIBRARY_KEYS', 'MAIN_KEYS', '_WINDOW_KEYS', '_GLOBAL_KEYS'):
            table = getattr(help_content, name)
            self.assertEqual(len(table['tr']), len(table['en']), name)
        source = (ROOT / 'main.py').read_text(encoding='utf-8')
        defaults = {key_text(value) for value in re.findall(r"'window\w+': \(_\([^)]*\), '([^']+)'", source)}
        documented = set()
        for key, text in help_content._WINDOW_KEYS['en']:
            documented.update(['Ctrl+Shift+Left', 'Ctrl+Shift+Right'] if ' / ' in key else [key])
        self.assertEqual(documented, defaults)

    def test_documented_global_keys_exist(self):
        from desktop.shortcuts import desktop_defaults
        gestures = {}
        for path in (ROOT / 'vendor/freeAudio').glob('*.py'):
            for node in ast.walk(ast.parse(path.read_text(encoding='utf-8-sig'))):
                if isinstance(node, ast.FunctionDef) and node.name.startswith('script_'):
                    for decorator in node.decorator_list:
                        for keyword in getattr(decorator, 'keywords', ()):
                            if keyword.arg == 'gesture':
                                gestures[node.name[7:]] = keyword.value.value
        real = {key_text(value) for value in desktop_defaults(gestures).values()}
        names = {'Up': 'Up', 'Down': 'Down', 'Left': 'Left', 'Right': 'Right'}
        for key, text in help_content._GLOBAL_KEYS['en']:
            for part in key.split(' / '):
                self.assertIn('Ctrl+Alt+Shift+' + names.get(part, part), real, text)
        self.assertLessEqual({'Ctrl+Shift+F7', 'Ctrl+Shift+F8'}, real)

    def test_generated_pages_are_current_and_structured(self):
        for language, path in (('tr', 'docs/tr/desktop.html'), ('en', 'docs/desktop.html')):
            page = (ROOT / path).read_text(encoding='utf-8')
            self.assertEqual(page, help_content.guide_html(language, VERSION), 'Run prepare.py')
            links = re.findall(r'href="#(s\d+)"', page)
            self.assertEqual(links, re.findall(r'<h2 id="(s\d+)"', page))
            self.assertIn('lang="' + language + '"', page)
            self.assertIn('Selçuk Uçar', page)
            self.assertIn('Çağrı Doğan', page)

    def test_every_literal_message_is_translated(self):
        translate = turkish()
        same = {'state', 'listened', 'shutdown', 'Format', 'Podcast', 'Mono'}
        missing = []
        for path in [ROOT / 'main.py'] + list((ROOT / 'desktop').glob('*.py')):
            for node in ast.walk(ast.parse(path.read_text(encoding='utf-8-sig'))):
                if isinstance(node, ast.Call) and getattr(node.func, 'id', getattr(node.func, 'attr', '')) in ('_', 'translate', 'caption', 'labelled', 'add'):
                    for value in ast.walk(node):
                        if (isinstance(value, ast.Constant) and isinstance(value.value, str) and ' ' in value.value.strip()
                                and value.value not in same and translate(value.value) == value.value):
                            missing.append((path.name, value.value))
        self.assertEqual(missing, [])


class RemovalTests(unittest.TestCase):
    """The packages are compiled in CI; these guard the rules they follow."""
    script = (ROOT / 'installer.iss').read_text(encoding='utf-8-sig')

    def test_publisher_icon_and_numeric_version(self):
        self.assertIn('AppPublisher=Selçuk Uçar', self.script)
        self.assertIn('SetupIconFile=assets\\freeAudio.ico', self.script)
        self.assertTrue((ROOT / 'installer.iss').read_bytes().startswith(b'\xef\xbb\xbf'))
        self.assertEqual((ROOT / 'assets/freeAudio.ico').read_bytes()[:4], b'\0\0\1\0')

    def test_uninstall_removes_profiles_but_never_user_media(self):
        code = self.script[self.script.index('[Code]'):]
        self.assertIn('freeAudioDesktopRunning', code)
        self.assertIn('usPostUninstall', code)
        self.assertIn('ProfileList', code)
        self.assertNotIn('freeAudio Recordings', code)
        self.assertNotIn('{userdocs}', self.script)
        self.assertNotIn('AppMutex', self.script)  # Silent updates would wait for themselves.


if __name__ == '__main__':
    unittest.main()
