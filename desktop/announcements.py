"""Which messages are spoken. The user chooses by group; nothing is ever lost.

Engine modules announce through one function with translated text, so a message
is recognised by the catalogue entry it was made from. A message that belongs to
no group (an error, a warning, or the answer to a command) is always spoken.
Every message, spoken or not, stays in the notification history.
"""
import re

# key, label in Settings, catalogue entries. A tuple is a singular/plural pair.
GROUPS = (
    ('playback', 'Playback: playing, paused, stopped, station names', (
        'Playing', 'Paused', 'Paused: %s', 'Playback stopped', 'Stopping playback...', 'freeAudio stopped',
        'Playback will restart after stopping.', 'Playback will remain stopped.',
        'Opening episode / chapter...', 'Opening saved media...', 'Loading %s', 'Loading: %s', 'Loading...',
        'Finished: %s', 'Back to live', 'Rewound to %.0f seconds behind live',
        'Fast-forwarded, still %.0f seconds behind live', 'Forwarded %d seconds', 'Rewound %d seconds',
        'Obligato mode started: %s', 'Obligato mode stopped',
        'This station uses a special playback mode to prevent stuttering.')),
    ('volume', 'Volume, speed and pitch values', (
        'Volume %d', 'Rate normal', 'Rate %.1f', 'Normal pitch', '%+.2f semitones')),
    ('recording', 'Recording: started, finished, saved', (
        'Connecting to station for recording...', 'Saving recording...', 'Recording started: %s',
        'Recording finished: %s', 'Recording saved: %s', 'Song recording started: %s', 'Song recording saved: %s',
        'Song recording stopped', 'Song recording stopped: %s', 'Song recording stopped. Songs saved: %d',
        'Recording every song until stopped. Current song: %s')),
    ('downloads', 'Downloads and list updates: started, finished', (
        'Downloading: %s', 'Downloading book: %s', 'Download queued', 'Cancelling download...',
        'Download complete: %s', 'Download cancelled: %s', 'Updating podcast feeds...', 'Podcast feeds updated.',
        'Fetching podcast feed...', 'Adding feed...', 'Refreshing feed: %s', 'Feed refreshed: %s',
        'Refreshing station list from the server...', 'Station list updated', 'Liked songs list refreshed')),
    ('results', 'Search progress and number of results', (
        'Searching...', 'Searching for podcasts...', 'Searching devices for "%s"...',
        ('%d station', '%d stations'), ('%d favourite', '%d favourites'), ('%d song', '%d songs'),
        ('%d episode', '%d episodes'), '%d podcasts found.', '%d audio books found.',
        ('%d file found.', '%d files found.'))),
    ('lists', 'Moving in lists: marked, moved, first or last item, tab names', (
        ('Marked %d favourite', 'Marked %d favourites'),
        ('Marked %d song', 'Marked %d songs'),
        ('Marked %d book', 'Marked %d books'),
        ('Marked %d jukebox entry', 'Marked %d jukebox entries'),
        ('Unmarked %d favourite', 'Unmarked %d favourites'),
        ('Unmarked %d song', 'Unmarked %d songs'),
        ('Unmarked %d book', 'Unmarked %d books'),
        ('Unmarked %d jukebox entry', 'Unmarked %d jukebox entries'),
        'Marked: %s', 'Unmarked: %s', 'Moved: %s', 'Already at first episode', 'Already at last episode',
        'Already at first feed', 'Already at last feed', 'Already at first track', 'Already at last track',
        'Already at first item', 'Already at last item', 'Already at first book', 'Already at last book',
        'Already at first part', 'Already at last part')),
    ('timers', 'Sleep timer: set, cancelled, finished', (
        'Sleep timer set.', 'Sleep timer cancelled.', 'Sleep timer: radio stopped', 'Sleep timer: fading out…')),
    ('hints', 'Extra explanations after a message', ()),
)
KEYS = tuple(key for key, label, entries in GROUPS)
NUMBER = r'[+-]?\d+(?:[.,]\d+)?'


def pattern(text):
    """A translated format string as an expression matching its finished text."""
    result, last = '', 0
    for found in re.finditer(r'%(?:\(\w+\))?[+]?(?:\.\d+)?([sdf%])', text):
        result += re.escape(text[last:found.start()])
        result += '%' if found[1] == '%' else '.+' if found[1] == 's' else NUMBER
        last = found.end()
    if last and not re.search(r'\w', re.sub(r'%(?:\(\w+\))?[+]?(?:\.\d+)?[sdf%]', '', text)):
        raise ValueError('A message made only of values cannot be recognised: ' + text)
    return result + re.escape(text[last:])


class Announcements:
    def __init__(self, translation, settings):
        self.settings = settings
        self.groups = []
        for key, label, entries in GROUPS:
            texts = set()
            for entry in entries:
                if isinstance(entry, tuple):
                    texts.update(translation.ngettext(*entry, number) for number in (1, 2))
                else:
                    texts.add(translation.gettext(entry))
            if texts:
                self.groups.append((key, re.compile('|'.join(sorted(map(pattern, texts))), re.DOTALL)))

    def group(self, text):
        return next((key for key, expression in self.groups if expression.fullmatch(text)), None)

    def quiet(self):
        """Groups the user turned off. Unknown names from a newer version are ignored."""
        saved = self.settings['freeAudio'].get('quiet_announcements', '')
        return {key for key in saved.split(',') if key in KEYS}

    def allows(self, text, group=None):
        group = group or self.group(text)
        if group is None:
            return True
        return not self.settings['freeAudio'].get('mute_notifications', False) and group not in self.quiet()
