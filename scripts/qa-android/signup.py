"""Drive a fresh API 35 test device connected to the local CI backend."""

import os
import re
import subprocess
import time
import xml.etree.ElementTree as ET
from pathlib import Path


def adb(*args):
    return subprocess.check_output(['adb', *map(str, args)], timeout=25)


def screen(name):
    Path('results', name + '.png').write_bytes(adb('exec-out', 'screencap', '-p'))


def locate(pattern, label, timeout=30, capture=True):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        time.sleep(1)
        try:
            adb('shell', 'uiautomator', 'dump', '/sdcard/ruigram.xml')
            root = ET.fromstring(adb('exec-out', 'cat', '/sdcard/ruigram.xml'))
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired, ET.ParseError):
            continue
        # A cold, resource-constrained CI device may show a system launcher
        # dialog over the app. Never dismiss a failure of RuiGram itself.
        if any(re.search(r"^Pixel Launcher isn[’']t responding", n.get('text', ''))
               for n in root.iter('node')):
            for item in root.iter('node'):
                if item.get('text') == 'Close app':
                    x, y, right, bottom = map(int, re.findall(r'\d+', item.get('bounds')))
                    adb('shell', 'input', 'tap', (x + right) // 2, (y + bottom) // 2)
                    print('Dismissed Android launcher dialog', flush=True)
                    break
            continue
        for item in root.iter('node'):
            values = [item.get(k, '') for k in ('text', 'content-desc', 'hint')]
            if not any(re.search(pattern, value, re.I) for value in values):
                continue
            x, y, right, bottom = map(int, re.findall(r'\d+', item.get('bounds')))
            if right > x and bottom > y:
                print('Found', label, flush=True)
                return (x + right) // 2, (y + bottom) // 2
    if capture:
        screen('last-state')
    raise RuntimeError('No matching control at ' + label)


def tap(pattern, label):
    adb('shell', 'input', 'tap', *locate(pattern, label))


def connect():
    locate(r'start messaging', 'welcome screen', 55)
    time.sleep(1)
    screen('welcome')
    tap(r'start messaging', 'start')
    tap(r'add a server', 'server selection')
    tap(r'address.*host', 'server address')
    adb('shell', 'input', 'text', '127.0.0.1:2398')
    time.sleep(3)
    adb('shell', 'input', 'keyevent', 'KEYCODE_BACK')
    locate(r'^RuiGram$', 'name from local server')
    screen('discovered')
    tap(r'^save( server)?$', 'save')
    locate(r'Online', 'TCP reachability')
    screen('online')
    # The connectivity monitor requires an active network for MTProto.
    # This emulator has no accounts and the sole selected address is loopback.
    adb('shell', 'cmd', 'connectivity', 'airplane-mode', 'disable')
    adb('shell', 'svc', 'wifi', 'enable')
    time.sleep(4)
    tap(r'^join$', 'connect')
    locate(r'virtual number from RuiGram Auth', 'virtual sign-in help', 50)
    if b'receive calls' in adb('exec-out', 'cat', '/sdcard/ruigram.xml').lower():
        raise RuntimeError('Unexpected SIM permission request')
    screen('login')


def register():
    # The number belongs only to the loopback fixture. Set the prefix explicitly
    # so the test is independent of the emulator's SIM and region settings.
    tap(r'^Country code$', 'dialling prefix')
    adb('shell', 'input', 'keyevent', 'KEYCODE_MOVE_END', *(['KEYCODE_DEL'] * 4))
    adb('shell', 'input', 'text', '1')
    tap(r'^(?:Phone|RuiGram) number$', 'virtual number field')
    adb('shell', 'input', 'text', '5550004243')
    time.sleep(1)
    tap(r'^Done$', 'submit number')
    tap(r'^Yes$', 'confirm number')
    locate(r'code from RuiGram Auth', 'RuiGram code page', 45)
    screen('code-prompt')
    code = Path(os.environ['RUNNER_TEMP'], 'fixture-code').read_text()
    if not re.fullmatch(r'[0-9]{6}', code):
        raise RuntimeError('Unexpected test code format')
    time.sleep(1)
    # Never log the input command or capture a screen with the code present.
    try:
        for digit in code:
            adb('shell', 'input', 'keyevent', 'KEYCODE_' + digit)
            time.sleep(0.18)
    except subprocess.SubprocessError:
        raise RuntimeError('Could not enter the fixture code') from None
    locate(r'Profile info|First name', 'signup profile', 50, capture=False)
    time.sleep(1)
    adb('shell', 'input', 'text', 'RuiMobile')
    time.sleep(1)
    tap(r'^Done$', 'save test profile')
    time.sleep(6)


if __name__ == '__main__':
    connect()
    register()
