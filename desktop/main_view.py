"""Native, theme-aware main window: what is playing, and the controls for it.

Every command is in the menu bar (desktop/menu.py), so Tab only visits what is
used most, and only what can act now: episode buttons appear for episodes, the
recording button for live radio, and the pause button while something is loaded.
"""
from types import SimpleNamespace
import wx
import wx.lib.scrolledpanel


def build_main_view(frame, notifications, translate, volume):
    _ = translate
    panel = wx.lib.scrolledpanel.ScrolledPanel(frame, style=wx.TAB_TRAVERSAL)
    panel.SetBackgroundColour(wx.SystemSettings.GetColour(wx.SYS_COLOUR_WINDOW))
    panel.SetForegroundColour(wx.SystemSettings.GetColour(wx.SYS_COLOUR_WINDOWTEXT))
    font = wx.SystemSettings.GetFont(wx.SYS_DEFAULT_GUI_FONT)
    font.SetPointSize(max(10, font.GetPointSize()))
    panel.SetFont(font)
    outer = wx.BoxSizer(wx.VERTICAL)

    status = wx.StaticText(panel, label=_('Playback stopped'))
    status_font = wx.Font(font)
    status_font.SetPointSize(font.GetPointSize() + 5)
    status_font.SetWeight(wx.FONTWEIGHT_BOLD)
    status.SetFont(status_font)
    outer.Add(status, 0, wx.EXPAND | wx.ALL, 20)

    def button(label):
        control = wx.Button(panel, label=label)
        control.SetMinSize((-1, 38))
        return control

    def pair(*items):
        row = wx.GridSizer(cols=2, hgap=12, vgap=10)
        for item in items:
            row.Add(item, 1, wx.EXPAND)
        outer.Add(row, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 20)
        return row, items

    # One Tab stop in front of everything else; hidden without favourites.
    favourites_label = wx.StaticText(panel, label=_('&Favourite stations:'))
    favourites = wx.ListBox(panel, style=wx.LB_SINGLE, size=(-1, 150))
    favourites.SetName(_('&Favourite stations:'))
    outer.Add(favourites_label, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 20)
    outer.Add(favourites, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 20)

    browser = button(_('&Open library'))
    outer.Add(browser, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 20)
    stop = button(_('&Stop playback (F8)'))
    pause = button(_('Paus&e'))
    rows = [pair(stop, pause)]
    previous = button(_('Previous episode / chapter'))
    following = button(_('Next episode / chapter'))
    rows.append(pair(previous, following))

    volume_row = wx.WrapSizer(wx.HORIZONTAL, flags=wx.REMOVE_LEADING_SPACES)
    # The native edit portion takes its accessible name from the preceding label.
    volume_label = wx.StaticText(panel, label=_('Volume (%)'))
    spin = wx.SpinCtrl(panel, min=0, max=200, initial=max(0, min(200, int(volume))),
                       size=(95, -1), style=wx.SP_ARROW_KEYS | wx.TE_PROCESS_ENTER)
    spin.SetName(_('Volume (%)'))
    for item in (volume_label, spin):
        volume_row.Add(item, 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT | wx.BOTTOM, 10)
    outer.Add(volume_row, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, 20)
    outer.AddSpacer(10)

    record = button(_('Start radio recording'))
    outer.Add(record, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, 20)
    outer.AddSpacer(10)
    record_hint = wx.StaticText(panel, label='')
    outer.Add(record_hint, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 20)
    for item in (favourites_label, favourites, pause, previous, following, record, record_hint):
        item.Hide()

    update_status = wx.StaticText(panel, label='')
    updates = button(_('Check for &updates'))
    for item in (update_status, updates):
        item.Hide()
        outer.Add(item, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 20)
    notifications.control.Reparent(panel)
    outer.Add(notifications.control, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 20)
    panel.SetSizer(outer)
    panel.SetupScrolling(scroll_x=False)
    frame_sizer = wx.BoxSizer(wx.VERTICAL)
    frame_sizer.Add(panel, 1, wx.EXPAND)
    frame.SetSizer(frame_sizer)
    display_index = wx.Display.GetFromWindow(frame)
    work = wx.Display(max(0, display_index)).GetClientArea()
    frame.SetMinSize((min(560, work.width), min(420, work.height)))
    frame.SetSize((min(760, work.width - 24), min(600, work.height - 24)))
    busy = False

    def relayout(event=None):
        nonlocal busy
        if event is not None: event.Skip()
        if busy or not panel: return
        busy = True
        try:
            width = max(220, panel.GetClientSize().width - 40)
            for row, items in rows:
                columns = 2 if width >= 2 * max(item.GetBestSize().width for item in items) + 12 else 1
                if columns != row.GetCols():
                    row.SetCols(columns)
            for item, raw in ((record_hint, getattr(frame, '_recording_hint_text', '')),
                              (status, getattr(frame, '_last_playback_label', None) or _('Playback stopped')),
                              (update_status, getattr(frame, '_update_notice_text', None) or ''),
                              (notifications.control, notifications.history[-1] if notifications.history else '')):
                # A station or file name may contain an ampersand.
                item.SetLabelText(raw)
                item.Wrap(width)
            panel.Layout()
            panel.FitInside()
        finally:
            busy = False
    panel.Bind(wx.EVT_SIZE, relayout)
    notifications.on_layout = relayout
    wx.CallAfter(relayout)
    return SimpleNamespace(panel=panel, stop=stop, pause=pause, browser=browser,
                           favourites=favourites, favourites_label=favourites_label,
                           previous=previous, following=following,
                           record=record, record_hint=record_hint, status=status,
                           update_status=update_status, updates=updates, volume=spin,
                           relayout=relayout)
