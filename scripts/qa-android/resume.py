"""Reopen the signed test app and verify missed messages and new media."""
import re
import time
import uuid
from pathlib import Path

from chat import Bot, scalar, wait_chat
from signup import adb, locate, screen


def cold_start(package):
    # Resolve the current launcher alias. The process may start before its
    # Activity reaches RESUMED, especially during Android 15 profile setup.
    main = ('-a', 'android.intent.action.MAIN', '-c', 'android.intent.category.LAUNCHER')
    launcher = adb('shell', 'cmd', 'package', 'resolve-activity', '--brief', *main, package)
    launcher = launcher.decode().strip().splitlines()[-1]
    if not launcher.startswith(package + '/'):
        raise RuntimeError('No matching RuiGram launcher')
    adb('logcat', '-b', 'crash', '-c')
    for attempt in range(2):
        result = adb('shell', 'am', 'start', '-n', launcher, *main).decode()
        if 'Error:' in result:
            raise RuntimeError('Android rejected RuiGram activity start')
        stable = 0
        for _ in range(17):
            time.sleep(2)
            crash = adb('logcat', '-b', 'crash', '-d', '-t', '160').decode(errors='replace')
            if 'Process: ' + package + ',' in crash or '>>> ' + package + ' <<<' in crash:
                # Never upload arbitrary device logs, intent extras or account data.
                frames = re.findall(r' at (org\.telegram\.[a-zA-Z0-9_$.]+)\(', crash)
                types = re.findall(r'\b([a-zA-Z0-9_$.]+(?:Exception|Error)):', crash)
                print('Crash types and methods', types[:4], frames[:8], flush=True)
                raise RuntimeError('RuiGram crashed after cold start')
            activities = adb('shell', 'dumpsys', 'activity', 'activities').decode(errors='replace')
            resumed = any('ResumedActivity' in line and package + '/' in line
                          for line in activities.splitlines())
            stable = stable + 1 if resumed else 0
            if stable >= 4:
                print('RuiGram resumed on cold launch', attempt + 1, flush=True)
                return
        screen('launch-retry-' + str(attempt))
    raise RuntimeError('RuiGram did not regain the foreground')


def check():
    owner = int(scalar("SELECT id FROM users WHERE phone='15550004243' AND first_name='RuiMobile'"))
    token = scalar("SELECT bot_user_id || ':' || token_secret FROM bots WHERE owner_user_id=" + str(owner))
    bot = Bot(token, 'http://127.0.0.1:2500')
    sessions = "SELECT hash FROM authorizations WHERE user_id=" + str(owner) + " ORDER BY hash"
    before = scalar(sessions)
    if len(before.splitlines()) != 2:
        raise RuntimeError('Expected two signed-in devices before restart')
    package = 'com.ruigram.messenger'
    adb('shell', 'am', 'force-stop', package)
    if package in adb('shell', 'ps', '-A').decode().split():
        raise RuntimeError('Application still running')
    offline = 'Missed' + uuid.uuid4().hex[:8]
    bot.send_message(owner, offline)
    cold_start(package)
    time.sleep(5)
    screen('resumed-activity')
    try:
        locate('^Message$', 'already restored conversation', 6, capture=False)
    except RuntimeError:
        wait_chat()
        time.sleep(4)
    screen('restored-chat')
    locate(offline, 'message sent while stopped', 75)
    screen('reopened')
    if scalar(sessions) != before:
        raise RuntimeError('Authorization changed on cold restart')
    caption = 'Attachment' + uuid.uuid4().hex[:8]
    bot.send_document(owner, Path('server/sdk/README.md'), caption=caption)
    locate(caption, 'document caption', 45)
    screen('document')
    caption = 'Picture' + uuid.uuid4().hex[:8]
    photo = bot.send_photo(owner, Path('qa/internal/branding/ruigram.png'), caption=caption)
    if not photo.get('photo'):
        raise RuntimeError('Bot API did not accept the image as a photo')
    locate(caption, 'photo caption', 45)
    time.sleep(3)
    screen('photo')
    if scalar(sessions) != before:
        raise RuntimeError('Unexpected new authorization')
    print('Cold restart kept both authorizations, missed message, document and photo delivered')


if __name__ == '__main__':
    check()
