"""Small synchronous client for the independent RuiGram Bot API (Python 3.10+)."""
import hmac
import http.client
import json
import mimetypes
import os
import re
import secrets
import time
from pathlib import Path
from urllib.parse import parse_qsl, urlsplit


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
        self._app_key = hmac.digest(b"WebAppData", token.encode(), "sha256")

    def verify_init_data(self, raw):
        """Validate RuiGram's tgWebAppData on the bot backend, before trusting user.id."""
        try:
            if (not isinstance(raw, str) or not 1 <= len(raw) <= 16384 or
                    not raw.isascii() or re.search(r"%(?![0-9A-Fa-f]{2})", raw)):
                raise ValueError
            fields = {}
            for name, value in parse_qsl(raw, keep_blank_values=True, strict_parsing=True,
                                         errors="strict", max_num_fields=16):
                if (name in fields or not re.fullmatch(r"[a-z_]+", name)
                        or "\n" in value or "\r" in value):
                    raise ValueError
                fields[name] = value
            signature = fields.pop("hash")
            if not re.fullmatch("[0-9a-f]{64}", signature):
                raise ValueError
            check = "\n".join(f"{key}={fields[key]}" for key in sorted(fields))
            digest = hmac.digest(self._app_key, check.encode(), "sha256")
            if not hmac.compare_digest(digest, bytes.fromhex(signature)):
                raise ValueError
            issued = int(fields["auth_date"])
            if (not -30 <= int(time.time()) - issued <= 300 or
                    not re.fullmatch("-?[1-9][0-9]{0,18}", fields["query_id"])):
                raise ValueError
            user = json.loads(fields["user"])
            if (not isinstance(user, dict) or type(user.get("id")) is not int
                    or not 0 < user["id"] < 2**53):
                raise ValueError
            return dict(fields, auth_date=issued, user=user)
        except (ValueError, KeyError, TypeError, RecursionError):
            raise ValueError("Invalid or expired RuiGram Mini App data") from None

    def call(self, method, *, upload=None, **params):
        if not re.fullmatch("[a-zA-Z]+", method):
            raise ValueError("Invalid API method")
        if upload:
            field, file = upload
            if not re.fullmatch("[a-z_]+", field):
                raise ValueError("Invalid upload field")
            if field in params or not isinstance(file, (str, os.PathLike)):
                raise ValueError("Invalid upload")
            file = Path(file)
            if not file.is_file():
                raise ValueError("Expected a regular file")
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
            with file.open("rb") as stream:
                payload = stream.read((25 << 20) + 1)
            if len(payload) > 25 << 20:
                raise ValueError("File exceeds 25 MiB")
            parts.extend([payload, f"\r\n--{boundary}--\r\n".encode()])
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

    def send_photo(self, chat_id, file, **kwargs):
        return self.call("sendPhoto", chat_id=chat_id, upload=("photo", file), **kwargs)

    def send_audio(self, chat_id, file, **kwargs):
        return self.call("sendAudio", chat_id=chat_id, upload=("audio", file), **kwargs)

    def send_voice(self, chat_id, file, **kwargs):
        return self.call("sendVoice", chat_id=chat_id, upload=("voice", file), **kwargs)

    def send_video(self, chat_id, file, **kwargs):
        return self.call("sendVideo", chat_id=chat_id, upload=("video", file), **kwargs)

    def send_video_note(self, chat_id, file, **kwargs):
        return self.call("sendVideoNote", chat_id=chat_id, upload=("video_note", file), **kwargs)

    def send_sticker(self, chat_id, file, **kwargs):
        return self.call("sendSticker", chat_id=chat_id, upload=("sticker", file), **kwargs)

    def send_animation(self, chat_id, file, **kwargs):
        return self.call("sendAnimation", chat_id=chat_id, upload=("animation", file), **kwargs)

    def updates(self, offset=0, timeout=30):
        while True:
            for update in self.call("getUpdates", offset=offset, timeout=timeout):
                yield update
                offset = update["update_id"] + 1
