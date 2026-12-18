"""One-step feedback. The user writes once, sees exactly what is sent, and sends.

Delivery is configured in release-channel.json:
  feedback_url    HTTPS address that accepts a JSON POST; sent inside the window.
  feedback_email  Optional address; adds an e-mail button.
Without feedback_url the prefilled public GitHub form is used. The window then
says so before the first field, the button is not called Send, and the browser
opens only after a confirmation.
"""
import json
import logging
import platform
import threading
import urllib.request
from pathlib import Path
from urllib.parse import quote, urlencode, urlsplit
import webbrowser
import wx
from .catalog import write_items, read_items
from .credits import PROJECT_URL
from .updates import valid_repository
from .version import VERSION

KINDS = (('bug', 'Report a problem'), ('idea', 'Suggest a feature'),
         ('question', 'Ask a question'), ('other', 'Other'))
MAX_URL = 6000
PROJECT_REPOSITORY = PROJECT_URL.removeprefix('https://github.com/')


def read_targets(path):
    data = json.loads(Path(path).read_text(encoding='utf-8')) if Path(path).exists() else {}
    url, email = data.get('feedback_url', ''), data.get('feedback_email', '')
    if not isinstance(url, str) or urlsplit(url).scheme != 'https' or not urlsplit(url).hostname:
        url = ''
    if not isinstance(email, str) or email.count('@') != 1 or any(c in email for c in '?&\r\n \t'):
        email = ''
    return url, email


def technical_details(language, screen_reader=''):
    """Shown to the user verbatim. Contains no names, paths, stations or history."""
    return '\n'.join(filter(None, (
        'freeAudio Desktop ' + VERSION,
        'Windows ' + platform.version(),
        'Language: ' + language,
        'Screen reader: ' + screen_reader if screen_reader else '')))


def message_body(message, details):
    return message.strip() + ('\n\n---\n' + details if details else '')


def github_url(repository, subject, body):
    """Return (url, complete). Long messages do not fit into an address."""
    if not valid_repository(repository):
        raise ValueError('Invalid GitHub repository')
    base = 'https://github.com/' + repository + '/issues/new?'
    url = base + urlencode({'title': subject, 'body': body})
    if len(url) <= MAX_URL:
        return url, True
    return base + urlencode({'title': subject}), False


def mail_url(address, subject, body):
    return 'mailto:' + address + '?subject=' + quote(subject) + '&body=' + quote(body.replace('\n', '\r\n'))


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, request, fp, code, message, headers, newurl):
        raise ValueError('Feedback redirects are not followed')


def post_feedback(url, payload, opener=None):
    if urlsplit(url).scheme != 'https':
        raise ValueError('Feedback needs a secure address')
    request = urllib.request.Request(
        url, data=json.dumps(payload, ensure_ascii=False).encode('utf-8'), method='POST',
        headers={'Content-Type': 'application/json; charset=utf-8', 'Accept': 'application/json',
                 'User-Agent': 'freeAudio-Desktop/' + VERSION})
    opener = opener or urllib.request.build_opener(NoRedirect())
    with opener.open(request, timeout=20) as response:
        if not 200 <= response.status < 300:
            raise ValueError('Unexpected response')


