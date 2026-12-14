"""Reopen the signed test app and verify missed messages and new media."""
import time
import uuid
from pathlib import Path

from chat import Bot, scalar, wait_chat
from signup import adb, locate, screen


def check():
    owner = int(scalar("SELECT id FROM users WHERE phone='15550004243' AND first_name='RuiMobile'"))
    token = scalar("SELECT bot_user_id || ':' || token_secret FROM bots WHERE owner_user_id=" + str(owner))
    bot = Bot(token, 'http://127.0.0.1:2500')
    sessions = "SELECT hash FROM authorizations WHERE user_id=" + str(owner) + " ORDER BY hash"
    before = scalar(sessions)
    if len(before.splitlines()) != 2:
        raise RuntimeError('Expected two signed-in devices before restart')
    package = 'com.ruigram.messenger'
    launcher = package + '/org.telegram.messenger.DefaultIcon'
    adb('shell', 'am', 'force-stop', package)
    if package in adb('shell', 'ps', '-A').decode().split():
        raise RuntimeError('Application still running')
    offline = 'Missed' + uuid.uuid4().hex[:8]
    bot.send_message(owner, offline)
    adb('shell', 'am', 'start', '-n', launcher, '-a', 'android.intent.action.MAIN',
        '-c', 'android.intent.category.LAUNCHER')
    time.sleep(12)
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
