"""Upgrade a licensed Energy Can on a fresh Android emulator against loopback."""
import http.client
import json
import os
import subprocess
import time
import uuid
from pathlib import Path

from chat import scalar, visible_word
from signup import adb, locate, screen


def grant(owner):
    secret = Path(os.environ["RUNNER_TEMP"], "fixture-admin").read_text()

    def post(route, **data):
        meta = dict(command_id=str(uuid.uuid4()), actor="android-test", reason="local Energy Can test")
        headers = {"Authorization": "Bearer " + secret}
        if route == "gift-packs/upload":
            boundary = uuid.uuid4().hex
            headers["Content-Type"] = "multipart/form-data; boundary=" + boundary
            body = (
                f'--{boundary}\r\nContent-Disposition: form-data; name="metadata"\r\n\r\n'
                f'{json.dumps(meta)}\r\n--{boundary}\r\nContent-Disposition: form-data; '
                'name="file"; filename="energy-pack.zip"\r\nContent-Type: application/zip\r\n\r\n'
            ).encode() + Path("server/gift-packs/energy-pack.zip").read_bytes() + f"\r\n--{boundary}--\r\n".encode()
        else:
            body = json.dumps({**meta, **data}).encode()
            headers["Content-Type"] = "application/json"
        conn = http.client.HTTPConnection("127.0.0.1", 2526, timeout=60)
        try:
            conn.request("POST", "/v1/" + route, body, headers)
            reply = conn.getresponse()
            if reply.status != 200:
                raise RuntimeError(f"Local {route} returned {reply.status}")
            return json.loads(reply.read())["details"]
        finally:
            conn.close()

    pack = post("gift-packs/upload")["pack_id"]
    item, = post("gift-packs/import", pack_id=pack)["gifts"]
    if item["title"] != "Energy Can" or item["status"] != "created":
        raise RuntimeError("Unexpected local collection")
    post("star-gift-catalog/give", user_id=str(owner), gift_id=str(item["gift_id"]))


def find_word(word, pattern, stage):
    # Some Telegram cells draw their own labels and expose no accessibility node.
    for _ in range(5):
        try:
            return locate(pattern, stage, 3, capture=False)
        except RuntimeError:
            point = visible_word(word)
            if point:
                return point
    screen("missing-" + stage)
    raise RuntimeError("Missing Android control at " + stage)


def check():
    owner = int(scalar("SELECT id FROM users WHERE phone='15550004243' AND first_name='RuiMobile'"))
    balance = f"SELECT balance FROM stars_balances WHERE user_id={owner}"
    gifts = f"SELECT slug FROM unique_star_gifts WHERE owner_peer_type='user' AND owner_peer_id={owner}"
    if scalar(balance) != "1000" or scalar(gifts):
        raise RuntimeError("Android gift test requires the original signup credit and no collectibles")
    grant(owner)
    time.sleep(3)
    adb("shell", "input", "keyevent", "KEYCODE_BACK")
    time.sleep(2)
    # Both the fixed app title and the service dialog say RuiGram. Only
    # the dialog preview has this newly delivered gift event.
    point = find_word("gift", r"sent you a gift", "service-chat")
    screen("gift-inbox")
    adb("shell", "input", "tap", *point)
    time.sleep(3)
    point = find_word("View", r"^View$", "view")
    screen("gift-message")
    adb("shell", "input", "tap", *point)
    time.sleep(2)
    point = find_word("Upgrade", r"^[^a-z]*Upgrade(?: for Free)?$", "upgrade")
    screen("gift-details")
    # Capture only the gift screens of this disposable, synthetic account.
    clip = "/sdcard/ruigram-upgrade.mp4"
    recorder = subprocess.Popen(["adb", "shell", "screenrecord", "--size", "540x1200",
                                 "--bit-rate", "3000000", "--time-limit", "32", clip])
    time.sleep(2)
    adb("shell", "input", "tap", *point)
    time.sleep(3)
    find_word("Balance", r"Balance", "stars-balance")
    # The inline star may be merged into the price by OCR. The visible
    # button label is separate. Verify the exact debit independently below.
    point = find_word("Upgrade", r"Upgrade for.*400", "confirm-upgrade")
    screen("gift-upgrade")
    adb("shell", "input", "tap", *point)
    for _ in range(24):
        time.sleep(2)
        if scalar(gifts) == "can-1" and scalar(balance) == "600":
            time.sleep(4)
            screen("gift-after")
            if recorder.wait(timeout=36) == 0:
                adb("pull", clip, "results/gift-upgrade.mp4")
            print("Android upgraded Energy Can #1, 1000 to 600 Stars verified in PostgreSQL")
            return
    screen("gift-not-upgraded")
    raise RuntimeError("No matching collectible and balance after Android confirmation")


if __name__ == "__main__":
    check()
