#!/usr/bin/env python3
"""RuiGram-only authentication delivery. Run on the same host as the server.

Telegram is used only to deliver our own OTP to a chat which requested an
internal RuiGram identity. This never asks for Telegram login codes or
Telegram phone numbers. All secrets are supplied via the environment.
"""
from datetime import datetime
import hashlib
import hmac
import json
import os
import re
import secrets
import sqlite3
import time
from urllib.error import HTTPError
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import BoundedSemaphore, Thread

# 555 is not an assigned NANP area code. These identifiers are app-only,
# not real dialable numbers, and pass the server's canonical phone parser.
PREFIX = "1555000"
SLOTS = 10000
MAX_BODY = 8192
MAX_HTTP_WORKERS = 16
HTTP_SOCKET_TIMEOUT = 10
ID_RE = re.compile(r"[A-Za-z0-9._:-]{1,160}")
CODE_RE = re.compile(r"[0-9]{4,8}")


class Registry:
    def __init__(self, path):
        self.path = str(path)
        # Restrict the directory and database before accepting requests.
        Path(path).parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        fd = os.open(self.path, os.O_CREAT | os.O_WRONLY, 0o600)
        os.close(fd)
        os.chmod(self.path, 0o600)
        with self.db() as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS accounts (
                    chat_id INTEGER PRIMARY KEY,
                    phone TEXT NOT NULL UNIQUE
                );
                CREATE TABLE IF NOT EXISTS deliveries (
                    delivery_id TEXT PRIMARY KEY,
                    created INTEGER NOT NULL,
                    sent INTEGER NOT NULL DEFAULT 0
                );
                CREATE TABLE IF NOT EXISTS recent_deliveries (
                    chat_id INTEGER NOT NULL,
                    created INTEGER NOT NULL
                );
                CREATE INDEX IF NOT EXISTS recent_deliveries_time ON recent_deliveries(created);
                CREATE INDEX IF NOT EXISTS recent_deliveries_chat ON recent_deliveries(chat_id,created);
                CREATE TABLE IF NOT EXISTS number_requests (
                    digest TEXT PRIMARY KEY, chat_id INTEGER NOT NULL UNIQUE,
                    expires INTEGER NOT NULL
                );
                CREATE TABLE IF NOT EXISTS settings (
                    key TEXT PRIMARY KEY, value INTEGER NOT NULL
                );
            """)

    def db(self):
        return sqlite3.connect(self.path, timeout=10)

    def allocate(self, chat_id):
        if not isinstance(chat_id, int) or chat_id <= 0:
            raise ValueError("private chat required")
        with self.db() as db:
            db.execute("BEGIN IMMEDIATE")
            existing = db.execute("SELECT phone FROM accounts WHERE chat_id=?", (chat_id,)).fetchone()
            if existing:
                return existing[0]
            if db.execute("SELECT 1 FROM number_requests WHERE chat_id=? AND expires>?",(chat_id,int(time.time()))).fetchone():
                raise RuntimeError("reservation pending")
            if db.execute("SELECT count(*) FROM accounts").fetchone()[0] >= SLOTS:
                raise RuntimeError("internal number pool is full")
            start = secrets.randbelow(SLOTS)
            for i in range(SLOTS):
                phone = PREFIX + f"{(start+i)%SLOTS:04d}"
                cur = db.execute("INSERT OR IGNORE INTO accounts(chat_id,phone) VALUES(?,?)", (chat_id,phone))
                if cur.rowcount:
                    return phone
            raise RuntimeError("internal number pool is full")

    def reserve(self, chat_id, phone):
        """Operator-only local assignment, never transfer a login identity."""
        if type(chat_id) is not int or chat_id <= 0 or not re.fullmatch(PREFIX + r"[0-9]{4}", phone):
            raise ValueError("invalid private chat or RuiGram number")
        with self.db() as db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("INSERT OR IGNORE INTO accounts(chat_id,phone) VALUES(?,?)", (chat_id,phone))
            if not db.execute("SELECT 1 FROM accounts WHERE chat_id=? AND phone=?", (chat_id,phone)).fetchone():
                raise ValueError("chat or number already assigned")

    def request_number(self, chat_id):
        if type(chat_id) is not int or chat_id <= 0:
            raise ValueError("private chat required")
        ticket = secrets.token_hex(8).upper()
        digest = hashlib.sha256(ticket.encode()).hexdigest()
        now = int(time.time())
        with self.db() as db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("DELETE FROM number_requests WHERE expires <= ?", (now,))
            if db.execute("SELECT 1 FROM accounts WHERE chat_id=?", (chat_id,)).fetchone():
                return None
            db.execute("INSERT INTO number_requests VALUES(?,?,?) ON CONFLICT(chat_id) DO UPDATE SET digest=excluded.digest,expires=excluded.expires",
                       (digest, chat_id, now+600))
        return ticket

    def assign_requested(self, ticket, phone, dry_run):
        if (type(dry_run) is not bool or not isinstance(ticket,str) or not re.fullmatch(r"[A-F0-9]{16}",ticket)
                or not isinstance(phone,str) or not re.fullmatch(PREFIX + r"[0-9]{4}",phone)):
            raise ValueError("invalid request")
        with self.db() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT chat_id FROM number_requests WHERE digest=? AND expires>?",
                             (hashlib.sha256(ticket.encode()).hexdigest(), int(time.time()))).fetchone()
            if not row:
                raise ValueError("unknown or expired ticket")
            existing = db.execute("SELECT chat_id,phone FROM accounts WHERE chat_id=? OR phone=?",
                                  (row[0],phone)).fetchall()
            if existing and existing != [(row[0],phone)]:
                raise ValueError("chat or number already assigned")
            if not dry_run and not existing:
                db.execute("INSERT INTO accounts(chat_id,phone) VALUES(?,?)",(row[0],phone))

    def recipient(self, phone):
        with self.db() as db:
            row = db.execute("SELECT chat_id FROM accounts WHERE phone=?", (phone,)).fetchone()
            return row[0] if row else None

    def begin_delivery(self, delivery_id, chat_id=None):
        with self.db() as db:
            db.execute("BEGIN IMMEDIATE")
            now = int(time.time())
            db.execute("DELETE FROM deliveries WHERE created < ?", (now-86400,))
            row = db.execute("SELECT sent FROM deliveries WHERE delivery_id=?", (delivery_id,)).fetchone()
            if row:
                return "sent" if row[0] else "pending"
            if chat_id is not None:
                db.execute("DELETE FROM recent_deliveries WHERE created <= ?", (now-600,))
                count, latest = db.execute("SELECT COUNT(*), MAX(created) FROM recent_deliveries WHERE chat_id=?", (chat_id,)).fetchone()
                if count >= 5 or (latest is not None and now-latest < 30):
                    return "limited"
                db.execute("INSERT INTO recent_deliveries(chat_id,created) VALUES(?,?)", (chat_id,now))
            db.execute("INSERT INTO deliveries(delivery_id,created) VALUES(?,?)", (delivery_id,now))
            return "new"

    def finish_delivery(self, delivery_id):
        with self.db() as db:
            db.execute("UPDATE deliveries SET sent=1 WHERE delivery_id=?", (delivery_id,))

    def offset(self):
        with self.db() as db:
            row = db.execute("SELECT value FROM settings WHERE key='offset'").fetchone()
            return row[0] if row else 0

    def set_offset(self, offset):
        with self.db() as db:
            db.execute("INSERT INTO settings(key,value) VALUES('offset',?) ON CONFLICT(key) DO UPDATE SET value=max(value,excluded.value)", (offset,))


def verify_signature(secret, timestamp, raw, signature, now=None):
    if not timestamp or not re.fullmatch(r"[0-9]{1,12}", timestamp):
        return False
    if abs((time.time() if now is None else now)-int(timestamp)) > 120:
        return False
    expected = "sha256="+hmac.new(secret.encode(), timestamp.encode()+b"."+raw, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature or "")


def parse_delivery(raw, header_id, now=None):
    data = json.loads(raw)
    if not isinstance(data, dict) or data.get("version") != "1":
        raise ValueError("bad version")
    delivery_id = data.get("delivery_id")
    if not isinstance(delivery_id, str) or not ID_RE.fullmatch(delivery_id) or delivery_id != header_id:
        raise ValueError("bad delivery id")
    if data.get("purpose") != "login_sms" or data.get("channel") != "sms":
        raise ValueError("unsupported operation")
    recipient = data.get("recipient")
    if not isinstance(recipient, str) or not re.fullmatch(r"\+?"+PREFIX+r"[0-9]{4}", recipient):
        raise ValueError("not a RuiGram internal identity")
    code = data.get("code")
    if not isinstance(code, str) or not CODE_RE.fullmatch(code):
        raise ValueError("bad code")
    expiry = data.get("expires_at")
    # The Go web hook uses time.RFC3339 UTC. Accept legacy Unix seconds too.
    if isinstance(expiry, str):
        if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z", expiry):
            raise ValueError("invalid expiry")
        expiry = int(datetime.fromisoformat(expiry[:-1]+"+00:00").timestamp())
    if type(expiry) is not int or expiry <= (time.time() if now is None else now):
        raise ValueError("expired")
    return delivery_id, recipient.lstrip("+"), code


class Bot:
    def __init__(self, token):
        if not re.fullmatch(r"[0-9]+:[A-Za-z0-9_-]+",token):
            raise ValueError("invalid bot token format")
        self.base = "https://api.telegram.org/bot"+token+"/"

    def call(self, method, params, timeout=10):
        body = json.dumps(params).encode()
        req = urllib.request.Request(self.base+method, data=body,headers={"Content-Type":"application/json"})
        with urllib.request.urlopen(req,timeout=timeout) as response:
            result = json.loads(response.read(2*1024*1024))
        if not result.get("ok"):
            raise RuntimeError("Telegram API rejected request")
        return result["result"]

    def send(self, chat_id, text):
        return self.call("sendMessage",{"chat_id":chat_id,"text":text},timeout=8)

    def _reply_to_command(self, registry, update):
        message = update.get("message", {})
        chat = message.get("chat", {})
        text = message.get("text", "")
        private = chat.get("type") == "private" and chat.get("id") == message.get("from", {}).get("id")
        command = text.split(" ",1)[0].split("@",1)[0]
        if private and (command == "/reserve" or text == "/start reserve"):
            ticket = registry.request_number(chat["id"])
            if ticket:
                self.send(chat["id"], "Заявка на внутренний номер RuiGram — "+ticket+"\nПередайте администратору только номер этой заявки. Действует 10 минут. Никогда не передавайте коды входа. После подтверждения запросите /number.")
            else:
                self.send(chat["id"], "Номер уже назначен. Посмотреть его можно через /number.")
        elif private and command in ("/start","/number"):
            try:
                phone = registry.allocate(chat["id"])
            except RuntimeError:
                self.send(chat["id"], "Выдача номера сейчас недоступна. Если у вас есть заявка, дождитесь подтверждения или истечения 10 минут.")
            else:
                self.send(chat["id"], "Ваш внутренний номер RuiGram: +"+phone+"\nВведите его в RuiGram. Код входа придёт сюда. Это не телефонный номер и не аккаунт Telegram. Никому не сообщайте коды.")

    def process_updates(self, registry, updates):
        for update in updates:
            try:
                self._reply_to_command(registry, update)
            except HTTPError as exc:
                # A user may block the bot between requesting a number and
                # receiving the response. Do not stall every other account.
                # Preserve the cursor for transient failures and bad tokens.
                if exc.code not in (400, 403):
                    raise
                exc.close()
            registry.set_offset(update["update_id"] + 1)

    def poll(self, registry):
        while True:
            try:
                updates = self.call("getUpdates",{"offset":registry.offset(),"timeout":25,"allowed_updates":["message"]},timeout=35)
                self.process_updates(registry, updates)
            except Exception:
                # Exceptions may embed the Bot API URL/token: never print them.
                time.sleep(3)


class BoundedHTTPServer(ThreadingHTTPServer):
    """Loopback delivery server with a bounded worker pool and early timeout."""
    request_queue_size = 32
    daemon_threads = True

    def __init__(self, address, handler, max_workers=MAX_HTTP_WORKERS):
        if max_workers < 1:
            raise ValueError("max_workers must be positive")
        self._workers = BoundedSemaphore(max_workers)
        super().__init__(address, handler)

    def get_request(self):
        conn, address = super().get_request()
        conn.settimeout(HTTP_SOCKET_TIMEOUT)
        return conn, address

    def process_request(self, request, client_address):
        if not self._workers.acquire(blocking=False):
            self.shutdown_request(request)
            return
        try:
            super().process_request(request, client_address)
        except BaseException:
            self._workers.release()
            raise

    def process_request_thread(self, request, client_address):
        try:
            super().process_request_thread(request, client_address)
        finally:
            self._workers.release()


def handler_class(registry, bot, secret):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def reply(self, status, result):
            body = json.dumps(result).encode()
            self.send_response(status)
            self.send_header("Content-Type","application/json")
            self.send_header("Cache-Control","no-store")
            self.send_header("Content-Length",str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            if self.path == "/healthz":
                self.reply(200,{"ok":True})
            else:
                self.reply(404,{"ok":False})

        def do_POST(self):
            reservation = self.path == "/v1/ruigram/reserve"
            if not reservation and self.path != "/v1/otp/deliveries":
                self.reply(404,{"accepted":False})
                return
            try:
                lengths = self.headers.get_all("Content-Length", [])
                if len(lengths) != 1 or self.headers.get("Transfer-Encoding") is not None or not re.fullmatch(r"[0-9]{1,5}", lengths[0]):
                    self.reply(400,{"accepted":False})
                    return
                size = int(lengths[0])
                if not 0 < size <= MAX_BODY:
                    self.reply(400,{"accepted":False})
                    return
                raw = self.rfile.read(size)
                if len(raw) != size:
                    self.reply(400,{"accepted":False})
                    return
                signed = b"ruigram-reserve-v1."+raw if reservation else raw
                if not verify_signature(secret,self.headers.get("X-Telesrv-Timestamp"),signed,self.headers.get("X-Telesrv-Signature")):
                    self.reply(401,{"accepted":False})
                    return
                if reservation:
                    request = json.loads(raw)
                    registry.assign_requested(request["ticket"],request["phone"],request["dry_run"])
                    self.reply(200,{"accepted":True})
                    return
                delivery_id, phone, code = parse_delivery(raw,self.headers.get("Idempotency-Key"))
                chat = registry.recipient(phone)
                if chat is None:
                    self.reply(400,{"accepted":False,"error_code":"RECIPIENT_INVALID"})
                    return
                state = registry.begin_delivery(delivery_id, chat)
                if state == "limited":
                    self.reply(429,{"accepted":False,"error_code":"RATE_LIMITED","retryable":True})
                    return
                if state == "sent":
                    self.reply(200,{"accepted":True,"message_id":delivery_id})
                    return
                if state != "new":
                    self.reply(409,{"accepted":False,"error_code":"DELIVERY_PENDING"})
                    return
                bot.send(chat,"Код входа в RuiGram: "+code+"\nЭто код только RuiGram. Не передавайте его другим.")
                registry.finish_delivery(delivery_id)
                self.reply(200,{"accepted":True,"message_id":delivery_id})
            except (ValueError,TypeError,KeyError):
                self.reply(400,{"accepted":False,"error_code":"INVALID_REQUEST"})
            except Exception:
                self.reply(503,{"accepted":False,"error_code":"DELIVERY_UNAVAILABLE"})
    return Handler


def main():
    os.umask(0o077)
    import argparse
    parser = argparse.ArgumentParser(description="RuiGram Auth")
    parser.add_argument("--reserve", nargs=2, metavar=("PRIVATE_CHAT_ID", "NUMBER"))
    args = parser.parse_args()
    # Coordinate Linux maintenance with ruigram-vps.py when run from the release root.
    if os.name == "posix" and os.path.isfile("ruigram-vps.py"):
        import fcntl
        root_fd = os.open(".", os.O_RDONLY)
        fcntl.flock(root_fd, fcntl.LOCK_SH | fcntl.LOCK_NB)
    registry = Registry(os.environ.get("RUIGRAM_AUTH_DB","data/ruigram-auth/accounts.sqlite3"))
    if args.reserve:
        chat_id, phone = args.reserve
        try:
            registry.reserve(int(chat_id),phone.removeprefix("+"))
        except (ValueError, OverflowError) as err:
            parser.error(str(err))
        return
    secret = os.environ.get("TELESRV_OTP_WEBHOOK_SECRET","")
    if len(secret) < 32:
        raise SystemExit("Set TELESRV_OTP_WEBHOOK_SECRET (at least 32 characters)")
    bot = Bot(os.environ.get("RUIGRAM_TELEGRAM_BOT_TOKEN",""))
    port = int(os.environ.get("RUIGRAM_AUTH_PORT","2760"))
    Thread(target=bot.poll,args=(registry,),daemon=True).start()
    # Never bind publicly: only the local MTProto server can call delivery.
    with BoundedHTTPServer(("127.0.0.1",port),handler_class(registry,bot,secret)) as server:
        server.serve_forever()


if __name__ == "__main__":
    main()
