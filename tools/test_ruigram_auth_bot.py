import hashlib
import hmac
import json
import tempfile
import time
import unittest
from urllib.error import HTTPError
from pathlib import Path
from unittest.mock import Mock, patch
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from email.message import Message
from io import BytesIO

from ruigram_auth_bot import (Bot, PREFIX, Registry, parse_delivery, verify_signature,
                              BoundedHTTPServer, HTTP_SOCKET_TIMEOUT, handler_class)


class AuthTests(unittest.TestCase):
    @staticmethod
    def command(uid, chat, kind="private"):
        return {"update_id": uid, "message": {"chat": {"type": kind, "id": chat},
                "from": {"id": chat}, "text": "/number"}}

    def test_blocked_recipient_does_not_stop_other_chats(self):
        for status in (400, 403):
            with self.subTest(status=status), tempfile.TemporaryDirectory() as d:
                db = Registry(Path(d) / "auth.sqlite")
                bot = Bot("0:test")
                bot.send = Mock(side_effect=[HTTPError("test", status, "", {}, None), None])
                bot.process_updates(db, [self.command(11, 1), self.command(12, 2, "group"),
                                         self.command(13, 3)])
                self.assertEqual(db.offset(), 14)
                self.assertEqual([x.args[0] for x in bot.send.call_args_list], [1, 3])
                self.assertIn(db.allocate(3), bot.send.call_args.args[1])
                with db.db() as conn:
                    self.assertIsNone(conn.execute("SELECT phone FROM accounts WHERE chat_id=2").fetchone())

    def test_retry_uses_the_same_number_after_transient_send_failure(self):
        for status in (401, 429, 503):
            with self.subTest(status=status), tempfile.TemporaryDirectory() as d:
                db = Registry(Path(d) / "auth.sqlite")
                db.set_offset(50)
                bot = Bot("0:test")
                bot.send = Mock(side_effect=[HTTPError("test", status, "", {}, None), None])
                with self.assertRaises(HTTPError):
                    bot.process_updates(db, [self.command(50, 1)])
                self.assertEqual(db.offset(), 50)
                bot.process_updates(db, [self.command(50, 1)])
                self.assertEqual(db.offset(), 51)
                self.assertEqual(*bot.send.call_args_list)

    def test_internal_number_is_stable_and_unique(self):
        with tempfile.TemporaryDirectory() as d:
            db = Registry(Path(d)/"auth.sqlite")
            a = db.allocate(101)
            self.assertTrue(a.startswith(PREFIX))
            self.assertEqual(len(a), 11)
            self.assertEqual(db.allocate(101), a)
            b = db.allocate(102)
            self.assertNotEqual(a,b)
            self.assertEqual(db.recipient(a),101)
            self.assertIsNone(db.recipient("15551112222"))

    def test_reservations_cannot_take_over_or_transfer_a_number(self):
        with tempfile.TemporaryDirectory() as d:
            db = Registry(Path(d)/"auth.sqlite")
            previous = db.request_number(1001)
            ticket = db.request_number(1001)
            other = db.request_number(1002)
            with self.assertRaises(RuntimeError):
                db.allocate(1001)
            with self.assertRaises(ValueError):
                db.assign_requested(previous, PREFIX+"0031",False)
            db.assign_requested(ticket,PREFIX+"0031",True)
            self.assertIsNone(db.recipient(PREFIX+"0031"))
            db.assign_requested(ticket,PREFIX+"0031",False)
            db.assign_requested(ticket,PREFIX+"0031",False)
            self.assertEqual(db.allocate(1001),PREFIX+"0031")
            self.assertIsNone(db.request_number(1001))
            for key,number in [(ticket,"0032"),(other,"0031")]:
                with self.assertRaises(ValueError):
                    db.assign_requested(key,PREFIX+number,False)
            with patch("ruigram_auth_bot.time.time",return_value=time.time()+601):
                with self.assertRaises(ValueError):
                    db.assign_requested(other,PREFIX+"0033",False)

    def test_reservation_signature_is_separate_from_delivery(self):
        with tempfile.TemporaryDirectory() as d:
            db=Registry(Path(d)/"auth.sqlite")
            ticket=db.request_number(20)
            raw=json.dumps(dict(phone=PREFIX+"0001",ticket=ticket,dry_run=False)).encode()
            secret="unit-test-reservation"
            stamp=str(int(time.time()))
            cls=handler_class(db,Mock(),secret)
            for tag,code in [(b"",401),(b"ruigram-reserve-v1.",200)]:
                handler=object.__new__(cls)
                handler.path="/v1/ruigram/reserve"
                handler.headers=Message()
                handler.headers["Content-Length"]=str(len(raw))
                handler.headers["X-Telesrv-Timestamp"]=stamp
                handler.headers["X-Telesrv-Signature"]="sha256="+hmac.new(secret.encode(),stamp.encode()+b"."+tag+raw,hashlib.sha256).hexdigest()
                handler.rfile=BytesIO(raw)
                handler.reply=Mock()
                handler.do_POST()
                handler.reply.assert_called_once_with(code,{"accepted":code==200})
            self.assertEqual(db.recipient(PREFIX+"0001"),20)

    def test_operator_assignment_and_limits(self):
        with tempfile.TemporaryDirectory() as d:
            db = Registry(Path(d)/"auth.sqlite")
            db.reserve(123,PREFIX+"1234")
            self.assertEqual(db.allocate(123), PREFIX+"1234")
            for chat,number in [(123,PREFIX+"4321"),(124,PREFIX+"1234"),(125,"1234")]:
                with self.assertRaises(ValueError):
                    db.reserve(chat, number)
            with patch("ruigram_auth_bot.time.time",return_value=1000) as clock:
                for i in range(5):
                    clock.return_value=1000+i*30
                    self.assertEqual(db.begin_delivery(str(i),123),"new")
                    self.assertEqual(db.begin_delivery("rapid",123),"limited")
                clock.return_value=1200
                self.assertEqual(db.begin_delivery("extra",123),"limited")
                self.assertEqual(db.begin_delivery("other",124),"new")
                clock.return_value=1700
                self.assertEqual(db.begin_delivery("extra",123),"new")

    def test_delivery_idempotence(self):
        with tempfile.TemporaryDirectory() as d:
            db = Registry(Path(d)/"auth.sqlite")
            self.assertEqual(db.begin_delivery("otp-1"),"new")
            self.assertEqual(db.begin_delivery("otp-1"),"pending")
            db.finish_delivery("otp-1")
            self.assertEqual(db.begin_delivery("otp-1"),"sent")
            db.set_offset(50)
            db.set_offset(25)
            self.assertEqual(db.offset(),50)

    def test_signature_and_timestamp(self):
        secret = "test-key-not-for-production"
        raw = b'{"a":1}'
        timestamp = "1000"
        sig = "sha256="+hmac.new(secret.encode(),timestamp.encode()+b"."+raw,hashlib.sha256).hexdigest()
        self.assertTrue(verify_signature(secret,timestamp,raw,sig,now=1001))
        self.assertFalse(verify_signature(secret,timestamp,raw+b" ",sig,now=1001))
        self.assertFalse(verify_signature(secret,timestamp,raw,sig,now=1201))
        self.assertFalse(verify_signature(secret,"bad",raw,sig,now=1001))

    def test_delivery_only_accepts_our_login_identity(self):
        data={"version":"1","delivery_id":"otp-abc","purpose":"login_sms","channel":"sms","recipient":"+15550001234","code":"12345","expires_at":1005}
        raw=lambda: json.dumps(data).encode()
        self.assertEqual(parse_delivery(raw(),"otp-abc",now=1000),("otp-abc","15550001234","12345"))
        with self.assertRaises(ValueError): parse_delivery(raw(),"different",now=1000)
        with self.assertRaises(ValueError): parse_delivery(raw(),"otp-abc",now=1010)
        data["recipient"]="+48123456789"
        with self.assertRaises(ValueError): parse_delivery(raw(),"otp-abc",now=1000)
        data["recipient"]="+15550001234"
        data["purpose"]="change_phone"
        with self.assertRaises(ValueError): parse_delivery(raw(),"otp-abc",now=1000)



    def test_worker_limit_and_release(self):
        with BoundedHTTPServer(("127.0.0.1", 0), BaseHTTPRequestHandler, max_workers=1) as server:
            first, second = Mock(), Mock()
            with patch.object(ThreadingHTTPServer, "process_request") as start, patch.object(server, "shutdown_request") as close:
                server.process_request(first, ("127.0.0.1", 1))
                server.process_request(second, ("127.0.0.1", 2))
                start.assert_called_once_with(first, ("127.0.0.1", 1))
                close.assert_called_once_with(second)
                with patch.object(ThreadingHTTPServer, "process_request_thread"):
                    server.process_request_thread(first, ("127.0.0.1", 1))
                server.process_request(second, ("127.0.0.1", 2))
                self.assertEqual(start.call_count, 2)

    def test_timeout_applied_before_http_parsing(self):
        with BoundedHTTPServer(("127.0.0.1", 0), BaseHTTPRequestHandler) as server:
            conn = Mock()
            with patch.object(ThreadingHTTPServer, "get_request", return_value=(conn, ("127.0.0.1", 1))):
                self.assertIs(server.get_request()[0], conn)
                conn.settimeout.assert_called_once_with(HTTP_SOCKET_TIMEOUT)

    def test_invalid_framing_rejected_before_delivery(self):
        registry, bot = Mock(), Mock()
        cls = handler_class(registry, bot, "test-secret")
        for headers, body in [
            ([("Content-Length", "1"), ("Content-Length", "1")], b"x"),
            ([("Content-Length", "1"), ("Transfer-Encoding", "chunked")], b"x"),
            ([("Content-Length", "8193")], b""),
            ([("Content-Length", "2")], b"x"),
        ]:
            with self.subTest(headers=headers):
                handler = object.__new__(cls)
                handler.path = "/v1/otp/deliveries"
                handler.headers = Message()
                for key, value in headers:
                    handler.headers[key] = value
                handler.rfile = BytesIO(body)
                handler.reply = Mock()
                handler.do_POST()
                handler.reply.assert_called_once_with(400, {"accepted": False})
        registry.recipient.assert_not_called()
        bot.send.assert_not_called()

if __name__ == "__main__":
    unittest.main()
