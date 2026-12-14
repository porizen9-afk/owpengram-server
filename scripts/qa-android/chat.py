"""Round-trip a synthetic message through Android, PostgreSQL and the Bot API."""

import csv
import http.client
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time
import uuid
import xml.etree.ElementTree as ET

from signup import adb, locate, screen, tap

# Use the SDK and the database from the same disposable distribution.
sys.path.insert(0, str(Path("server/sdk/python").resolve()))
from ruigram import Bot


def scalar(query):
    return subprocess.check_output([
        'docker', 'exec', os.environ['PG_CONTAINER'], 'psql', '-U', 'ruigram',
        '-d', 'ruigram_test', '-At', '-v', 'ON_ERROR_STOP=1', '-c', query,
    ], text=True, timeout=15).strip()


def create_echo():
    owner = int(scalar("SELECT id FROM users WHERE phone='15550004243' AND first_name='RuiMobile'"))
    secret = Path(os.environ['RUNNER_TEMP'], 'fixture-admin').read_text()
    conn = http.client.HTTPConnection('127.0.0.1', 2526, timeout=15)
    try:
        conn.request('POST', '/v1/bots/create', json.dumps({
            'command_id': str(uuid.uuid4()), 'actor': 'android-test', 'reason': 'local chat test',
            'owner_user_id': owner, 'name': 'MobileEcho', 'username': 'ruigrammobile_bot',
        }), {'Authorization': 'Bearer ' + secret, 'Content-Type': 'application/json'})
        if conn.getresponse().status != 200:
            raise RuntimeError('Test bot creation failed')
    finally:
        conn.close()
    token = scalar("SELECT bot_user_id || ':' || token_secret FROM bots WHERE owner_user_id=" + str(owner))
    return owner, Bot(token, 'http://127.0.0.1:2500')


def visible_word(word):
    # DialogCell only publishes some labels after a focus event. Find the
    # actual rendered text on this synthetic device when no node exposes it.
    raw = subprocess.check_output(
        ['tesseract', 'stdin', 'stdout', '--psm', '11', 'tsv'],
        input=adb('exec-out', 'screencap', '-p'), stderr=subprocess.DEVNULL, timeout=15)
    for row in csv.DictReader(raw.decode().splitlines(), delimiter='\t', quoting=csv.QUOTE_NONE):
        if (row.get('text') or '').strip().casefold() == word.casefold():
            return (int(row['left']) + int(row['width']) // 2,
                    int(row['top']) + int(row['height']) // 2)
    return None


def wait_chat():
    end = time.monotonic() + 85
    while time.monotonic() < end:
        time.sleep(2)
        try:
            adb('shell', 'uiautomator', 'dump', '/sdcard/ruigram.xml')
            root = ET.fromstring(adb('exec-out', 'cat', '/sdcard/ruigram.xml'))
        except (subprocess.CalledProcessError, ET.ParseError):
            continue
        # The in-app notification sheet obscures dialogs on first launch.
        # Dismiss it without granting runtime permissions on the test device.
        if any('Turn on notifications' in (n.get('text') or n.get('content-desc') or '')
               for n in root.iter('node')):
            adb('shell', 'input', 'keyevent', 'KEYCODE_BACK')
            continue
        for node in root.iter('node'):
            label = ' '.join(filter(None, (node.get('text'), node.get('content-desc'))))
            is_chat = 'MobileEcho' in label or 'Mobile delivery' in label
            # Keep notification, contacts and storage permissions denied.
            dismiss = re.fullmatch(r"Not now|Later|Don[’']t allow|Deny|Skip|Cancel|Continue", label, re.I)
            if not (is_chat or dismiss):
                continue
            x, y, right, bottom = map(int, re.findall(r'\d+', node.get('bounds')))
            if is_chat:
                screen('inbox')
            adb('shell', 'input', 'tap', (x + right) // 2, (y + bottom) // 2)
            if is_chat:
                return
            break
        else:
            match = visible_word('MobileEcho')
            if match:
                screen('inbox')
                adb('shell', 'input', 'tap', *match)
                return
    screen('inbox-failure')
    raise RuntimeError('Bot conversation did not appear')


def reply(text):
    # Wait until the IME has resized the chat. The keyboard can also expose
    # a "Send" action, so restrict the search to the app's own composer.
    time.sleep(2)
    adb('shell', 'input', 'text', text)
    for attempt in range(10):
        time.sleep(2)
        try:
            adb('shell', 'uiautomator', 'dump', '/sdcard/ruigram.xml')
            root = ET.fromstring(adb('exec-out', 'cat', '/sdcard/ruigram.xml'))
        except (subprocess.CalledProcessError, ET.ParseError):
            continue
        editor = None
        buttons = []
        width = 0
        for node in root.iter('node'):
            if node.get('package') != 'com.ruigram.messenger':
                continue
            x, y, right, bottom = map(int, re.findall(r'\d+', node.get('bounds')))
            width = max(width, right)
            center = ((x + right) // 2, (y + bottom) // 2)
            if text == node.get('text') and ('EditText' in node.get('class', '') or node.get('focused') == 'true'):
                editor = center
            if node.get('content-desc') == 'Send':
                buttons.append(center)
        if not editor:
            continue
        screen('composed')
        # A first-use tooltip can absorb the first tap. Retry only while
        # this exact unsent text remains in the editable field.
        center = next((p for p in buttons if p[0] > width * 0.84 and abs(p[1] - editor[1]) < 50),
                      (int(width * 0.93), editor[1]))
        adb('shell', 'input', 'tap', *center)
        time.sleep(2)
        if attempt >= 2:
            return
        try:
            adb('shell', 'uiautomator', 'dump', '/sdcard/ruigram.xml')
            root = ET.fromstring(adb('exec-out', 'cat', '/sdcard/ruigram.xml'))
            if not any(n.get('text') == text and 'EditText' in n.get('class', '')
                       for n in root.iter('node')):
                return
        except (subprocess.CalledProcessError, ET.ParseError):
            return
    screen('composer-failure')
    raise RuntimeError('No matching editable draft')


def check():
    owner, bot = create_echo()
    bot.send_message(owner, 'Mobile delivery')
    wait_chat()
    time.sleep(2)
    try:
        locate('Mobile delivery', 'message received on device', 10, capture=False)
    except RuntimeError:
        if not (visible_word('Mobile') and visible_word('delivery')):
            screen('delivery-failure')
            raise
    screen('received')
    try:
        composer = locate('^Message$', 'message composer', 9, capture=False)
    except RuntimeError:
        composer = visible_word('Message')
        if not composer:
            tap('^Start$', 'start conversation with the bot')
            composer = locate('^Message$', 'message composer')
    adb('shell', 'input', 'tap', *composer)
    response = 'MobileReply' + uuid.uuid4().hex[:8]
    reply(response)
    end = time.monotonic() + 35
    while time.monotonic() < end:
        for update in bot.call('getUpdates', timeout=2):
            message = update.get('message', {})
            if message.get('text') == response and message.get('from', {}).get('id') == owner:
                bot.send_message(owner, 'Reply received')
                try:
                    locate('Reply received', 'round trip acknowledgement', 18, capture=False)
                except RuntimeError:
                    if not (visible_word('Reply') and visible_word('received')):
                        screen('receipt-failure')
                        raise
                screen('chat')
                print('Android -> local Bot API -> Android message round trip OK')
                return
    screen('send-failure')
    raise RuntimeError('Polling did not receive Android reply')


if __name__ == '__main__':
    check()
