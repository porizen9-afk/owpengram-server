"""Small synchronous client for the independent RuiGram Bot API (Python 3.10+)."""
import http.client
import json
import mimetypes
import os
import re
import secrets
from pathlib import Path
from urllib.parse import urlsplit


class BotError(Exception):
    """Contains the HTTP status, never the request URL or token."""
    def __init__(self, status):
        self.status = status
        super().__init__(f"RuiGram Bot API HTTP {status}")


class Bot:
    def __init__(self, token=None, endpoint=None):
        token = token or os.environ.get("RUIGRAM_BOT_TOKEN", "")
        if not re.fullmatch(r"[1-9][0-9]*:[A-Za-z0-9_-]+", token):
            raise ValueError("Invalid RUIGRAM_BOT_TOKEN")
        url = urlsplit(endpoint or os.environ.get("RUIGRAM_BOT_API", "http://127.0.0.1:2500"))
        local = url.hostname in ("localhost", "127.0.0.1", "::1")
        if (not url.hostname or url.username is not None or url.query or url.fragment or
                (url.scheme != "https" and not (local and url.scheme == "http"))):
            raise ValueError("Use HTTPS or a loopback Bot API")
        self._url = url
        self._path = url.path.rstrip("/") + "/bot" + token + "/"

    def call(self, method, *, upload=None, **params):
        if not re.fullmatch("[a-zA-Z]+", method):
            raise ValueError("Invalid API method")
        if upload:
            field, file = upload
            if not re.fullmatch("[a-z_]+", field):
                raise ValueError("Invalid upload field")
            file = Path(file)
            if file.stat().st_size > 25 << 20:
                raise ValueError("File exceeds 25 MiB")
            boundary = secrets.token_hex(24)
            content_type = "multipart/form-data; boundary=" + boundary
            parts = []
            for name, value in params.items():
                if not re.fullmatch("[a-z_]+", name):
                    raise ValueError("Invalid parameter name")
                parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"\r\n\r\n'.encode())
                parts.append((value if isinstance(value, str) else json.dumps(value)).encode() + b"\r\n")
            filename = re.sub(r'[\x00-\x1f"\\]', "_", file.name)
            mime = mimetypes.guess_type(filename)[0] or "application/octet-stream"
            parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="{field}"; filename="{filename}"\r\nContent-Type: {mime}\r\n\r\n'.encode())
            parts.extend([file.read_bytes(), f"\r\n--{boundary}--\r\n".encode()])
            body = b"".join(parts)
        else:
            body = json.dumps(params).encode()
            content_type = "application/json"
        connection = http.client.HTTPSConnection if self._url.scheme == "https" else http.client.HTTPConnection
        conn = connection(self._url.hostname, self._url.port, timeout=65)
        try:
            conn.request("POST", self._path + method, body, {"Content-Type": content_type})
            res = conn.getresponse()
            if res.status != 200:
                raise BotError(res.status)
            data = json.loads(res.read(8 << 20))
            if not data.get("ok"):
                raise BotError(data.get("error_code", res.status))
            return data["result"]
        except (OSError, http.client.HTTPException, ValueError, KeyError) as exc:
            raise BotError(0) from None
        finally:
            conn.close()

    def send_message(self, chat_id, text, **kwargs):
        return self.call("sendMessage", chat_id=chat_id, text=text, **kwargs)

    def send_document(self, chat_id, file, **kwargs):
        return self.call("sendDocument", chat_id=chat_id, upload=("document", file), **kwargs)

    def updates(self, offset=0, timeout=30):
        while True:
            for update in self.call("getUpdates", offset=offset, timeout=timeout):
                yield update
                offset = update["update_id"] + 1
