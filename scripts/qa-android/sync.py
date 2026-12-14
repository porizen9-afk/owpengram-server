"""Verify live synchronization of a single signed-in user's chat with Web."""
import re
import sys

from chat import scalar
from signup import adb, locate, screen, tap


def sync(suffix):
    if not re.fullmatch('[a-f0-9]{8}', suffix):
        raise ValueError('Bad test identifier')
    locate('FromWeb' + suffix, 'message from Web', timeout=60)
    screen('web-delivery')
    tap('^Message$', 'message composer')
    adb('shell', 'input', 'text', 'FromAndroid' + suffix)
    tap('^Send$', 'send from Android')
    locate('FromAndroid' + suffix, 'message on Android')
    screen('sync')
    state = scalar("""
        SELECT b.balance, (SELECT count(*) FROM authorizations a WHERE a.user_id=u.id)
        FROM users u JOIN stars_balances b ON b.user_id=u.id
        WHERE u.phone='15550004243' AND u.first_name='RuiMobile'
    """)
    if state != '1000|2':
        raise RuntimeError('Expected two sessions and one welcome balance')


if __name__ == '__main__':
    sync(sys.argv[1])
