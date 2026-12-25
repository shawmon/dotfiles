import re
import subprocess
import sys
import unicodedata
from pathlib import Path


def query(*args):
    try:
        return subprocess.check_output(args, timeout=1, stderr=subprocess.DEVNULL,
                                       encoding='utf8', errors='replace').strip()
    except (OSError, subprocess.SubprocessError):
        return ''


def label(value, limit):
    # Reserve two cells for fallback fonts. Never pass Polybar tags through.
    text = ''.join(' ' if unicodedata.category(c)[0] == 'C' else c for c in value)
    text = ' '.join(text.split()).replace('%{', '% {')
    width = 0
    for i, char in enumerate(text):
        width += 1 if char.isascii() else 2
        if width > limit:
            return text[:i-3] + '...'
    return text


def media():
    state = query('playerctl', 'status')
    if not state:
        return ''
    title = query('playerctl', 'metadata', '--format', '{{artist}} - {{title}}')
    controls = [('previous', ''), ('play-pause', '' if state == 'Playing' else ''),
                ('next', '')]
    buttons = '%{O3}'.join(f'%{{A1:playerctl {action}:}} {icon} %{{A}}' for action, icon in controls)
    return '%{F#b5bd68}' + buttons + '%{F-}   ' + label(title.strip(' -') or state, 48) + '%{O7}'


def volume():
    level = re.search(r'(\d+)%', query('pactl', 'get-sink-volume', '@DEFAULT_SINK@'))
    if not level:
        return ' --'
    muted = query('pactl', 'get-sink-mute', '@DEFAULT_SINK@').endswith('yes')
    return ' ' + ('mute' if muted else level[1])


def battery(root=Path('/sys/class/power_supply')):
    for path in sorted(root.glob('*')):
        try:
            if (path / 'type').read_text().strip() == 'Battery':
                return f'  {int((path / "capacity").read_text())}%'
        except (ValueError, OSError):
            continue
    return ''


def network():
    rows = query('nmcli', '-t', '-e', 'no', '-f', 'TYPE,STATE,CONNECTION', 'device')
    for row in rows.splitlines():
        fields = row.split(':', 2)
        if len(fields) == 3 and fields[0] in ('wifi', 'ethernet') and fields[1] == 'connected':
            return '  ' + label(fields[2], 16)
    return '  offline'


if __name__ == '__main__':
    import os
    os.environ['LC_ALL'] = 'C.UTF-8'
    print({'media': media, 'volume': volume, 'battery': battery, 'network': network}[sys.argv[1]]())
