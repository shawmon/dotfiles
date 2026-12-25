#!/usr/bin/python3
import ctypes as c
import json, os, selectors, signal, socket, subprocess as sp, sys, time
from pathlib import Path

base = Path(__file__).resolve().parent
address = str(Path(os.environ['XDG_RUNTIME_DIR']) / ('corners-' + os.environ['DISPLAY'].replace('/', '_')))
sock = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM)
if len(sys.argv) > 1:
    sock.sendto(sys.argv[1].encode(), address)
    sys.exit()

from configobj import ConfigObj
profile = Path.home() / '.config/variety'
controller = str(Path.home() / '.local/bin/i3-variety')

def sync_icon(previous):
    try:
        enabled = ConfigObj(str(profile / 'variety.conf')).as_bool('change_enabled')
    except (OSError, KeyError, ValueError):
        return previous
    if enabled != previous:
        action = '#toggle.hook.' + str(int(enabled))
        if sp.run(['polybar-msg', '-p', str(left.pid), 'action', action],
                  stdout=sp.DEVNULL).returncode == 0:
            return enabled
    return previous

def scale():
    state = Path.home() / '.config/app-scale'
    return 2 if state.exists() and state.read_text().strip() == '2' else 1

factor = scale()
bar_config = Path(address + '.ini')
import re
template = (base / 'config.ini').read_text()
template = re.sub(r'(\d+)px', lambda m: f'{int(m[1])*factor}px', template)
template = re.sub(r'size=([\d.]+)', lambda m: f'size={float(m[1])*factor}', template)
bar_config.write_text(template.replace(';2\n', f';{2*factor}\n'))

def bar(name, **env):
    return sp.Popen(['polybar', '-c', str(bar_config), name],
                    env={**os.environ, **env})

def stop(proc):
    if proc and proc.poll() is None:
        proc.terminate()
        proc.wait()


def bar_window(pid, name):
    for _ in range(50):
        for line in sp.check_output(['xwininfo', '-root', '-tree'], text=True).splitlines():
            if f'"polybar-{name}' in line:
                wid = line.split()[0]
                owner = sp.check_output(['xprop', '-id', wid, '_NET_WM_PID'], text=True)
                if owner.strip().endswith(f'= {pid}'):
                    return int(wid, 16)
        time.sleep(.04)
    raise RuntimeError(f'Cannot locate {name} bar')

def resize():
    global right, width, right_id
    spaces = json.loads(sp.check_output(['i3-msg', '-t', 'get_workspaces']))
    pixels = factor * sum(26 + 6 * len(str(ws['num'])) for ws in spaces)
    size = f'{pixels}px'
    if size != width or right.poll() is not None:
        stop(right)
        right = bar('spaces', SPACE_WIDTH=size, SPACE_X=f'100%:-{pixels+14*factor}px')
        right_id = bar_window(right.pid, 'spaces')
        width = size

def geometry(drawable):
    values = [c.c_int() for _ in range(7)]
    x.XGetGeometry(d, drawable, *map(c.byref, values))
    return tuple(v.value for v in values[1:5])

def align():
    _, _, w, h = geometry(root)
    for wid, target in ((left_id, 14*factor), (right_id, w - geometry(right_id)[2] - 14*factor)):
        if geometry(wid)[:2] != (target, h - 42*factor):
            x.XMoveWindow(d, wid, target, h - 42*factor)
    x.XFlush(d)
    global screen_size
    if screen_size != (w, h):
        sp.run([controller, 'redraw'], check=False)
        screen_size = (w, h)

def quit_loop(*args):
    raise SystemExit

signal.signal(signal.SIGTERM, quit_loop)
Path(address).unlink(missing_ok=True)
sock.bind(address)
sel = selectors.DefaultSelector()
sel.register(sock, selectors.EVENT_READ)
left = right = events = width = None
restart = False
try:
    events = sp.Popen(['i3-msg', '-m', '-t', 'subscribe', '["workspace","output"]'], stdout=sp.PIPE)
    sel.register(events.stdout, selectors.EVENT_READ)
    left = bar('wall')
    left_id = bar_window(left.pid, 'wall')
    x = c.CDLL('libX11.so.6')
    x.XOpenDisplay.restype = c.c_void_p
    d = c.c_void_p(x.XOpenDisplay(None))
    screen_size = icon = None
    root = x.XDefaultRootWindow(d)
    x.XSelectInput(d, root, 1 << 17)  # StructureNotifyMask
    xfd = x.XConnectionNumber(d)
    sel.register(xfd, selectors.EVENT_READ)
    event = (c.c_long * 24)()
    settle = time.monotonic() + .4
    resize()
    while True:
        icon = sync_icon(icon)
        timeout = .5
        # Xlib can buffer ConfigureNotify during synchronous calls.
        while x.XPending(d):
            x.XNextEvent(d, event)
            if c.c_int.from_buffer(event).value == 22:  # ConfigureNotify
                settle = time.monotonic() + .4
        if settle is not None:
            delay = max(0, settle - time.monotonic())
            timeout = delay if timeout is None else min(delay, timeout)
        for key, _ in sel.select(timeout):
            if key.fd == xfd:
                continue
            if key.fileobj is events.stdout:
                if not os.read(events.stdout.fileno(), 65536):
                    sys.exit()
                previous = width
                resize()
                if previous != width:
                    settle = time.monotonic() + .4
                continue
            cmd = sock.recv(32)
            if cmd in (b'toggle', b'prev', b'next'):
                option = {b'toggle': '--toggle-pause', b'prev': '--previous', b'next': '--next'}[cmd]
                sp.run(['variety', option], timeout=15)
            elif cmd == b'scale' and scale() != factor:
                restart = True
                break
            elif cmd == b'stop':
                sys.exit()
        if restart:
            break
        if settle is not None and time.monotonic() >= settle and not x.XPending(d):
            align()
            settle = None
finally:
    for proc in (left, right, events):
        stop(proc)
    Path(address).unlink(missing_ok=True)

if restart:
    os.execv(sys.executable, [sys.executable, __file__])