class FeedbackDialog(wx.Dialog):
    """Modeless, so the user can check the main window while writing."""
    def __init__(self, parent, targets):
        self.frame, self._ = parent, parent.translate
        _ = self._
        self.url, self.email = targets
        self.repository = parent.settings['desktop'].get('update_repository') or PROJECT_REPOSITORY
        self.path = parent.settings.directory / 'feedback-unsent.json'
        self.sending = False
        super().__init__(parent, title=_('Send feedback'), size=(680, 660),
                         style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER)
        outer = wx.BoxSizer(wx.VERTICAL)

        def labelled(label, control, proportion=0):
            control.SetName(_(label))
            outer.Add(control, proportion, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 12)
            return control

        def caption(label):
            outer.Add(wx.StaticText(self, label=_(label)), 0, wx.LEFT | wx.RIGHT | wx.TOP, 12)

        # Read before anything is written: where the message goes.
        self.notice = wx.StaticText(self, label=_(
            'Your message is sent directly to the developer.' if self.url else
            'Your message is not sent from this window. A GitHub page opens in your browser, already filled in, and you send it there. You need a GitHub account, and messages are public.'))
        self.notice.Wrap(640)
        outer.Add(self.notice, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.TOP, 12)
        caption('&Type of feedback')
        self.kind = labelled('&Type of feedback', wx.Choice(self, choices=[_(label) for key, label in KINDS]))
        self.kind.SetSelection(0)
        caption('S&ubject')
        self.subject = labelled('S&ubject', wx.TextCtrl(self))
        self.subject.SetMaxLength(120)
        caption('&Message: what happened, and what did you expect?')
        self.message = labelled('&Message: what happened, and what did you expect?',
                                wx.TextCtrl(self, style=wx.TE_MULTILINE), 1)
        self.message.SetMaxLength(20000)
        self.reply = None
        if self.url:
            caption('&E-mail address for a reply (optional)')
            self.reply = labelled('&E-mail address for a reply (optional)', wx.TextCtrl(self))
        self.include = wx.CheckBox(self, label=_('&Include the technical details below'))
        self.include.SetValue(True)
        outer.Add(self.include, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 12)
        reader = parent.notifications.active_output()
        self.details_text = technical_details(parent.settings['desktop'].get('language', 'tr'),
                                              type(reader).__name__ if reader else '')
        caption('Technical details')
        self.details = labelled('Technical details', wx.TextCtrl(
            self, value=self.details_text, style=wx.TE_MULTILINE | wx.TE_READONLY, size=(-1, 85)))
        self.include.Bind(wx.EVT_CHECKBOX, lambda event: self.details.Enable(self.include.GetValue()))
        row = wx.WrapSizer(wx.HORIZONTAL, flags=wx.REMOVE_LEADING_SPACES)
        self.send = wx.Button(self, label=_('&Send' if self.url else 'Continue on &GitHub...'))
        self.send.Bind(wx.EVT_BUTTON, self.on_send)
        buttons = [self.send]
        if self.email:
            mail = wx.Button(self, label=_('Send by e-&mail'))
            mail.Bind(wx.EVT_BUTTON, self.on_mail)
            buttons.append(mail)
        copy = wx.Button(self, label=_('C&opy message'))
        copy.Bind(wx.EVT_BUTTON, self.on_copy)
        close = wx.Button(self, wx.ID_CLOSE, _('&Close'))
        close.Bind(wx.EVT_BUTTON, lambda event: self.Close())
        for button in buttons + [copy, close]:
            row.Add(button, 0, wx.ALL, 6)
        outer.Add(row, 0, wx.EXPAND | wx.ALL, 6)
        self.SetSizer(outer)
        self.SetMinSize((520, 520))
        self.SetEscapeId(wx.ID_CLOSE)
        self.Bind(wx.EVT_CLOSE, self.on_close)
        self.restore()
        from .accessibility import unique_mnemonics
        unique_mnemonics(self)

    def content(self):
        """Validate and return (subject, body), or None after explaining why."""
        _ = self._
        for field, text in ((self.subject, 'Write a subject first.'), (self.message, 'Write your message first.')):
            if not field.GetValue().strip():
                field.SetFocus()
                self.frame.notifications.message(_(text))
                return None
        kind = _(KINDS[self.kind.GetSelection()][1])
        details = self.details_text if self.include.GetValue() else ''
        return kind + ': ' + self.subject.GetValue().strip(), message_body(self.message.GetValue(), details)

    def copy_text(self, text):
        if not wx.TheClipboard.Open():
            return False
        try:
            return wx.TheClipboard.SetData(wx.TextDataObject(text))
        finally:
            wx.TheClipboard.Close()

    def on_copy(self, event):
        content = self.content()
        if content:
            done = self.copy_text('\n\n'.join(content))
            self.frame.notifications.message(self._('Message copied.' if done else 'The clipboard is in use. Please try again.'))

    def on_send(self, event):
        content = self.content()
        if not content or self.sending:
            return
        if self.url:
            self.send_direct(*content)
        else:
            self.open_github(*content)

    def open_github(self, subject, body):
        _ = self._
        if wx.MessageBox(_('A GitHub page will now open in your browser with your message filled in. Nothing is sent until you sign in to GitHub and submit the form there. The message will be public. Continue?'),
                         _('Send feedback'), wx.OK | wx.CANCEL | wx.ICON_INFORMATION, self) != wx.OK:
            return
        url, complete = github_url(self.repository, subject, body)
        if not complete and not self.copy_text(body):
            self.frame.notifications.message(_('The clipboard is in use. Please try again.'))
            return
        if not webbrowser.open(url):
            self.frame.notifications.message(_('The browser could not be opened. Use Copy message instead.'))
            return
        self.frame.notifications.message(_(
            'The GitHub page opened in your browser. Your message is not sent yet; submit the form there.' if complete else
            'The GitHub page opened in your browser. Your message is long, so it was copied. Paste it into the description, then submit the form; it is not sent yet.'))

    def on_mail(self, event):
        content = self.content()
        if content and not wx.LaunchDefaultBrowser(mail_url(self.email, *content)):
            self.frame.notifications.message(self._('No e-mail program could be opened. Use Copy message instead.'))

    def send_direct(self, subject, body):
        _ = self._
        payload = {'kind': KINDS[self.kind.GetSelection()][0], 'subject': subject, 'message': body}
        if self.reply and self.reply.GetValue().strip():
            payload['email'] = self.reply.GetValue().strip()
        self.sending = True
        self.frame.notifications.message(_('Sending feedback...'))

        def work():
            error = None
            try:
                post_feedback(self.url, payload)
            except Exception as exc:
                logging.warning('Feedback was not sent: %s', exc)
                error = exc
            wx.CallAfter(finish, error)

        def finish(error):
            if not self:
                return
            self.sending = False
            if error:
                # Nothing is lost: the text stays in the window.
                self.frame.notifications.message(_('Feedback could not be sent. Your text is kept; check the connection and try again.'))
                return
            self.subject.Clear()
            self.message.Clear()
            self.frame.notifications.message(_('Feedback sent. Thank you.'))
            self.Close()
        threading.Thread(target=work, daemon=True, name='desktop-feedback').start()

    def restore(self):
        try:
            saved = next(iter(read_items(self.path)), None)
            if saved:
                self.kind.SetSelection(min(max(0, int(saved['kind'])), len(KINDS) - 1))
                self.subject.ChangeValue(str(saved['subject']))
                self.message.ChangeValue(str(saved['message']))
        except (OSError, ValueError, KeyError, TypeError):
            logging.exception('Unsent feedback could not be restored')

    def keep(self):
        """Unfinished text survives closing the window or the application."""
        try:
            if self.subject.GetValue().strip() or self.message.GetValue().strip():
                write_items(self.path, [{'kind': self.kind.GetSelection(), 'subject': self.subject.GetValue(),
                                         'message': self.message.GetValue()}])
            else:
                self.path.unlink(missing_ok=True)
        except OSError:
            logging.exception('Unsent feedback could not be saved')

    def on_close(self, event):
        self.keep()
        self.frame._feedback_window = None
        self.Destroy()
