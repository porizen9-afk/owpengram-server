"""Both examples use the same local HTTP protocol. No Telegram requests."""
import json
import os
from pathlib import Path
import subprocess
import sys
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ROOT = Path(__file__).resolve().parent


class SDKTests(unittest.TestCase):
    def test_clients(self):
        calls = []

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_POST(self):
                raw = self.rfile.read(int(self.headers["Content-Length"]))
                method = self.path.rsplit("/", 1)[-1]
                data = json.loads(raw) if self.headers.get_content_type() == "application/json" else raw
                calls.append((method, data))
                result = True
                code = 200
                if method == "getUpdates":
                    result = [{"update_id": 41 if not data["offset"] else 42}]
                elif method == "unauthorized":
                    code = 401
                self.send_response(code)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps({"ok":code == 200,"result":result}).encode())

        with ThreadingHTTPServer(("127.0.0.1",0), Handler) as server:
            thread = threading.Thread(target=server.serve_forever,daemon=True)
            thread.start()
            self.addCleanup(server.shutdown)
            env = dict(os.environ, RUIGRAM_BOT_TOKEN="12:testonly",
                       RUIGRAM_BOT_API=f"http://127.0.0.1:{server.server_port}")
            scripts = [
                ("python",[sys.executable,"-c", """
from ruigram import Bot, BotError
b=Bot()
it=b.updates()
next(it)
next(it)
b.send_message(7,"Привет")
b.send_document(7,"../README.md")
for send in (b.send_photo, b.send_audio, b.send_voice, b.send_video, b.send_video_note, b.send_sticker, b.send_animation):
    send(7, "../README.md", caption="media", reply_markup={"inline_keyboard":[[{"text":"ack","callback_data":"ok"}]]})
try: b.send_photo(7, "../README.md", photo="ambiguous")
except ValueError: pass
else: raise AssertionError("ambiguous file accepted")
try: b.call("unauthorized")
except BotError as e: assert e.status == 401 and "testonly" not in str(e)
else: raise AssertionError()
"""]),
                ("javascript",["node","--input-type=module","-e", """
import { Bot } from "./ruigram.mjs";
const b=new Bot(), it=b.updates();
await it.next(); await it.next();
await b.sendMessage(7,"Привет");
await b.sendDocument(7,"../README.md");
for (const name of ["Photo","Audio","Voice","Video","VideoNote","Sticker","Animation"]) {
    await b["send"+name](7, "../README.md", {caption:"media",reply_markup:{inline_keyboard:[[{text:"ack",callback_data:"ok"}]]}});
}
await b.sendPhoto(7, "../README.md", {photo:"ambiguous"}).then(()=>{throw Error("ambiguous file accepted")},e=>{if(!(e instanceof TypeError))throw e});
await b.call('unauthorized').then(()=>{throw Error('expected error')},e=>{if(e.status!==401||String(e).includes("testonly"))throw e});
"""])]
            for lang, cmd in scripts:
                with self.subTest(lang=lang):
                    calls.clear()
                    subprocess.run(cmd, check=True, cwd=ROOT/lang, env=env, timeout=15)
                    fields = {"Photo":"photo", "Audio":"audio", "Voice":"voice", "Video":"video",
                              "VideoNote":"video_note", "Sticker":"sticker", "Animation":"animation"}
                    methods = ["getUpdates","getUpdates","sendMessage","sendDocument"]
                    self.assertEqual([x[0] for x in calls],methods + ["send"+x for x in fields] + ["unauthorized"])
                    for (_, body), field in zip(calls[4:-1], fields.values()):
                        self.assertIn(f'name="{field}"; filename="README.md"'.encode(), body)
                        self.assertIn(b'name="caption"', body)
                        self.assertIn(b'"callback_data"', body)
                        self.assertIn(b'RuiGram Bot API', body)
                    self.assertEqual(calls[1][1]["offset"],42)
                    self.assertEqual(calls[2][1],{"chat_id":7,"text":"Привет"})
                    self.assertIn(b'name="document"', calls[3][1])
                    self.assertIn(b'RuiGram Bot API', calls[3][1])
