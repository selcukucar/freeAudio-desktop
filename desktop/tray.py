"""Optional notification-area icon, shown only while the window is hidden."""
import wx
import wx.adv


class TrayIcon(wx.adv.TaskBarIcon):
    def __init__(self, frame, icon):
        super().__init__()
        self.frame = frame
        self.SetIcon(icon, 'freeAudio Desktop')
        for event in (wx.adv.EVT_TASKBAR_LEFT_UP, wx.adv.EVT_TASKBAR_LEFT_DCLICK):
            self.Bind(event, lambda event: frame.show_from_tray())

    def CreatePopupMenu(self):
        frame, _ = self.frame, self.frame.translate
        menu = wx.Menu()
        for label, action in (('&Show freeAudio Desktop', frame.show_from_tray),
                              ('&Play / pause / resume', frame.pause_playback),
                              ('&Stop playback', frame.stop_playback),
                              ('E&xit', frame.Close)):
            item = menu.Append(wx.ID_ANY, _(label))
            # Let the native menu close before the window is changed or destroyed.
            menu.Bind(wx.EVT_MENU, lambda event, action=action: wx.CallAfter(action), item)
        return menu
