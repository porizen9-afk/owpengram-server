"""Loopback RuiGram Auth with an isolated, in-memory recipient for browser CI."""
import os
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from ruigram_auth_bot import BoundedHTTPServer, Registry, handler_class

# No Telegram token or network connection. Only accept the disposable test accounts.
OWNER = 73452
RECIPIENT = 73453


class LocalRecipient:
    def send(self, chat_id, text):
        match = re.fullmatch(r"Код входа в RuiGram: ([0-9]{4,8})", text.splitlines()[0])
        if chat_id not in (OWNER, RECIPIENT) or not match:
            raise ValueError("unexpected test delivery")
        os.write(3, (match.group(1) + "\n").encode("ascii"))


if __name__ == "__main__":
    registry = Registry(Path("auth-fixture") / "registry.sqlite3")
    registry.reserve(OWNER, "15550004243")
    registry.reserve(RECIPIENT, "15550004244")
    handler = handler_class(registry, LocalRecipient(), os.environ["TELESRV_OTP_WEBHOOK_SECRET"])
    with BoundedHTTPServer(("127.0.0.1", 0), handler) as server:
        os.write(3, f"listening {server.server_port}\n".encode("ascii"))
        server.serve_forever()
