import hashlib
import hmac
import json
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

from ruigram_auth_bot import PREFIX, Registry, parse_delivery, verify_signature


class AuthTests(unittest.TestCase):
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


if __name__ == "__main__":
    unittest.main()
